"""Main analysis pipeline orchestration."""

from __future__ import annotations
from pathlib import Path
import json
import time
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.manifold import TSNE
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from .config import AnalysisConfig, AggConfig, DEFAULT_EXTENSIONS
from .pcap_reader import read_packets
from .features import build_time_series, aggregate_fft_features, stft_spectrogram, wavelet_features, flow_lafft_features, summarize_series, apply_frequency_filter
from .plots import plot_time_series, plot_fft_spectrum, plot_spectrogram, plot_similarity_heatmap, plot_feature_importance, plot_tsne
from .plots import plot_aggregate_spectrogram, plot_aggregate_line_chart, plot_aggregate_fft
from .live_capture import start_live_capture, FlowTracker, format_flow_name


def _read_html_body(path: Path) -> str:
    """Extract body content from Plotly HTML file.

    Args:
        path: Path to HTML file.

    Returns:
        Body HTML content.
    """
    with open(path, 'r', encoding='utf-8') as f:
        html = f.read()
    start = html.find('<body>')
    end = html.find('</body>')
    if start != -1 and end != -1:
        return html[start + 6:end]
    return ''


def _generate_pcap_index(label: str, plot_files: list[tuple[str, Path]], output_dir: Path, auto_refresh: int = 0, flows_link: bool = False):
    """Generate per-pcap HTML dashboard.

    Args:
        label: Capture label.
        plot_files: List of (title, path) tuples.
        output_dir: Output directory.
        auto_refresh: Refresh interval in seconds (0 = no auto-refresh).
        flows_link: Whether to include link to flows overview.
    """
    sections = []
    for title, path in plot_files:
        body = _read_html_body(path)
        sections.append(f'<section><h2>{title}</h2>{body}</section>')

    refresh_meta = f'<meta http-equiv="refresh" content="{auto_refresh}">' if auto_refresh > 0 else ''
    flows_link_html = '<section><a href="flows/flows.html" class="flows-link">View All Flows</a></section>' if flows_link else ''

    html = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    {refresh_meta}
    <title>{label} - Analysis Dashboard</title>
    <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }}
        header {{ background: #2c3e50; color: white; padding: 20px; margin: -20px -20px 20px -20px; }}
        h1 {{ margin: 0; }}
        section {{ background: white; padding: 20px; margin-bottom: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        h2 {{ color: #2c3e50; margin-top: 0; }}
        a.flows-link {{ display: inline-block; background: #3498db; color: white; padding: 10px 20px; border-radius: 5px; text-decoration: none; margin-top: 10px; }}
        a.flows-link:hover {{ background: #2980b9; }}
    </style>
</head>
<body>
    <header><h1>{label}</h1></header>
    {flows_link_html}
    {chr(10).join(sections)}
</body>
</html>'''
    output_dir.mkdir(parents=True, exist_ok=True)
    with open(output_dir / 'index.html', 'w', encoding='utf-8') as f:
        f.write(html)


def _generate_central_index(pcap_labels: list[str], output_dir: Path, global_plots: list[tuple[str, Path]] = None):
    """Generate central index page linking to all pcap dashboards.

    Args:
        pcap_labels: List of capture labels.
        output_dir: Output directory.
        global_plots: List of global plots to include.
    """
    global_sections = []
    if global_plots:
        for title, path in global_plots:
            body = _read_html_body(path)
            global_sections.append(f'<section><h2>{title}</h2>{body}</section>')

    cards = []
    for label in pcap_labels:
        cards.append(f'''
        <a href="{label}/index.html" class="card">
            <h3>{label}</h3>
            <p>View all plots for {label}</p>
        </a>''')

    global_html = f'<section><h2>Cross-Capture Analysis</h2>{chr(10).join(global_sections)}</section>' if global_sections else ''

    html = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Teams Frequency Analysis</title>
    <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }}
        header {{ background: #2c3e50; color: white; padding: 20px; margin: -20px -20px 20px -20px; }}
        h1 {{ margin: 0; }}
        section {{ background: white; padding: 20px; margin-bottom: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        h2 {{ color: #2c3e50; margin-top: 0; }}
        .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 20px; }}
        a.card {{ display: block; background: white; padding: 20px; border-radius: 8px; text-decoration: none; color: inherit; box-shadow: 0 2px 4px rgba(0,0,0,0.1); transition: transform 0.2s, box-shadow 0.2s; }}
        a.card:hover {{ transform: translateY(-2px); box-shadow: 0 4px 8px rgba(0,0,0,0.15); }}
        a.card h3 {{ margin: 0 0 10px 0; color: #3498db; }}
        a.card p {{ margin: 0; color: #7f8c8d; }}
    </style>
</head>
<body>
    <header><h1>Teams Frequency Analysis</h1></header>
    {global_html}
    <section>
        <h2>Per-Capture Dashboards</h2>
        <div class="grid">
            {chr(10).join(cards)}
        </div>
    </section>
</body>
</html>'''
    with open(output_dir / 'index.html', 'w', encoding='utf-8') as f:
        f.write(html)


def _generate_flow_index(flow_name: str, plot_files: list[tuple[str, Path]], output_dir: Path):
    """Generate per-flow HTML dashboard with auto-refresh.

    Args:
        flow_name: Flow name (formatted).
        plot_files: List of (title, path) tuples.
        output_dir: Output directory.
    """
    sections = []
    for title, path in plot_files:
        body = _read_html_body(path)
        sections.append(f'<section><h2>{title}</h2>{body}</section>')

    html = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta http-equiv="refresh" content="5">
    <title>Flow: {flow_name}</title>
    <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }}
        header {{ background: #2c3e50; color: white; padding: 20px; margin: -20px -20px 20px -20px; }}
        h1 {{ margin: 0; }}
        section {{ background: white; padding: 20px; margin-bottom: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        h2 {{ color: #2c3e50; margin-top: 0; }}
    </style>
</head>
<body>
    <header><h1>Flow: {flow_name}</h1></header>
    {chr(10).join(sections)}
</body>
</html>'''
    output_dir.mkdir(parents=True, exist_ok=True)
    with open(output_dir / 'index.html', 'w', encoding='utf-8') as f:
        f.write(html)


def _generate_flows_overview(flow_data: list[tuple[str, Path]], flow_times: list[tuple[str, float]], output_dir: Path, current_time: float, stale_threshold_sec: int):
    """Generate flows overview page with spectrogram grid.

    Args:
        flow_data: List of (flow_name, spectrogram_path) tuples.
        flow_times: List of (flow_name, last_packet_time) tuples.
        output_dir: Output directory for flows.html.
        current_time: Current timestamp.
        stale_threshold_sec: Flows with no packets in last X seconds are hidden from grid.
    """
    flow_time_map = {name: last_time for name, last_time in flow_times}

    active_flow_data = []
    for flow_name, spec_path in flow_data:
        last_time = flow_time_map.get(flow_name, 0.0)
        if last_time > 0 and (current_time - last_time) <= stale_threshold_sec:
            active_flow_data.append((flow_name, spec_path))

    cells = []
    for flow_name, spec_path in active_flow_data:
        spec_body = _read_html_body(spec_path) if spec_path.exists() else '<p>No data</p>'
        cells.append(f'''
        <div class="flow-cell">
            <h3>{flow_name}</h3>
            <div class="spectrogram">{spec_body}</div>
            <a href="{flow_name}/index.html" class="details-btn">View Details</a>
        </div>''')

    html = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta http-equiv="refresh" content="5">
    <title>Live Flows</title>
    <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }}
        header {{ background: #2c3e50; color: white; padding: 20px; margin: -20px -20px 20px -20px; }}
        h1 {{ margin: 0; }}
        section {{ background: white; padding: 20px; margin-bottom: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        h2 {{ color: #2c3e50; margin-top: 0; }}
        .grid {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 20px; }}
        .flow-cell {{ background: white; padding: 15px; border-radius: 8px; text-align: center; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .flow-cell h3 {{ margin: 0 0 10px 0; color: #2c3e50; font-size: 11px; word-break: break-all; }}
        .flow-cell .spectrogram {{ min-height: 150px; margin-bottom: 10px; }}
        .flow-cell .spectrogram img {{ max-width: 100%; height: auto; }}
        .details-btn {{ display: inline-block; background: #3498db; color: white; padding: 8px 16px; border-radius: 4px; text-decoration: none; font-size: 12px; }}
        .details-btn:hover {{ background: #2980b9; }}
    </style>
</head>
<body>
    <header><h1>Active Flows</h1></header>
    <section>
        <h2>Per-Flow Packet Spectrograms ({len(active_flow_data)} active flows)</h2>
        <div class="grid">
            {chr(10).join(cells)}
        </div>
    </section>
</body>
</html>'''
    output_dir.mkdir(parents=True, exist_ok=True)
    with open(output_dir / 'flows.html', 'w', encoding='utf-8') as f:
        f.write(html)


def _clip_spectrogram_db(z: np.ndarray, bounds: tuple) -> np.ndarray:
    """Clip spectrogram values to dB bounds.

    Args:
        z: Spectrogram array.
        bounds: (min, max) tuple.

    Returns:
        Clipped array.
    """
    if z.size == 0:
        return z
    s_min, s_max = bounds
    return np.clip(z, s_min, s_max)


def _normalize_spectrogram_linear(z: np.ndarray, bounds: tuple = None) -> tuple[np.ndarray, bool]:
    """Normalize spectrogram to 0-1 range.

    Args:
        z: Spectrogram array.
        bounds: Optional (min, max) tuple.

    Returns:
        Tuple of (normalized_array, was_normalized).
    """
    if z.size == 0:
        return z, False
    if bounds is None:
        s_min, s_max = float(z.min()), float(z.max())
    else:
        s_min, s_max = bounds
    if s_max > s_min:
        z = (z - s_min) / (s_max - s_min)
    return z, True


def discover_pcaps(input_dir: Path):
    """Find all pcap files in directory.

    Args:
        input_dir: Input directory path.

    Returns:
        List of Path objects for pcap files.
    """
    files = []
    for p in sorted(input_dir.iterdir()):
        if p.is_file() and p.suffix.lower() in DEFAULT_EXTENSIONS:
            files.append(p)
    return files


def label_from_filename(path: Path) -> str:
    """Extract class label from pcap filename.

    Args:
        path: Path to pcap file.

    Returns:
        Label string (filename stem).
    """
    return path.stem


def run_analysis(cfg: AnalysisConfig) -> dict:
    """Run full analysis pipeline on pcap files.

    Args:
        cfg: Analysis configuration.

    Returns:
        Dictionary with analysis summary.
    """
    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    figures_dir = cfg.output_dir / 'figures'
    tables_dir = cfg.output_dir / 'tables'
    figures_dir.mkdir(parents=True, exist_ok=True)
    tables_dir.mkdir(parents=True, exist_ok=True)

    pcap_files = discover_pcaps(cfg.input_dir)
    aggregate_rows = []
    avg_spectra = {}
    lafft_all = []
    pcap_plot_map = {}
    raw_spectrograms = []

    use_global = cfg.spec_norm_mode == "global"
    use_linear = cfg.spec_scale_mode == "linear"

    for pcap in pcap_files:
        label = label_from_filename(pcap)
        pcap_dir = figures_dir / label
        pcap_dir.mkdir(parents=True, exist_ok=True)
        plot_files = []

        packets = read_packets(pcap, cfg.start_sec, cfg.end_sec)
        ts_df = build_time_series(packets, cfg.bin_ms)
        ts_df.to_csv(tables_dir / f'{label}_time_series.csv', index=False)
        ts_path = pcap_dir / 'time_series.html'
        plot_time_series(ts_df, label, ts_path, 'Counts per analysis bin; use this to spot steady plateaus, bursts, and user-driven spikes.')
        plot_files.append(('Time Series', ts_path))

        sample_period = cfg.bin_ms / 1000.0
        for metric in ['packet_count', 'byte_count']:
            arr = ts_df[metric].to_numpy(dtype=float)
            fft_feats = aggregate_fft_features(arr, sample_period, cfg.top_n_freq)
            wave_feats = wavelet_features(arr, cfg.wavelet, cfg.wavelet_level)
            row = {'pcap': label, 'metric': metric}
            row.update({f'series_{k}': v for k, v in summarize_series(arr).items()})
            row.update(fft_feats)
            row.update(wave_feats)
            aggregate_rows.append(row)

            x = arr - arr.mean()
            fft = np.fft.rfft(x)
            freqs = np.fft.rfftfreq(len(x), d=sample_period)
            mag = np.abs(fft)
            spec_df = pd.DataFrame({'freq_hz': freqs, 'magnitude': mag, 'metric': metric})
            spec_df.to_csv(tables_dir / f'{label}_{metric}_spectrum.csv', index=False)
            spec_df_plot = spec_df[spec_df['freq_hz'] > 0]
            if metric == 'packet_count':
                avg_spectra[label] = mag[: min(len(mag), 256)]
            fft_path = pcap_dir / f'{metric}_fft.html'
            plot_fft_spectrum(spec_df_plot, label, fft_path, 'Low frequencies represent slow traffic variation; peaks suggest periodic packetization or burst cycles.')
            plot_files.append((f'{metric.upper()} FFT', fft_path))

            arr = apply_frequency_filter(
                arr, sample_period,
                cfg.filter_enable, cfg.filter_type, cfg.filter_mode, cfg.filter_order,
                cfg.filter_cutoff_low, cfg.filter_cutoff_high,
                cfg.filter_passband_ripple_db, cfg.filter_stopband_atten_db,
            )

            f, t, z = stft_spectrogram(arr, sample_period, cfg.stft_window, cfg.stft_overlap_ratio, as_db=(not use_linear))
            if z.size:
                if use_global:
                    raw_spectrograms.append((label, metric, f.copy(), t.copy(), z.copy()))
                else:
                    if use_linear:
                        z_norm, is_normalized = _normalize_spectrogram_linear(z, None)
                        spec_path = pcap_dir / f'{metric}_spectrogram.html'
                        plot_spectrogram(f, t, z_norm, f'{label} {metric}', spec_path, 'Horizontal bands suggest periodic behavior; vertical streaks indicate short bursts or user actions.', normalized=is_normalized)
                    else:
                        bounds = (float(z.min()), float(z.max()))
                        z_clipped = _clip_spectrogram_db(z, bounds)
                        spec_path = pcap_dir / f'{metric}_spectrogram.html'
                        plot_spectrogram(f, t, z_clipped, f'{label} {metric}', spec_path, 'Horizontal bands suggest periodic behavior; vertical streaks indicate short bursts or user actions.', db_scale=True)
                    plot_files.append((f'{metric.upper()} Spectrogram', spec_path))

        lafft_df = flow_lafft_features(packets, cfg.flow_pkt_limit)
        if not lafft_df.empty:
            lafft_df['label'] = label
            lafft_df['pcap'] = label
            lafft_df.to_csv(tables_dir / f'{label}_lafft_flows.csv', index=False)
            lafft_all.append(lafft_df)

        _generate_pcap_index(label, plot_files, pcap_dir)
        pcap_plot_map[label] = pcap_dir

    if use_global and raw_spectrograms:
        all_vals = np.concatenate([z.ravel() for _, _, _, _, z in raw_spectrograms if z.size])
        global_min = float(all_vals.min())
        global_max = float(all_vals.max())
        global_bounds = (global_min, global_max)

        by_label_metric = {(lbl, mtn): (f, t, z) for lbl, mtn, f, t, z in raw_spectrograms}

        for pcap in pcap_files:
            label = label_from_filename(pcap)
            pcap_dir = figures_dir / label
            plot_files = []

            ts_path = pcap_dir / 'time_series.html'
            if ts_path.exists():
                plot_files.append(('Time Series', ts_path))

            for metric in ['packet_count', 'byte_count']:
                fft_path = pcap_dir / f'{metric}_fft.html'
                if fft_path.exists():
                    plot_files.append((f'{metric.upper()} FFT', fft_path))

                key = (label, metric)
                if key in by_label_metric:
                    f, t, z = by_label_metric[key]
                    if use_linear:
                        z_norm, is_normalized = _normalize_spectrogram_linear(z.copy(), global_bounds)
                        f_path = pcap_dir / f'{metric}_spectrogram.html'
                        plot_spectrogram(f, t, z_norm, f'{label} {metric}', f_path, 'Horizontal bands suggest periodic behavior; vertical streaks indicate short bursts or user actions.', normalized=is_normalized)
                    else:
                        z_clipped = _clip_spectrogram_db(z.copy(), global_bounds)
                        f_path = pcap_dir / f'{metric}_spectrogram.html'
                        plot_spectrogram(f, t, z_clipped, f'{label} {metric}', f_path, 'Horizontal bands suggest periodic behavior; vertical streaks indicate short bursts or user actions.', db_scale=True)
                    plot_files.append((f'{metric.upper()} Spectrogram', f_path))

            _generate_pcap_index(label, plot_files, pcap_dir)

    global_plots = []
    aggregate_df = pd.DataFrame(aggregate_rows)
    aggregate_df.to_csv(tables_dir / 'aggregate_features.csv', index=False)

    if avg_spectra:
        labels = sorted(avg_spectra)
        max_len = max(len(v) for v in avg_spectra.values())
        aligned = []
        for lbl in labels:
            vec = avg_spectra[lbl]
            if len(vec) < max_len:
                vec = np.pad(vec, (0, max_len - len(vec)))
            aligned.append(vec)
        sim = cosine_similarity(np.vstack(aligned))
        sim_df = pd.DataFrame(sim, index=labels, columns=labels)
        sim_df.to_csv(tables_dir / 'spectrum_similarity.csv')
        sim_path = figures_dir / 'spectrum_similarity.html'
        plot_similarity_heatmap(sim_df, sim_path, 'Cosine similarity close to 1 means two captures have very similar average spectra.')
        global_plots.append(('Spectrum Similarity', sim_path))
    else:
        sim_df = pd.DataFrame()

    model_summary = {}
    if lafft_all:
        flows = pd.concat(lafft_all, ignore_index=True)
        feature_cols = [c for c in flows.columns if c.startswith('mag_') or c.startswith('phase_')]
        X = flows[feature_cols].fillna(0.0)
        y = flows['label']
        if len(set(y)) >= 2 and len(flows) >= 10:
            X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.3, random_state=cfg.random_state, stratify=y)
            clf = RandomForestClassifier(n_estimators=300, random_state=cfg.random_state, n_jobs=-1)
            clf.fit(X_train, y_train)
            preds = clf.predict(X_test)
            report = classification_report(y_test, preds, output_dict=True, zero_division=0)
            pd.DataFrame(report).transpose().to_csv(tables_dir / 'classification_report.csv')
            cm = pd.DataFrame(confusion_matrix(y_test, preds, labels=sorted(y.unique())), index=sorted(y.unique()), columns=sorted(y.unique()))
            cm.to_csv(tables_dir / 'confusion_matrix.csv')
            importances = pd.DataFrame({'feature': feature_cols, 'importance': clf.feature_importances_}).sort_values('importance', ascending=False).head(20)
            importances.to_csv(tables_dir / 'feature_importance.csv', index=False)
            imp_path = figures_dir / 'feature_importance.html'
            plot_feature_importance(importances, imp_path, 'Early low-frequency LaFFT bins often dominate when traffic classes differ by coarse burst structure.')
            global_plots.append(('Feature Importance', imp_path))
            if len(flows) >= 20:
                sample = flows.sample(min(500, len(flows)), random_state=cfg.random_state)
                tsne = TSNE(n_components=2, random_state=cfg.random_state, init='pca', learning_rate='auto', perplexity=max(5, min(30, len(sample)//4)))
                emb = tsne.fit_transform(sample[feature_cols].fillna(0.0))
                tsne_df = pd.DataFrame({'x': emb[:,0], 'y': emb[:,1], 'label': sample['label'].values, 'pcap': sample['pcap'].values})
                tsne_df.to_csv(tables_dir / 'tsne_projection.csv', index=False)
                tsne_path = figures_dir / 'tsne_projection.html'
                plot_tsne(tsne_df, tsne_path, 'Separated clusters indicate that flow-level frequency fingerprints differ across traffic modes.')
                global_plots.append(('t-SNE Projection', tsne_path))
            model_summary = {
                'classes': sorted(y.unique().tolist()),
                'n_flows': int(len(flows)),
                'n_features': int(len(feature_cols)),
                'macro_f1': float(report.get('macro avg', {}).get('f1-score', 0.0)),
                'accuracy': float(report.get('accuracy', 0.0)),
            }

    _generate_central_index(list(pcap_plot_map.keys()), figures_dir, global_plots)

    summary = {
        'pcaps_found': [p.name for p in pcap_files],
        'aggregate_feature_rows': int(len(aggregate_df)),
        'classifier': model_summary,
        'output_dir': str(cfg.output_dir),
    }
    with open(cfg.output_dir / 'summary.json', 'w', encoding='utf-8') as fh:
        json.dump(summary, fh, indent=2)
    return summary


def _build_flow_time_series(flow_packets: list, bin_ms: int, spectrogram_duration_sec: int, current_time: float) -> tuple[float | None, pd.DataFrame]:
    """Build time series for a flow with sliding window.

    Args:
        flow_packets: List of PacketTuple for this flow.
        bin_ms: Bin width in milliseconds.
        spectrogram_duration_sec: Duration of spectrogram window in seconds.
        current_time: Current timestamp.

    Returns:
        Tuple of (window_start, time_series_df).
    """
    if not flow_packets:
        window_bins = int(spectrogram_duration_sec * 1000 / bin_ms)
        empty_bins = []
        for i in range(window_bins):
            rel_time = i * (bin_ms / 1000.0)
            empty_bins.append({
                'bin_idx': i,
                'time_s': rel_time,
                'packet_count': 0,
                'byte_count': 0
            })
        return current_time - spectrogram_duration_sec, pd.DataFrame(empty_bins)

    ts_df = build_time_series(flow_packets, bin_ms)

    if spectrogram_duration_sec > 0:
        window_end = current_time
        window_start = window_end - spectrogram_duration_sec

        first_absolute_time = min(pkt[0] for pkt in flow_packets)

        if first_absolute_time > window_start:
            time_before_first = first_absolute_time - window_start
            empty_bins_needed = int(time_before_first / (bin_ms / 1000.0))

            if empty_bins_needed > 0:
                empty_bins = []
                for i in range(empty_bins_needed):
                    abs_time = window_start + i * (bin_ms / 1000.0)
                    rel_time = abs_time - window_start
                    empty_bins.append({
                        'bin_idx': i,
                        'time_s': rel_time,
                        'packet_count': 0,
                        'byte_count': 0
                    })

                empty_df = pd.DataFrame(empty_bins)
                ts_df['time_s'] = ts_df['time_s'] + (first_absolute_time - window_start)
                ts_df = pd.concat([empty_df, ts_df], ignore_index=True)
                ts_df['bin_idx'] = range(len(ts_df))
        else:
            ts_df['time_s'] = ts_df['time_s'] + (first_absolute_time - window_start)
            ts_df = ts_df[ts_df['time_s'] >= 0]
            ts_df = ts_df[ts_df['time_s'] <= spectrogram_duration_sec]
            ts_df['bin_idx'] = range(len(ts_df))

        expected_duration = spectrogram_duration_sec
        actual_duration = ts_df['time_s'].max() if len(ts_df) > 0 else 0

        if actual_duration < expected_duration:
            additional_bins_needed = int((expected_duration - actual_duration) / (bin_ms / 1000.0))
            if additional_bins_needed > 0:
                additional_bins = []
                start_idx = len(ts_df)
                for i in range(additional_bins_needed):
                    rel_time = actual_duration + i * (bin_ms / 1000.0)
                    additional_bins.append({
                        'bin_idx': start_idx + i,
                        'time_s': rel_time,
                        'packet_count': 0,
                        'byte_count': 0
                    })
                additional_df = pd.DataFrame(additional_bins)
                ts_df = pd.concat([ts_df, additional_df], ignore_index=True)
                ts_df['bin_idx'] = range(len(ts_df))

        return window_start, ts_df

    return None, ts_df


def run_live_analysis(cfg: AnalysisConfig) -> dict:
    """Run live capture analysis with focus on spectrogram dashboard.

    Args:
        cfg: Analysis configuration with live settings.

    Returns:
        Dictionary with live capture summary.
    """
    cfg.output_dir.mkdir(parents=True, exist_ok=True)
    figures_dir = cfg.output_dir / 'figures'
    tables_dir = cfg.output_dir / 'tables'
    figures_dir.mkdir(parents=True, exist_ok=True)
    tables_dir.mkdir(parents=True, exist_ok=True)

    label = cfg.live_label
    pcap_dir = figures_dir / label
    pcap_dir.mkdir(parents=True, exist_ok=True)

    use_global = cfg.spec_norm_mode == "global"
    use_linear = cfg.spec_scale_mode == "linear"
    spectrogram_duration_sec = cfg.spectrogram_duration_sec

    all_packets: list = []
    update_count = 0
    capture_start = time.time()

    flow_tracker = None
    flows_dir = None
    if cfg.enable_flow_analysis:
        flow_tracker = FlowTracker(max_flows=cfg.max_flows_tracked)
        flows_dir = pcap_dir / 'flows'
        flows_dir.mkdir(parents=True, exist_ok=True)
        if flows_dir.exists():
            for subdir in flows_dir.iterdir():
                if subdir.is_dir():
                    import shutil
                    shutil.rmtree(subdir)

    try:
        for chunk in start_live_capture(
            interface=cfg.interface,
            output_dir=cfg.output_dir,
            update_interval=cfg.update_interval,
            capture_rotation_sec=cfg.capture_rotation_sec,
            label=label,
        ):
            update_count += 1
            all_packets.extend(chunk)

            if flow_tracker:
                flow_tracker.add_packets(chunk)
                if spectrogram_duration_sec > 0:
                    window_start = time.time() - spectrogram_duration_sec
                    flow_tracker.prune_old_packets(window_start)

            # Build time series
            ts_df = build_time_series(all_packets, cfg.bin_ms)
            
            # Apply sliding window to keep only recent data
            if spectrogram_duration_sec > 0:
                current_time = time.time()
                
                # Calculate the time range we need to cover
                window_end = current_time
                window_start = window_end - spectrogram_duration_sec
                
                # Get absolute timestamps from packets
                if len(all_packets) > 0:
                    first_absolute_time = min(pkt[0] for pkt in all_packets)
                    
                    # Check if we need to extend with zero-filled bins
                    if first_absolute_time > window_start:
                        # Calculate how many empty bins we need before the first real packet
                        time_before_first = first_absolute_time - window_start
                        empty_bins_needed = int(time_before_first / (cfg.bin_ms / 1000.0))
                        
                        if empty_bins_needed > 0:
                            # Create empty bins before the first real packet
                            # These will have time_s relative to the window start
                            empty_bins = []
                            for i in range(empty_bins_needed):
                                # Calculate absolute time for this bin
                                abs_time = window_start + i * (cfg.bin_ms / 1000.0)
                                # Convert to relative time (same as build_time_series does)
                                rel_time = abs_time - window_start
                                empty_bins.append({
                                    'bin_idx': i,
                                    'time_s': rel_time,
                                    'packet_count': 0,
                                    'byte_count': 0
                                })
                            
                            # Convert to DataFrame
                            empty_df = pd.DataFrame(empty_bins)
                            
                            # Adjust real data to be relative to window_start instead of first_packet_time
                            ts_df['time_s'] = ts_df['time_s'] + (first_absolute_time - window_start)
                            
                            # Concatenate empty bins with real data
                            ts_df = pd.concat([empty_df, ts_df], ignore_index=True)
                            ts_df['bin_idx'] = range(len(ts_df))
                    else:
                        # First packet is before window start, need to filter out old packets
                        # Adjust real data to be relative to window_start
                        ts_df['time_s'] = ts_df['time_s'] + (first_absolute_time - window_start)
                        # Filter to keep only data within our window
                        ts_df = ts_df[ts_df['time_s'] >= 0]
                        ts_df = ts_df[ts_df['time_s'] <= spectrogram_duration_sec]
                        ts_df['bin_idx'] = range(len(ts_df))
                else:
                    # No packets yet, create a time series with all zeros covering the full window
                    window_bins = int(spectrogram_duration_sec * 1000 / cfg.bin_ms)
                    empty_bins = []
                    for i in range(window_bins):
                        rel_time = i * (cfg.bin_ms / 1000.0)
                        empty_bins.append({
                            'bin_idx': i,
                            'time_s': rel_time,
                            'packet_count': 0,
                            'byte_count': 0
                        })
                    ts_df = pd.DataFrame(empty_bins)
                
                # Ensure we have exactly the right duration (fill with zeros if needed at the end)
                expected_duration = spectrogram_duration_sec
                actual_duration = ts_df['time_s'].max() if len(ts_df) > 0 else 0
                
                if actual_duration < expected_duration:
                    # Need to add more zero bins to reach the full duration
                    additional_bins_needed = int((expected_duration - actual_duration) / (cfg.bin_ms / 1000.0))
                    if additional_bins_needed > 0:
                        additional_bins = []
                        start_idx = len(ts_df)
                        for i in range(additional_bins_needed):
                            rel_time = actual_duration + i * (cfg.bin_ms / 1000.0)
                            additional_bins.append({
                                'bin_idx': start_idx + i,
                                'time_s': rel_time,
                                'packet_count': 0,
                                'byte_count': 0
                            })
                        additional_df = pd.DataFrame(additional_bins)
                        ts_df = pd.concat([ts_df, additional_df], ignore_index=True)
                        ts_df['bin_idx'] = range(len(ts_df))
                
                # For live mode, we want to show the full window
                display_window_start = window_start
                
                # Update all_packets to prevent memory growth
                all_packets = [pkt for pkt in all_packets if pkt[0] >= window_start]
            else:
                # No window specified, use full data
                display_window_start = None

            # Save time series to CSV
            ts_df.to_csv(tables_dir / f'{label}_time_series.csv', index=False)

            sample_period = cfg.bin_ms / 1000.0
            plot_files = []
            
            for metric in ['packet_count', 'byte_count']:
                arr = ts_df[metric].to_numpy(dtype=float)

                # Generate FFT spectrum
                x = arr - arr.mean()
                fft = np.fft.rfft(x)
                freqs = np.fft.rfftfreq(len(x), d=sample_period)
                mag = np.abs(fft)
                spec_df = pd.DataFrame({'freq_hz': freqs, 'magnitude': mag, 'metric': metric})
                spec_df_plot = spec_df[spec_df['freq_hz'] > 0]

                # Save FFT spectrum to CSV
                spec_df.to_csv(tables_dir / f'{label}_{metric}_spectrum.csv', index=False)

                # Save FFT plot
                fft_path = pcap_dir / f'{metric}_fft.html'
                plot_fft_spectrum(spec_df_plot, label, fft_path, 'Low frequencies represent slow traffic variation; peaks suggest periodic packetization or burst cycles.')
                plot_files.append((f'{metric.upper()} FFT', fft_path))

                arr = apply_frequency_filter(
                    arr, sample_period,
                    cfg.filter_enable, cfg.filter_type, cfg.filter_mode, cfg.filter_order,
                    cfg.filter_cutoff_low, cfg.filter_cutoff_high,
                    cfg.filter_passband_ripple_db, cfg.filter_stopband_atten_db,
                )

                # Generate STFT spectrogram
                f, t, z = stft_spectrogram(arr, sample_period, cfg.stft_window, cfg.stft_overlap_ratio, as_db=(not use_linear))
                if z.size:
                    if use_linear:
                        z_norm, is_normalized = _normalize_spectrogram_linear(z, None)
                        spec_path = pcap_dir / f'{metric}_spectrogram.html'
                        plot_spectrogram(f, t, z_norm, f'{label} {metric}', spec_path, 'Horizontal bands suggest periodic behavior; vertical streaks indicate short bursts or user actions.', normalized=is_normalized, window_start=display_window_start, capture_start=capture_start)
                    else:
                        bounds = (float(z.min()), float(z.max()))
                        z_clipped = _clip_spectrogram_db(z, bounds)
                        spec_path = pcap_dir / f'{metric}_spectrogram.html'
                        plot_spectrogram(f, t, z_clipped, f'{label} {metric}', spec_path, 'Horizontal bands suggest periodic behavior; vertical streaks indicate short bursts or user actions.', db_scale=True, window_start=display_window_start, capture_start=capture_start)
                    plot_files.append((f'{metric.upper()} Spectrogram', spec_path))

            # Generate time series plot
            ts_path = pcap_dir / 'time_series.html'
            plot_time_series(ts_df, label, ts_path, 'Counts per analysis bin; use this to spot steady plateaus, bursts, and user-driven spikes.', window_start=display_window_start, capture_start=capture_start)
            plot_files.append(('Time Series', ts_path))
            
            # Generate wavelet features (if we have enough data)
            if len(ts_df) > cfg.stft_window:
                try:
                    wavelet_features_dict = wavelet_features(ts_df['packet_count'].to_numpy(), cfg.wavelet, cfg.wavelet_level)
                    if wavelet_features_dict:
                        wavelet_features_df = pd.DataFrame([wavelet_features_dict])
                        wavelet_features_df.to_csv(tables_dir / f'{label}_wavelet_features.csv', index=False)
                except Exception as e:
                    print(f'[yellow]Wavelet features failed: {e}[/yellow]')
            
            # Generate flow-level LaFFT features
            try:
                flows_df = flow_lafft_features(all_packets, cfg.flow_pkt_limit)
                if len(flows_df) > 0:
                    flows_df.to_csv(tables_dir / f'{label}_lafft_flows.csv', index=False)
            except Exception as e:
                print(f'[yellow]LaFFT features failed: {e}[/yellow]')
            
            # Generate dashboard
            _generate_pcap_index(label, plot_files, pcap_dir, auto_refresh=5, flows_link=cfg.enable_flow_analysis)

            if flow_tracker and flows_dir:
                flow_names = flow_tracker.get_flow_names()
                flow_grid_data = []
                flow_spectrograms = []
                current_time = time.time()
                window_start_time = current_time - spectrogram_duration_sec if spectrogram_duration_sec > 0 else 0

                for flow_name in flow_names:
                    if spectrogram_duration_sec > 0:
                        flow_packets = flow_tracker.get_flow_packets_in_window(flow_name, window_start_time)
                    else:
                        flow_packets = flow_tracker.get_flow_packets(flow_name)

                    flow_dir = flows_dir / flow_name
                    flow_dir.mkdir(parents=True, exist_ok=True)

                    flow_plot_files = []

                    if spectrogram_duration_sec > 0:
                        window_start, flow_ts_df = _build_flow_time_series(
                            flow_packets, cfg.bin_ms, spectrogram_duration_sec, current_time
                        )
                    else:
                        flow_ts_df = build_time_series(flow_packets, cfg.bin_ms) if flow_packets else pd.DataFrame(columns=['bin_idx', 'time_s', 'packet_count', 'byte_count'])
                        window_start = None

                    if flow_ts_df.empty and spectrogram_duration_sec > 0:
                        window_bins = int(spectrogram_duration_sec * 1000 / cfg.bin_ms)
                        empty_bins = []
                        for i in range(window_bins):
                            rel_time = i * (cfg.bin_ms / 1000.0)
                            empty_bins.append({
                                'bin_idx': i,
                                'time_s': rel_time,
                                'packet_count': 0,
                                'byte_count': 0
                            })
                        flow_ts_df = pd.DataFrame(empty_bins)
                        window_start = window_start_time

                    flow_ts_df.to_csv(tables_dir / f'flow_{flow_name}_time_series.csv', index=False)

                    for metric in ['packet_count', 'byte_count']:
                        arr = flow_ts_df[metric].to_numpy(dtype=float)

                        x = arr - arr.mean()
                        fft = np.fft.rfft(x)
                        freqs = np.fft.rfftfreq(len(x), d=sample_period)
                        mag = np.abs(fft)

                        spec_df = pd.DataFrame({'freq_hz': freqs, 'magnitude': mag, 'metric': metric})
                        spec_df_plot = spec_df[spec_df['freq_hz'] > 0]

                        spec_df.to_csv(tables_dir / f'flow_{flow_name}_{metric}_spectrum.csv', index=False)

                        fft_path = flow_dir / f'{metric}_fft.html'
                        plot_fft_spectrum(spec_df_plot, flow_name, fft_path, 'Low frequencies represent slow traffic variation; peaks suggest periodic packetization or burst cycles.')
                        flow_plot_files.append((f'{metric.upper()} FFT', fft_path))

                        arr = apply_frequency_filter(
                            arr, sample_period,
                            cfg.filter_enable, cfg.filter_type, cfg.filter_mode, cfg.filter_order,
                            cfg.filter_cutoff_low, cfg.filter_cutoff_high,
                            cfg.filter_passband_ripple_db, cfg.filter_stopband_atten_db,
                        )

                        f, t, z = stft_spectrogram(arr, sample_period, cfg.stft_window, cfg.stft_overlap_ratio, as_db=(not use_linear))
                        if z.size:
                            if use_global:
                                flow_spectrograms.append((flow_name, metric, f.copy(), t.copy(), z.copy(), window_start))
                            else:
                                if use_linear:
                                    z_norm, is_normalized = _normalize_spectrogram_linear(z, None)
                                    spec_path = flow_dir / f'{metric}_spectrogram.html'
                                    plot_spectrogram(f, t, z_norm, f'{flow_name} {metric}', spec_path, 'Horizontal bands suggest periodic behavior; vertical streaks indicate short bursts or user actions.', normalized=is_normalized, window_start=window_start, capture_start=capture_start)
                                else:
                                    bounds = (float(z.min()), float(z.max()))
                                    z_clipped = _clip_spectrogram_db(z, bounds)
                                    spec_path = flow_dir / f'{metric}_spectrogram.html'
                                    plot_spectrogram(f, t, z_clipped, f'{flow_name} {metric}', spec_path, 'Horizontal bands suggest periodic behavior; vertical streaks indicate short bursts or user actions.', db_scale=True, window_start=window_start, capture_start=capture_start)
                                flow_plot_files.append((f'{metric.upper()} Spectrogram', spec_path))
                                if metric == 'packet_count':
                                    flow_grid_data.append((flow_name, spec_path))

                    ts_path = flow_dir / 'time_series.html'
                    plot_time_series(flow_ts_df, flow_name, ts_path, 'Counts per analysis bin; use this to spot steady plateaus, bursts, and user-driven spikes.', window_start=window_start, capture_start=capture_start)
                    flow_plot_files.append(('Time Series', ts_path))

                    _generate_flow_index(flow_name, flow_plot_files, flow_dir)

                if use_global and flow_spectrograms:
                    all_vals = np.concatenate([z.ravel() for _, _, _, _, z, _ in flow_spectrograms if z.size])
                    if all_vals.size > 0:
                        global_min = float(all_vals.min())
                        global_max = float(all_vals.max())
                        global_bounds = (global_min, global_max)

                        for flow_name, metric, f, t, z, flow_window_start in flow_spectrograms:
                            flow_dir = flows_dir / flow_name
                            if use_linear:
                                z_norm, _ = _normalize_spectrogram_linear(z.copy(), global_bounds)
                                spec_path = flow_dir / f'{metric}_spectrogram.html'
                                plot_spectrogram(f, t, z_norm, f'{flow_name} {metric}', spec_path, 'Horizontal bands suggest periodic behavior; vertical streaks indicate short bursts or user actions.', normalized=True, window_start=flow_window_start, capture_start=capture_start)
                            else:
                                z_clipped = _clip_spectrogram_db(z.copy(), global_bounds)
                                spec_path = flow_dir / f'{metric}_spectrogram.html'
                                plot_spectrogram(f, t, z_clipped, f'{flow_name} {metric}', spec_path, 'Horizontal bands suggest periodic behavior; vertical streaks indicate short bursts or user actions.', db_scale=True, window_start=flow_window_start, capture_start=capture_start)
                            if metric == 'packet_count':
                                flow_grid_data.append((flow_name, spec_path))

                current_time = time.time()
                flow_times = flow_tracker.get_flows_with_last_times()
                _generate_flows_overview(flow_grid_data, flow_times, flows_dir, current_time, spectrogram_duration_sec)

            print(f'Update {update_count}: processed {len(all_packets)} packets')

    except KeyboardInterrupt:
        pass

    summary = {
        'mode': 'live',
        'updates': update_count,
        'total_packets': len(all_packets),
        'label': label,
        'output_dir': str(cfg.output_dir),
    }
    if cfg.enable_flow_analysis and flow_tracker:
        summary['flows_tracked'] = len(flow_tracker.get_flow_names())
        summary['flows'] = flow_tracker.get_flow_names()
    with open(cfg.output_dir / 'summary.json', 'w', encoding='utf-8') as fh:
        json.dump(summary, fh, indent=2)
    return summary

def _generate_aggregate_index(output_dir: Path, plot_files: list[tuple[str, Path]]):
    """Generate index page for aggregated plots."""
    cards = []
    for title, path in plot_files:
        cards.append(f'''
        <a href="{path.name}" class="card">
            <h3>{title}</h3>
            <p>View {title}</p>
        </a>''')

    html = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>Aggregated Plots</title>
    <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }}
        header {{ background: #2c3e50; color: white; padding: 20px; margin: -20px -20px 20px -20px; }}
        h1 {{ margin: 0; }}
        section {{ background: white; padding: 20px; margin-bottom: 20px; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        h2 {{ color: #2c3e50; margin-top: 0; }}
        .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 20px; }}
        a.card {{ display: block; background: white; padding: 20px; border-radius: 8px; text-decoration: none; color: inherit; box-shadow: 0 2px 4px rgba(0,0,0,0.1); transition: transform 0.2s, box-shadow 0.2s; }}
        a.card:hover {{ transform: translateY(-2px); box-shadow: 0 4px 8px rgba(0,0,0,0.15); }}
        a.card h3 {{ margin: 0 0 10px 0; color: #3498db; }}
        a.card p {{ margin: 0; color: #7f8c8d; }}
    </style>
</head>
<body>
    <header><h1>Aggregated Plots</h1></header>
    <section>
        <h2>Available Aggregations</h2>
        <div class="grid">
            {chr(10).join(cards)}
        </div>
    </section>
</body>
</html>'''
    with open(output_dir / 'index.html', 'w', encoding='utf-8') as f:
        f.write(html)


def _load_time_series(tables_dir: Path, label: str) -> tuple[pd.DataFrame | None, Path | None]:
    """Load time series DataFrame from tables directory.

    Args:
        tables_dir: Path to the tables/ directory (e.g. results/tables).
        label: Pcap label.


    Returns:
        Tuple of (DataFrame or None, table_path or None).
    """
    csv_path = tables_dir / f'{label}_time_series.csv'
    if csv_path.exists():
        try:
            df = pd.read_csv(csv_path)
            return df, csv_path
        except Exception:
            return None, None
    return None, None


def _load_spectrum(tables_dir: Path, label: str, metric_col: str) -> tuple[pd.DataFrame | None, Path | None]:
    """Load FFT spectrum DataFrame from tables directory.

    Args:
        tables_dir: Path to the tables/ directory.
        label: Pcap label.
        metric_col: Column name suffix (e.g. "packet_count", "byte_count").

    Returns:
        Tuple of (DataFrame or None, table_path or None).
    """
    csv_path = tables_dir / f'{label}_{metric_col}_spectrum.csv'
    if csv_path.exists():
        try:
            df = pd.read_csv(csv_path)
            return df, csv_path
        except Exception:
            return None, None
    return None, None


def _compute_spectrogram(
    tables_dir: Path,
    label: str,
    metric: str,
    stft_window: int,
    stft_overlap_ratio: float,
    bin_ms: int,
    as_db: bool = False,
) -> tuple[np.ndarray, np.ndarray, np.ndarray] | None:
    """Recompute spectrogram from time series CSV.

    Args:
        tables_dir: Path to the tables/ directory.
        label: Pcap label.
        metric: "packet" or "byte".
        stft_window: STFT window size.
        stft_overlap_ratio: STFT overlap ratio.
        bin_ms: Bin width in milliseconds.
        as_db: If True, return magnitude in decibels.

    Returns:
        Tuple of (freqs, times, z) or None.
    """
    csv_path = tables_dir / f'{label}_time_series.csv'
    if not csv_path.exists():
        return None
    try:
        df = pd.read_csv(csv_path)
        col = f'{metric}_count'
        if col not in df.columns:
            return None
        series = df[col].to_numpy(dtype=float)
        sample_period = bin_ms / 1000.0
        f, t, z = stft_spectrogram(series, sample_period, stft_window, stft_overlap_ratio, as_db=as_db)
        return f.copy(), t.copy(), z.copy()
    except Exception:
        return None


def run_aggregate(cfg: AggConfig) -> dict:
    """Aggregate existing plots into combined figures."""
    figures_dir = cfg.input_dir
    output_dir = cfg.output_dir
    tables_dir = figures_dir.parent / 'tables'
    output_dir.mkdir(parents=True, exist_ok=True)

    plot_files = []

    pcap_names_set = list(cfg.pcap_names)
    available_labels = [d.name for d in figures_dir.iterdir() if d.is_dir() and not d.name.startswith('.')]
    missing = [n for n in pcap_names_set if n not in available_labels]
    if missing:
        print(f'[yellow]Warning: missing pcap directories: {missing}[/yellow]')
    valid_labels = [n for n in pcap_names_set if n in available_labels]
    if not valid_labels:
        print('[red]No valid pcap directories found[/red]')
        return {'aggregated': [], 'missing': missing, 'output_dir': str(output_dir)}

    names_suffix = "_".join(valid_labels)
    desc_prefix = f"Aggregated plots for: {', '.join(valid_labels)}"

    plot_type = cfg.plot_type
    use_linear = cfg.spec_scale_mode == "linear"
    as_db = not use_linear

    # --- Spectrogram aggregation ---
    if plot_type in ('spectrogram', 'all'):
        spectrograms_packet = []
        spectrograms_byte = []
        for label in valid_labels:
            spec_packet = _compute_spectrogram(tables_dir, label, 'packet', 256, 0.75, 20, as_db=as_db)
            if spec_packet is not None:
                spectrograms_packet.append((label,) + spec_packet)
            spec_byte = _compute_spectrogram(tables_dir, label, 'byte', 256, 0.75, 20, as_db=as_db)
            if spec_byte is not None:
                spectrograms_byte.append((label,) + spec_byte)

        if spectrograms_packet:
            out_path = output_dir / f'spectrogram_packet_{names_suffix}.html'
            plot_aggregate_spectrogram(spectrograms_packet, out_path, desc_prefix, metric='packet', use_linear=use_linear)
            plot_files.append(('Packet Spectrogram', out_path))

        if spectrograms_byte:
            out_path = output_dir / f'spectrogram_byte_{names_suffix}.html'
            plot_aggregate_spectrogram(spectrograms_byte, out_path, desc_prefix, metric='byte', use_linear=use_linear)
            plot_files.append(('Byte Spectrogram', out_path))

    # --- FFT aggregation ---
    if plot_type in ('fft', 'all'):
        spectra_packet = []
        spectra_byte = []
        for label in valid_labels:
            spec_df, _ = _load_spectrum(tables_dir, label, 'packet_count')
            if spec_df is not None:
                spectra_packet.append((label, spec_df))
            spec_df, _ = _load_spectrum(tables_dir, label, 'byte_count')
            if spec_df is not None:
                spectra_byte.append((label, spec_df))

        if spectra_packet:
            out_path = output_dir / f'fft_packet_{names_suffix}.html'
            plot_aggregate_fft(spectra_packet, out_path, desc_prefix, metric='packet')
            plot_files.append(('Packet FFT', out_path))
        if spectra_byte:
            out_path = output_dir / f'fft_byte_{names_suffix}.html'
            plot_aggregate_fft(spectra_byte, out_path, desc_prefix, metric='byte')
            plot_files.append(('Byte FFT', out_path))

    # --- Time series aggregation ---
    if plot_type in ('time_series', 'all'):
        ts_data = []
        for label in valid_labels:
            ts_df, _ = _load_time_series(tables_dir, label)
            if ts_df is not None:
                ts_data.append((label, ts_df))
        ts_packet = ts_data
        ts_byte = ts_data

        if ts_packet:
            out_path = output_dir / f'time_series_packet_{names_suffix}.html'
            plot_aggregate_line_chart(ts_packet, out_path, desc_prefix, metric='packet')
            plot_files.append(('Packet Time Series', out_path))
        if ts_byte:
            out_path = output_dir / f'time_series_byte_{names_suffix}.html'
            plot_aggregate_line_chart(ts_byte, out_path, desc_prefix, metric='byte')
            plot_files.append(('Byte Time Series', out_path))

    _generate_aggregate_index(output_dir, plot_files)

    print(f'[bold green]Aggregation complete[/bold green]: {len(plot_files)} files written')
    return {
        'aggregated': [f'{p[0]} ({p[1].name})' for p in plot_files],
        'pcap_names': valid_labels,
        'output_dir': str(output_dir),
    }
