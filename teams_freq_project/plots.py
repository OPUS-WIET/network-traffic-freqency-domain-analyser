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
    """Save Plotly figure to HTML with metadata.

    Args:
        fig: Plotly figure object.
        path: Output file path.
        caption: Short caption for the figure.
        description: Detailed description for metadata.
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
    fig.write_html(str(path), include_plotlyjs='cdn')
    with open(str(path) + '.meta.json', 'w', encoding='utf-8') as fh:
        json.dump({'caption': caption, 'description': description}, fh, ensure_ascii=False, indent=2)


def plot_time_series(df: pd.DataFrame, label: str, out: Path, window_start: float = None, capture_start: float = None):
    """Plot packet count and byte count over time.

    Args:
        df: DataFrame with time_s, packet_count, byte_count columns.
        label: Label for the capture (used in title).
        out: Output file path.
        window_start: Absolute timestamp of window start for proper labeling.
        capture_start: Absolute timestamp of capture start for elapsed time calculation.
    """
    fig = px.line(df, x='time_s', y=['packet_count', 'byte_count'], title=f'{label} time series')
    
    # Set proper axis labels based on whether we have timing information
    if capture_start is not None:
        # Calculate actual elapsed time for X-axis
        current_time = time.time()
        elapsed_seconds = current_time - capture_start
        
        # Create proper time labels showing elapsed time from capture start
        if window_start is not None:
            window_elapsed_start = window_start - capture_start
            window_elapsed_end = window_start - capture_start + (df['time_s'].max() if len(df) > 0 else 0)
            
            # Update the time_s values to show elapsed time from capture start
            df_copy = df.copy()
            df_copy['time_s'] = df_copy['time_s'] + window_elapsed_start
            
            fig = px.line(df_copy, x='time_s', y=['packet_count', 'byte_count'], title=f'{label} time series')
            
            x_label = f'Elapsed time (s) - Current: {elapsed_seconds:.1f}s'
            title_suffix = f'<br><span style="font-size:14px; font-weight:normal;">Showing {window_elapsed_start:.1f}s to {window_elapsed_end:.1f}s (total elapsed: {elapsed_seconds:.1f}s)</span>'
        else:
            x_label = f'Elapsed time (s) - Current: {elapsed_seconds:.1f}s'
            title_suffix = f'<br><span style="font-size:14px; font-weight:normal;">Total elapsed: {elapsed_seconds:.1f}s</span>'
        
        fig.update_layout(title={'text': f'{label} packet and byte counts{title_suffix}'})
        fig.update_xaxes(title_text=x_label)
    else:
        x_label = 'Time s'
        fig.update_layout(title={'text': f'{label} packet and byte counts<br><span style="font-size:14px; font-weight:normal;">Counts per analysis bin; use this to spot steady plateaus, bursts, and user-driven spikes.</span>'})
        fig.update_xaxes(title_text=x_label)
    
    fig.update_yaxes(title_text='Count')
    _write(fig, out, f'{label} time series', 'Interactive line chart of packet and byte counts over time.', width=800, height=400)


def plot_fft_spectrum(spec_df: pd.DataFrame, label: str, out: Path):
    """Plot FFT frequency spectrum.

    Args:
        spec_df: DataFrame with freq_hz, magnitude, metric columns.
        label: Label for the capture.
        out: Output file path.
    """
    fig = px.line(spec_df, x='freq_hz', y='magnitude', color='metric', title=f'{label} fft spectrum')
    fig.update_layout(title={'text': f'{label} aggregate FFT spectrum<br><span style="font-size:14px; font-weight:normal;">Low frequencies represent slow traffic variation; peaks suggest periodic packetization or burst cycles.</span>'})
    fig.update_xaxes(title_text='Freq Hz')
    fig.update_yaxes(title_text='Magnitude', type='linear')
    _write(fig, out, f'{label} FFT spectrum', 'Interactive frequency spectrum for packet-count and byte-count signals.', width=800, height=400)


def plot_spectrogram(freqs, times, z, label: str, out: Path, db_scale: bool = False, normalized: bool = False, window_start: float = None, capture_start: float = None):
    """Plot STFT spectrogram as heatmap.

    Args:
        freqs: Frequency bins.
        times: Time bins.
        z: Spectrogram magnitude array.
        label: Label for the capture.
        out: Output file path.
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
    scale_label = 'linear' if normalized else ('dB' if db_scale else 'log')
    
    # Create the spectrogram figure
    fig = go.Figure(data=go.Heatmap(x=times, y=freqs, z=z_display, colorscale='Viridis', colorbar=dict(title=colorbar_title)))
    
    # Set proper axis labels based on whether we have timing information
    if capture_start is not None:
        current_time = time.time()
        elapsed_seconds = current_time - capture_start
        
        if window_start is not None:
            window_elapsed_start = window_start - capture_start
            # Use len() > 0 instead of truth value check for numpy arrays
            window_elapsed_end = window_start - capture_start + (np.max(times) if len(times) > 0 else 0)
            
            # Update the times to show elapsed time from capture start
            adjusted_times = np.array(times) + window_elapsed_start
            fig = go.Figure(data=go.Heatmap(x=adjusted_times, y=freqs, z=z_display, colorscale='Viridis', colorbar=dict(title=colorbar_title)))
            
            x_label = f'Elapsed time (s) - Current: {elapsed_seconds:.1f}s'
            title_suffix = f'({scale_label})<br><span style="font-size:14px; font-weight:normal;">Showing {window_elapsed_start:.1f}s to {window_elapsed_end:.1f}s (total elapsed: {elapsed_seconds:.1f}s)</span>'
        else:
            x_label = f'Elapsed time (s) - Current: {elapsed_seconds:.1f}s'
            title_suffix = f'({scale_label})<br><span style="font-size:14px; font-weight:normal;">Total elapsed: {elapsed_seconds:.1f}s</span>'
        
        fig.update_layout(title={'text': f'{label} STFT spectrogram {title_suffix}'})
        fig.update_xaxes(title_text=x_label)
    else:
        x_label = 'Time s'
        title_suffix = f'({scale_label})<br><span style="font-size:14px; font-weight:normal;">Horizontal bands suggest periodic behavior; vertical streaks indicate short bursts or user actions.</span>'
        
        fig.update_layout(title={'text': f'{label} STFT spectrogram {title_suffix}'})
        fig.update_xaxes(title_text=x_label)
    
    fig.update_yaxes(title_text='Freq Hz')
    
    _write(fig, out, f'{label} spectrogram', 'Interactive STFT spectrogram showing energy over time and frequency.', width=600, height=800)


def plot_similarity_heatmap(df: pd.DataFrame, out: Path):
    """Plot spectrum similarity matrix heatmap.

    Args:
        df: Similarity matrix DataFrame.
        out: Output file path.
    """
    fig = go.Figure(data=go.Heatmap(z=df.values, x=df.columns, y=df.index, colorscale='Blues'))
    fig.update_layout(title={'text': 'Spectrum similarity matrix<br><span style="font-size:14px; font-weight:normal;">Cosine similarity close to 1 means two captures have very similar average spectra.</span>'})
    fig.update_xaxes(title_text='Capture')
    fig.update_yaxes(title_text='Capture')
    _write(fig, out, 'Spectrum similarity matrix', 'Heatmap comparing average FFT spectra between capture classes.', width=600, height=600)


def plot_feature_importance(df: pd.DataFrame, out: Path):
    """Plot Random Forest feature importance bar chart.

    Args:
        df: DataFrame with feature, importance columns.
        out: Output file path.
    """
    fig = px.bar(df, x='feature', y='importance', title='Random forest feature importance')
    fig.update_layout(title={'text': 'Random forest feature importance<br><span style="font-size:14px; font-weight:normal;">Early low-frequency LaFFT bins often dominate when traffic classes differ by coarse burst structure.</span>'})
    fig.update_xaxes(title_text='Feature')
    fig.update_yaxes(title_text='Importance')
    _write(fig, out, 'Random forest feature importance', 'Bar chart of the most important LaFFT features from the classifier.', width=800, height=500)


def plot_tsne(df: pd.DataFrame, out: Path):
    """Plot t-SNE projection of LaFFT features.

    Args:
        df: DataFrame with x, y, label columns.
        out: Output file path.
    """
    fig = px.scatter(df, x='x', y='y', color='label', hover_data=['pcap'], title='LaFFT t-SNE view')
    fig.update_layout(title={'text': 'LaFFT t-SNE projection<br><span style="font-size:14px; font-weight:normal;">Separated clusters indicate that flow-level frequency fingerprints differ across traffic modes.</span>'})
    fig.update_xaxes(title_text='t-SNE x')
    fig.update_yaxes(title_text='t-SNE y')
    _write(fig, out, 'LaFFT t-SNE projection', 'Scatter plot of flow-level LaFFT fingerprints projected to two dimensions.', width=800, height=600)