"""Plotly visualization functions."""

from __future__ import annotations
import json
import time
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def _write(fig, path: Path, caption: str, description: str, width: int = None, height: int = None):
    """Save Plotly figure to HTML with title and description.

    Args:
        fig: Plotly figure object.
        path: Output file path.
        caption: Short caption for the figure (used as HTML title).
        description: Detailed description shown on the right side in HTML.
        width: Figure width in pixels.
        height: Figure height in pixels.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    layout_kwargs = {}
    if width:
        layout_kwargs['width'] = width
    if height:
        layout_kwargs['height'] = height
    if layout_kwargs:
        fig.update_layout(**layout_kwargs)

    plot_html = fig.to_html(full_html=False, include_plotlyjs='cdn')

    html_content = f'''<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <title>{caption}</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; margin: 20px; }}
        .plot-container {{ display: flex; gap: 24px; align-items: flex-start; }}
        .plot {{ flex: 1; min-width: 0; }}
        .description {{ flex: 0 0 280px; padding: 16px; background: #f8f9fa; border-radius: 8px; }}
        .description h4 {{ margin: 0 0 12px 0; color: #2c3e50; font-size: 16px; }}
        .description p {{ margin: 0; color: #555; font-size: 14px; line-height: 1.6; }}
    </style>
</head>
<body>
    <h3>{caption}</h3>
    <div class="plot-container">
        <div class="plot">{plot_html}</div>
        <div class="description">
            <h4>Description</h4>
            <p>{description}</p>
        </div>
    </div>
</body>
</html>'''

    with open(str(path), 'w', encoding='utf-8') as fh:
        fh.write(html_content)

    with open(str(path) + '.meta.json', 'w', encoding='utf-8') as fh:
        json.dump({'caption': caption, 'description': description}, fh, ensure_ascii=False, indent=2)


def plot_time_series(df: pd.DataFrame, label: str, out: Path, description: str, window_start: float = None, capture_start: float = None):
    """Plot packet count and byte count over time.

    Args:
        df: DataFrame with time_s, packet_count, byte_count columns.
        label: Label for the capture (used in title).
        out: Output file path.
        description: Description text shown on the right side in HTML.
        window_start: Absolute timestamp of window start for proper labeling.
        capture_start: Absolute timestamp of capture start for elapsed time calculation.
    """
    fig = px.line(df, x='time_s', y=['packet_count', 'byte_count'])

    x_label = 'Time s'
    if capture_start is not None:
        current_time = time.time()
        elapsed_seconds = current_time - capture_start

        if window_start is not None:
            window_elapsed_start = window_start - capture_start
            window_elapsed_end = window_start - capture_start + (df['time_s'].max() if len(df) > 0 else 0)

            df_copy = df.copy()
            df_copy['time_s'] = df_copy['time_s'] + window_elapsed_start
            fig = px.line(df_copy, x='time_s', y=['packet_count', 'byte_count'])

            x_label = f'Elapsed time (s) - Current: {elapsed_seconds:.1f}s (showing {window_elapsed_start:.1f}s to {window_elapsed_end:.1f}s)'
        else:
            x_label = f'Elapsed time (s) - Current: {elapsed_seconds:.1f}s'

    fig.update_xaxes(title_text=x_label)
    fig.update_yaxes(title_text='Count')
    _write(fig, out, f'{label} Time Series', description, width=800, height=400)


def plot_fft_spectrum(spec_df: pd.DataFrame, label: str, out: Path, description: str):
    """Plot FFT frequency spectrum.

    Args:
        spec_df: DataFrame with freq_hz, magnitude, metric columns.
        label: Label for the capture.
        out: Output file path.
        description: Description text shown on the right side in HTML.
    """
    fig = px.line(spec_df, x='freq_hz', y='magnitude', color='metric')
    fig.update_xaxes(title_text='Freq Hz')
    fig.update_yaxes(title_text='Magnitude', type='linear')
    _write(fig, out, f'{label} FFT Spectrum', description, width=800, height=400)


def plot_spectrogram(freqs, times, z, label: str, out: Path, description: str, db_scale: bool = False, normalized: bool = False, window_start: float = None, capture_start: float = None):
    """Plot STFT spectrogram as heatmap.

    Args:
        freqs: Frequency bins.
        times: Time bins.
        z: Spectrogram magnitude array.
        label: Label for the capture.
        out: Output file path.
        description: Description text shown on the right side in HTML.
        db_scale: Use decibel scale.
        normalized: Use 0-1 normalization.
        window_start: Absolute timestamp of window start for proper labeling.
        capture_start: Absolute timestamp of capture start for elapsed time calculation.
    """
    if normalized:
        z_display = z
        colorbar_title = 'Normalized'
    elif db_scale:
        z_display = z
        colorbar_title = 'dB'
    else:
        z_display = np.log1p(z)
        colorbar_title = 'log(1+magnitude)'

    fig = go.Figure(data=go.Heatmap(x=times, y=freqs, z=z_display, colorscale='Viridis', colorbar=dict(title=colorbar_title)))

    x_label = 'Time s'
    if capture_start is not None:
        current_time = time.time()
        elapsed_seconds = current_time - capture_start

        if window_start is not None:
            window_elapsed_start = window_start - capture_start
            window_elapsed_end = window_start - capture_start + (np.max(times) if len(times) > 0 else 0)

            adjusted_times = np.array(times) + window_elapsed_start
            fig = go.Figure(data=go.Heatmap(x=adjusted_times, y=freqs, z=z_display, colorscale='Viridis', colorbar=dict(title=colorbar_title)))

            x_label = f'Elapsed time (s) - Current: {elapsed_seconds:.1f}s (showing {window_elapsed_start:.1f}s to {window_elapsed_end:.1f}s)'
        else:
            x_label = f'Elapsed time (s) - Current: {elapsed_seconds:.1f}s'

    fig.update_xaxes(title_text=x_label)
    fig.update_yaxes(title_text='Freq Hz')

    _write(fig, out, f'{label} Spectrogram', description, width=600, height=800)


def plot_similarity_heatmap(df: pd.DataFrame, out: Path, description: str):
    """Plot spectrum similarity matrix heatmap.

    Args:
        df: Similarity matrix DataFrame.
        out: Output file path.
        description: Description text shown on the right side in HTML.
    """
    fig = go.Figure(data=go.Heatmap(z=df.values, x=df.columns, y=df.index, colorscale='Blues'))
    fig.update_xaxes(title_text='Capture')
    fig.update_yaxes(title_text='Capture')
    _write(fig, out, 'Spectrum Similarity Matrix', description, width=600, height=600)


def plot_feature_importance(df: pd.DataFrame, out: Path, description: str):
    """Plot Random Forest feature importance bar chart.

    Args:
        df: DataFrame with feature, importance columns.
        out: Output file path.
        description: Description text shown on the right side in HTML.
    """
    fig = px.bar(df, x='feature', y='importance')
    fig.update_xaxes(title_text='Feature')
    fig.update_yaxes(title_text='Importance')
    _write(fig, out, 'Feature Importance', description, width=800, height=500)


def plot_tsne(df: pd.DataFrame, out: Path, description: str):
    """Plot t-SNE projection of LaFFT features.

    Args:
        df: DataFrame with x, y, label columns.
        out: Output file path.
        description: Description text shown on the right side in HTML.
    """
    fig = px.scatter(df, x='x', y='y', color='label', hover_data=['pcap'])
    fig.update_xaxes(title_text='t-SNE x')
    fig.update_yaxes(title_text='t-SNE y')
    _write(fig, out, 'LaFFT t-SNE Projection', description, width=800, height=600)