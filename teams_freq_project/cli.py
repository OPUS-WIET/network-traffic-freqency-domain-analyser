"""CLI for Teams Frequency Analysis."""

from __future__ import annotations
from pathlib import Path
import json
import signal
import sys
import typer
from rich import print
from .config import AnalysisConfig, AggConfig
from .pipeline import run_analysis, run_live_analysis, run_aggregate
from . import yaml_loader

app = typer.Typer(add_completion=False, help='Frequency-domain analysis for Teams pcaps')


# Shared CLI argument definitions for common options
COMMON_OPTIONS = {
    "bin_ms": (int, 20),
    "flow_pkt_limit": (int, 64),
    "stft_window": (int, 256),
    "stft_overlap_ratio": (float, 0.75),
    "wavelet": (str, "db1"),
    "wavelet_level": (int, 2),
    "top_n_freq": (int, 32),
    "spec_norm_mode": (str, "per-pcap"),
    "spec_scale_mode": (str, "linear"),
    "filter_enable": (bool, False),
    "filter_type": (str, "butterworth"),
    "filter_mode": (str, "lowpass"),
    "filter_order": (int, 4),
    "filter_cutoff_low": (float, 0.0),
    "filter_cutoff_high": (float, 0.0),
    "filter_passband_ripple_db": (float, 1.0),
    "filter_stopband_atten_db": (float, 40.0),
}


def _load_config_from_yaml(load_path: Path, command_mode: str) -> AnalysisConfig:
    """Load configuration from YAML file for specified mode.

    Args:
        load_path: Path to YAML config file.
        command_mode: 'analyze' or 'live'.

    Returns:
        AnalysisConfig instance.

    Raises:
        typer.BadParameter: If config is invalid or mode doesn't match.
    """
    try:
        config_dict = yaml_loader.load_config(load_path)
    except yaml_loader.ConfigValidationError as e:
        raise typer.BadParameter(str(e))
    except FileNotFoundError as e:
        raise typer.BadParameter(str(e))

    try:
        return yaml_loader.config_to_analysis_config(config_dict, command_mode)
    except yaml_loader.ConfigValidationError as e:
        raise typer.BadParameter(str(e))


def _merge_cli_args(cfg: AnalysisConfig, cli_args: dict):
    """Merge CLI arguments into config, only overriding non-None values."""
    for key, value in cli_args.items():
        if value is not None:
            setattr(cfg, key, value)


def _build_config_from_args(
    input_dir: Path = None,
    output_dir: Path = None,
    interface: str = None,
    bin_ms: int = None,
    flow_pkt_limit: int = None,
    stft_window: int = None,
    stft_overlap_ratio: float = None,
    wavelet: str = None,
    wavelet_level: int = None,
    top_n_freq: int = None,
    spec_norm_mode: str = None,
    spec_scale_mode: str = None,
    update_interval: int = None,
    capture_rotation_sec: int = None,
    live_label: str = None,
    spectrogram_duration_sec: int = None,
    enable_flow_analysis: bool = None,
    max_flows_tracked: int = None,
    start_sec: float = None,
    end_sec: float = None,
    filter_enable: bool = None,
    filter_type: str = None,
    filter_mode: str = None,
    filter_order: int = None,
    filter_cutoff_low: float = None,
    filter_cutoff_high: float = None,
    filter_passband_ripple_db: float = None,
    filter_stopband_atten_db: float = None,
    is_live: bool = False,
) -> AnalysisConfig:
    """Build AnalysisConfig from CLI arguments with defaults."""
    if is_live:
        return AnalysisConfig(
            input_dir=Path('/tmp'),
            output_dir=output_dir if output_dir else Path('./results'),
            interface=interface,
            update_interval=update_interval if update_interval is not None else 5,
            capture_rotation_sec=capture_rotation_sec if capture_rotation_sec is not None else 60,
            bin_ms=bin_ms if bin_ms is not None else 20,
            flow_pkt_limit=flow_pkt_limit if flow_pkt_limit is not None else 64,
            stft_window=stft_window if stft_window is not None else 256,
            stft_overlap_ratio=stft_overlap_ratio if stft_overlap_ratio is not None else 0.75,
            wavelet=wavelet if wavelet is not None else "db1",
            wavelet_level=wavelet_level if wavelet_level is not None else 2,
            top_n_freq=top_n_freq if top_n_freq is not None else 32,
            spec_norm_mode=spec_norm_mode if spec_norm_mode is not None else "per-pcap",
            spec_scale_mode=spec_scale_mode if spec_scale_mode is not None else "linear",
            spectrogram_duration_sec=spectrogram_duration_sec if spectrogram_duration_sec is not None else 300,
            live_label=live_label if live_label is not None else "live",
            enable_flow_analysis=enable_flow_analysis if enable_flow_analysis is not None else True,
            max_flows_tracked=max_flows_tracked if max_flows_tracked is not None else 32,
            filter_enable=filter_enable if filter_enable is not None else False,
            filter_type=filter_type if filter_type is not None else "butterworth",
            filter_mode=filter_mode if filter_mode is not None else "lowpass",
            filter_order=filter_order if filter_order is not None else 4,
            filter_cutoff_low=filter_cutoff_low if filter_cutoff_low is not None else 0.0,
            filter_cutoff_high=filter_cutoff_high if filter_cutoff_high is not None else 0.0,
            filter_passband_ripple_db=filter_passband_ripple_db if filter_passband_ripple_db is not None else 1.0,
            filter_stopband_atten_db=filter_stopband_atten_db if filter_stopband_atten_db is not None else 40.0,
        )
    else:
        return AnalysisConfig(
            input_dir=input_dir,
            output_dir=output_dir if output_dir else Path('./results'),
            bin_ms=bin_ms if bin_ms is not None else 20,
            flow_pkt_limit=flow_pkt_limit if flow_pkt_limit is not None else 64,
            stft_window=stft_window if stft_window is not None else 256,
            stft_overlap_ratio=stft_overlap_ratio if stft_overlap_ratio is not None else 0.75,
            wavelet=wavelet if wavelet is not None else "db1",
            wavelet_level=wavelet_level if wavelet_level is not None else 2,
            top_n_freq=top_n_freq if top_n_freq is not None else 32,
            start_sec=start_sec if start_sec is not None else 0.0,
            end_sec=end_sec if end_sec is not None else 0.0,
            spec_norm_mode=spec_norm_mode if spec_norm_mode is not None else "per-pcap",
            spec_scale_mode=spec_scale_mode if spec_scale_mode is not None else "linear",
            filter_enable=filter_enable if filter_enable is not None else False,
            filter_type=filter_type if filter_type is not None else "butterworth",
            filter_mode=filter_mode if filter_mode is not None else "lowpass",
            filter_order=filter_order if filter_order is not None else 4,
            filter_cutoff_low=filter_cutoff_low if filter_cutoff_low is not None else 0.0,
            filter_cutoff_high=filter_cutoff_high if filter_cutoff_high is not None else 0.0,
            filter_passband_ripple_db=filter_passband_ripple_db if filter_passband_ripple_db is not None else 1.0,
            filter_stopband_atten_db=filter_stopband_atten_db if filter_stopband_atten_db is not None else 40.0,
        )


def _validate_config(cfg: AnalysisConfig):
    """Validate configuration parameters."""
    if cfg.spec_norm_mode not in ("per-pcap", "global"):
        raise typer.BadParameter("spec_norm_mode must be 'per-pcap' or 'global'")
    if cfg.spec_scale_mode not in ("linear", "log"):
        raise typer.BadParameter("spec_scale_mode must be 'linear' or 'log'")
    if cfg.filter_type not in ("butterworth", "chebyshev1", "chebyshev2", "bessel", "elliptic"):
        raise typer.BadParameter("filter_type must be butterworth, chebyshev1, chebyshev2, bessel, or elliptic")
    if cfg.filter_mode not in ("lowpass", "highpass", "bandpass", "bandstop"):
        raise typer.BadParameter("filter_mode must be lowpass, highpass, bandpass, or bandstop")


def _parse_name_list(names_str: str) -> list[str]:
    """Split a comma or space-separated string of names into a list.

    Args:
        names_str: Comma or space-separated string of names.

    Returns:
        List of individual names.
    """
    parts = names_str.replace(',', ' ').split()
    return [p.strip() for p in parts if p.strip()]


@app.command()
def analyze(
    input_dir: Path = typer.Option(None, exists=True, file_okay=False, dir_okay=True, help='Directory containing pcap files'),
    output_dir: Path = typer.Option(None, help='Directory for reports, tables, and interactive plotly figures'),
    load: Path = typer.Option(None, exists=True, file_okay=True, dir_okay=False, help='Load configuration from YAML file'),
    bin_ms: int = typer.Option(None, help='Time-bin width in milliseconds for aggregate series'),
    flow_pkt_limit: int = typer.Option(None, help='Packets per flow for LaFFT vectors'),
    stft_window: int = typer.Option(None, help='STFT window length in samples'),
    stft_overlap_ratio: float = typer.Option(None, help='STFT overlap ratio'),
    wavelet: str = typer.Option(None, help='Wavelet family name'),
    wavelet_level: int = typer.Option(None, help='Wavelet decomposition level'),
    top_n_freq: int = typer.Option(None, help='How many FFT bins to keep as explicit features'),
    start_sec: float = typer.Option(None, help='Start processing at N seconds into capture'),
    end_sec: float = typer.Option(None, help='Stop processing at N seconds (0=end of capture)'),
    spec_norm_mode: str = typer.Option(None, help='Normalization: per-pcap or global', case_sensitive=False),
    spec_scale_mode: str = typer.Option(None, help='Scale: linear or log', case_sensitive=False),
    filter_enable: bool = typer.Option(None, help='Enable frequency-domain filtering before STFT'),
    filter_type: str = typer.Option(None, help='Filter type: butterworth, chebyshev1, chebyshev2, bessel, elliptic'),
    filter_mode: str = typer.Option(None, help='Filter mode: lowpass, highpass, bandpass, bandstop'),
    filter_order: int = typer.Option(None, help='Filter order'),
    filter_cutoff_low: float = typer.Option(None, help='Low cutoff frequency in Hz (for highpass, bandpass, bandstop)'),
    filter_cutoff_high: float = typer.Option(None, help='High cutoff frequency in Hz (for lowpass, bandpass, bandstop)'),
    filter_passband_ripple_db: float = typer.Option(None, help='Passband ripple in dB (for Chebyshev I, Elliptic)'),
    filter_stopband_atten_db: float = typer.Option(None, help='Stopband attenuation in dB (for Chebyshev II, Elliptic)'),
):
    """Analyze pcap files for frequency-domain features.

    Runs aggregate FFT/STFT analysis, flow-level LaFFT fingerprinting,
    and generates interactive Plotly visualizations.

    Args:
        input_dir: Directory containing .pcap or .pcapng files.
        output_dir: Directory for output CSV tables and HTML figures.
        bin_ms: Time resolution for aggregate time series bins.
        flow_pkt_limit: Number of packets per flow for LaFFT features.
        stft_window: STFT window size in samples.
        stft_overlap_ratio: STFT window overlap (0.0-1.0).
        wavelet: PyWavelets wavelet family name.
        wavelet_level: Number of DWT decomposition levels.
        top_n_freq: Number of FFT magnitude bins to export.
        start_sec: Skip packets before this timestamp.
        end_sec: Stop processing at this timestamp.
        spec_norm_mode: Spectrogram normalization ("per-pcap" or "global").
        spec_scale_mode: Spectrogram scale ("linear" or "log").
        filter_enable: Enable frequency-domain filtering before STFT.
        filter_type: Filter family (butterworth, chebyshev1, chebyshev2, bessel, elliptic).
        filter_mode: Filter mode (lowpass, highpass, bandpass, bandstop).
        filter_order: Filter order.
        filter_cutoff_low: Low cutoff frequency in Hz.
        filter_cutoff_high: High cutoff frequency in Hz.
        filter_passband_ripple_db: Passband ripple in dB.
        filter_stopband_atten_db: Stopband attenuation in dB.

    Returns:
        Dictionary with analysis summary.
    """
    if load:
        cfg = _load_config_from_yaml(load, "analyze")
        _merge_cli_args(cfg, {
            "input_dir": input_dir,
            "output_dir": output_dir,
            "bin_ms": bin_ms,
            "flow_pkt_limit": flow_pkt_limit,
            "stft_window": stft_window,
            "stft_overlap_ratio": stft_overlap_ratio,
            "wavelet": wavelet,
            "wavelet_level": wavelet_level,
            "top_n_freq": top_n_freq,
            "start_sec": start_sec,
            "end_sec": end_sec,
            "spec_norm_mode": spec_norm_mode,
            "spec_scale_mode": spec_scale_mode,
            "filter_enable": filter_enable,
            "filter_type": filter_type,
            "filter_mode": filter_mode,
            "filter_order": filter_order,
            "filter_cutoff_low": filter_cutoff_low,
            "filter_cutoff_high": filter_cutoff_high,
            "filter_passband_ripple_db": filter_passband_ripple_db,
            "filter_stopband_atten_db": filter_stopband_atten_db,
        })
        if cfg.input_dir is None or not cfg.input_dir.exists():
            raise typer.BadParameter("input_dir is required and must exist")
    else:
        if input_dir is None:
            raise typer.BadParameter("input_dir is required. Use --input-dir or --load config.yaml")
        if not input_dir.exists():
            raise typer.BadParameter(f"input_dir does not exist: {input_dir}")
        cfg = _build_config_from_args(
            input_dir=input_dir,
            output_dir=output_dir,
            bin_ms=bin_ms,
            flow_pkt_limit=flow_pkt_limit,
            stft_window=stft_window,
            stft_overlap_ratio=stft_overlap_ratio,
            wavelet=wavelet,
            wavelet_level=wavelet_level,
            top_n_freq=top_n_freq,
            start_sec=start_sec,
            end_sec=end_sec,
            spec_norm_mode=spec_norm_mode,
            spec_scale_mode=spec_scale_mode,
            filter_enable=filter_enable,
            filter_type=filter_type,
            filter_mode=filter_mode,
            filter_order=filter_order,
            filter_cutoff_low=filter_cutoff_low,
            filter_cutoff_high=filter_cutoff_high,
            filter_passband_ripple_db=filter_passband_ripple_db,
            filter_stopband_atten_db=filter_stopband_atten_db,
            is_live=False,
        )

    _validate_config(cfg)
    summary = run_analysis(cfg)
    print('[bold green]Analysis complete[/bold green]')
    print(json.dumps(summary, indent=2))


def _list_interfaces():
    try:
        from .live_capture import LiveCapture
        return LiveCapture.get_available_interfaces()
    except Exception:
        return []


@app.command()
def live(
    interface: str = typer.Option(None, help='Network interface to capture from (e.g., eth0, wlan0)'),
    output_dir: Path = typer.Option(None, help='Directory for spectrogram dashboard and plots'),
    load: Path = typer.Option(None, exists=True, file_okay=True, dir_okay=False, help='Load configuration from YAML file'),
    update_interval: int = typer.Option(None, help='Update interval in seconds for live spectrogram'),
    capture_rotation_sec: int = typer.Option(None, help='Rotation interval in seconds for captured pcap files'),
    bin_ms: int = typer.Option(None, help='Time-bin width in milliseconds for aggregate series'),
    flow_pkt_limit: int = typer.Option(None, help='Packets per flow for LaFFT vectors'),
    stft_window: int = typer.Option(None, help='STFT window length in samples'),
    stft_overlap_ratio: float = typer.Option(None, help='STFT overlap ratio'),
    wavelet: str = typer.Option(None, help='Wavelet family name'),
    wavelet_level: int = typer.Option(None, help='Wavelet decomposition level'),
    top_n_freq: int = typer.Option(None, help='How many FFT bins to keep as explicit features'),
    spec_norm_mode: str = typer.Option(None, help='Normalization: per-pcap or global', case_sensitive=False),
    spec_scale_mode: str = typer.Option(None, help='Scale: linear or log', case_sensitive=False),
    spectrogram_duration_sec: int = typer.Option(None, help='Duration of spectrogram X-axis in seconds (rolling window). Use --spectrogram-duration-sec to control the time window shown in plots'),
    live_label: str = typer.Option(None, help='Label prefix for live capture output'),
    enable_flow_analysis: bool = typer.Option(None, help='Enable per-flow analysis in live mode'),
    max_flows_tracked: int = typer.Option(None, help='Maximum number of flows to track in live mode'),
    filter_enable: bool = typer.Option(None, help='Enable frequency-domain filtering before STFT'),
    filter_type: str = typer.Option(None, help='Filter type: butterworth, chebyshev1, chebyshev2, bessel, elliptic'),
    filter_mode: str = typer.Option(None, help='Filter mode: lowpass, highpass, bandpass, bandstop'),
    filter_order: int = typer.Option(None, help='Filter order'),
    filter_cutoff_low: float = typer.Option(None, help='Low cutoff frequency in Hz (for highpass, bandpass, bandstop)'),
    filter_cutoff_high: float = typer.Option(None, help='High cutoff frequency in Hz (for lowpass, bandpass, bandstop)'),
    filter_passband_ripple_db: float = typer.Option(None, help='Passband ripple in dB (for Chebyshev I, Elliptic)'),
    filter_stopband_atten_db: float = typer.Option(None, help='Stopband attenuation in dB (for Chebyshev II, Elliptic)'),
):
    """Capture live network traffic and display real-time spectrogram dashboard.

    Uses scapy to capture packets from a network interface and
    produces a live-updating spectrogram visualization.

    Args:
        interface: Network interface name (e.g., eth0, wlan0).
        output_dir: Directory for spectrogram dashboard and HTML figures.
        update_interval: Seconds between spectrogram updates.
        capture_rotation_sec: Seconds before rotating to new pcap file.
        bin_ms: Time resolution for aggregate time series bins.
        flow_pkt_limit: Number of packets per flow for LaFFT features.
        stft_window: STFT window size in samples.
        stft_overlap_ratio: STFT window overlap (0.0-1.0).
        wavelet: PyWavelets wavelet family name.
        wavelet_level: Number of DWT decomposition levels.
        top_n_freq: Number of FFT magnitude bins to export.
        spec_norm_mode: Spectrogram normalization ("per-pcap" or "global").
        spec_scale_mode: Spectrogram scale ("linear" or "log").
        spectrogram_duration_sec: Duration of spectrogram X-axis in seconds (rolling window).
        live_label: Prefix for output filenames.
        enable_flow_analysis: Enable per-flow analysis in live mode.
        max_flows_tracked: Maximum number of flows to track in live mode.
        filter_enable: Enable frequency-domain filtering before STFT.
        filter_type: Filter family (butterworth, chebyshev1, chebyshev2, bessel, elliptic).
        filter_mode: Filter mode (lowpass, highpass, bandpass, bandstop).
        filter_order: Filter order.
        filter_cutoff_low: Low cutoff frequency in Hz.
        filter_cutoff_high: High cutoff frequency in Hz.
        filter_passband_ripple_db: Passband ripple in dB.
        filter_stopband_atten_db: Stopband attenuation in dB.

    Returns:
        Dictionary with live capture summary including packet counts.
    """
    if load:
        cfg = _load_config_from_yaml(load, "live")
        _merge_cli_args(cfg, {
            "output_dir": output_dir,
            "interface": interface,
            "update_interval": update_interval,
            "capture_rotation_sec": capture_rotation_sec,
            "bin_ms": bin_ms,
            "flow_pkt_limit": flow_pkt_limit,
            "stft_window": stft_window,
            "stft_overlap_ratio": stft_overlap_ratio,
            "wavelet": wavelet,
            "wavelet_level": wavelet_level,
            "top_n_freq": top_n_freq,
            "spec_norm_mode": spec_norm_mode,
            "spec_scale_mode": spec_scale_mode,
            "spectrogram_duration_sec": spectrogram_duration_sec,
            "live_label": live_label,
            "enable_flow_analysis": enable_flow_analysis,
            "max_flows_tracked": max_flows_tracked,
            "filter_enable": filter_enable,
            "filter_type": filter_type,
            "filter_mode": filter_mode,
            "filter_order": filter_order,
            "filter_cutoff_low": filter_cutoff_low,
            "filter_cutoff_high": filter_cutoff_high,
            "filter_passband_ripple_db": filter_passband_ripple_db,
            "filter_stopband_atten_db": filter_stopband_atten_db,
        })
    else:
        if interface is None:
            raise typer.BadParameter("interface is required. Use --interface or --load config.yaml")
        cfg = _build_config_from_args(
            output_dir=output_dir,
            interface=interface,
            update_interval=update_interval,
            capture_rotation_sec=capture_rotation_sec,
            bin_ms=bin_ms,
            flow_pkt_limit=flow_pkt_limit,
            stft_window=stft_window,
            stft_overlap_ratio=stft_overlap_ratio,
            wavelet=wavelet,
            wavelet_level=wavelet_level,
            top_n_freq=top_n_freq,
            spec_norm_mode=spec_norm_mode,
            spec_scale_mode=spec_scale_mode,
            spectrogram_duration_sec=spectrogram_duration_sec,
            live_label=live_label,
            enable_flow_analysis=enable_flow_analysis,
            max_flows_tracked=max_flows_tracked,
            filter_enable=filter_enable,
            filter_type=filter_type,
            filter_mode=filter_mode,
            filter_order=filter_order,
            filter_cutoff_low=filter_cutoff_low,
            filter_cutoff_high=filter_cutoff_high,
            filter_passband_ripple_db=filter_passband_ripple_db,
            filter_stopband_atten_db=filter_stopband_atten_db,
            is_live=True,
        )

    _validate_config(cfg)

    available = _list_interfaces()
    if available and cfg.interface not in available:
        print(f'[yellow]Warning: interface "{cfg.interface}" not found in {available}[/yellow]')
        print(f'[yellow]Available interfaces: {", ".join(available)}[/yellow]')

    print(f'[bold green]Starting live capture on {cfg.interface}[/bold green]')
    print(f'Update interval: {cfg.update_interval}s, pcap rotation: {cfg.capture_rotation_sec}s')
    print('Press Ctrl+C to stop')

    def signal_handler(sig, frame):
        print('\n[yellow]Stopping capture...[/yellow]')
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    summary = run_live_analysis(cfg)
    print('[bold green]Live capture stopped[/bold green]')
    print(json.dumps(summary, indent=2))


@app.command()
def aggregate(
    input_dir: Path = typer.Option(None, exists=True, file_okay=False, dir_okay=True, help='Directory containing per-pcap figure subdirectories (figures/)'),
    output_dir: Path = typer.Option(None, help='Directory for aggregated HTML figures'),
    load: Path = typer.Option(None, exists=True, file_okay=True, dir_okay=False, help='Load configuration from YAML file'),
    pcap_names: str = typer.Option(None, help='Comma-separated pcap stem names to aggregate (quote the whole value)'),
    plot_type: str = typer.Option(None, help='Plot type: spectrogram, fft, time_series, or all'),
    spec_scale_mode: str = typer.Option(None, help='Spectrogram scale: linear or log (dB)'),
):
    """Aggregate existing plots into combined multi-subplot figures.

    Takes a list of pcap names and combines plots of the same type into
    single figures with subplots on a shared scale.

    Args:
        input_dir: Directory containing per-pcap figure subdirectories.
        output_dir: Directory for aggregated figures.
        load: Load configuration from YAML file.
        pcap_names: Comma or space-separated list of pcap stem names to aggregate.
        plot_type: Plot type to aggregate ("spectrogram", "fft", "time_series", "all").
        spec_scale_mode: Spectrogram scale ("linear" or "log" for dB).
    """
    if load:
        config_dict = yaml_loader.load_config(load)
        cfg = yaml_loader.config_to_agg_config(config_dict)
        if input_dir:
            cfg.input_dir = input_dir
        if output_dir:
            cfg.output_dir = output_dir
        if pcap_names:
            cfg.pcap_names = _parse_name_list(pcap_names)
        if plot_type:
            cfg.plot_type = plot_type
        if spec_scale_mode:
            cfg.spec_scale_mode = spec_scale_mode
    else:
        if input_dir is None:
            raise typer.BadParameter("input_dir is required. Use --input-dir or --load config.yaml")
        if pcap_names is None:
            raise typer.BadParameter("pcap_names is required. Use --pcap-names audio video ...")
        if plot_type is None:
            plot_type = "all"
        if spec_scale_mode is None:
            spec_scale_mode = "linear"
        cfg = AggConfig(
            input_dir=input_dir,
            output_dir=output_dir if output_dir else Path('./results/figures/aggregated'),
            pcap_names=_parse_name_list(pcap_names),
            plot_type=plot_type,
            spec_scale_mode=spec_scale_mode,
        )

    if not cfg.input_dir.exists():
        raise typer.BadParameter(f"input_dir does not exist: {cfg.input_dir}")

    if cfg.plot_type not in ('spectrogram', 'fft', 'time_series', 'all'):
        raise typer.BadParameter("plot_type must be 'spectrogram', 'fft', 'time_series', or 'all'")

    if cfg.spec_scale_mode not in ('linear', 'log'):
        raise typer.BadParameter("spec_scale_mode must be 'linear' or 'log'")

    summary = run_aggregate(cfg)
    print('[bold green]Aggregation complete[/bold green]')
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    app()
