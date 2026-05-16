"""CLI for Teams Frequency Analysis."""

from __future__ import annotations
from pathlib import Path
import json
import signal
import sys
import typer
from rich import print
from .config import AnalysisConfig
from .pipeline import run_analysis, run_live_analysis

app = typer.Typer(add_completion=False, help='Frequency-domain analysis for Teams pcaps')


@app.command()
def analyze(
    input_dir: Path = typer.Option(..., exists=True, file_okay=False, dir_okay=True, help='Directory containing pcap files'),
    output_dir: Path = typer.Option(Path('./results'), help='Directory for reports, tables, and interactive plotly figures'),
    bin_ms: int = typer.Option(20, help='Time-bin width in milliseconds for aggregate series'),
    flow_pkt_limit: int = typer.Option(64, help='Packets per flow for LaFFT vectors'),
    stft_window: int = typer.Option(256, help='STFT window length in samples'),
    stft_overlap_ratio: float = typer.Option(0.75, help='STFT overlap ratio'),
    wavelet: str = typer.Option('db1', help='Wavelet family name'),
    wavelet_level: int = typer.Option(2, help='Wavelet decomposition level'),
    top_n_freq: int = typer.Option(32, help='How many FFT bins to keep as explicit features'),
    start_sec: float = typer.Option(0.0, help='Start processing at N seconds into capture'),
    end_sec: float = typer.Option(0.0, help='Stop processing at N seconds (0=end of capture)'),
    spec_norm_mode: str = typer.Option("per-pcap", help='Normalization: per-pcap or global', case_sensitive=False),
    spec_scale_mode: str = typer.Option("linear", help='Scale: linear or log', case_sensitive=False),
    filter_enable: bool = typer.Option(False, help='Enable frequency-domain filtering before STFT'),
    filter_type: str = typer.Option("butterworth", help='Filter type: butterworth, chebyshev1, chebyshev2, bessel, elliptic'),
    filter_mode: str = typer.Option("lowpass", help='Filter mode: lowpass, highpass, bandpass, bandstop'),
    filter_order: int = typer.Option(4, help='Filter order'),
    filter_cutoff_low: float = typer.Option(0.0, help='Low cutoff frequency in Hz (for highpass, bandpass, bandstop)'),
    filter_cutoff_high: float = typer.Option(0.0, help='High cutoff frequency in Hz (for lowpass, bandpass, bandstop)'),
    filter_passband_ripple_db: float = typer.Option(1.0, help='Passband ripple in dB (for Chebyshev I, Elliptic)'),
    filter_stopband_atten_db: float = typer.Option(40.0, help='Stopband attenuation in dB (for Chebyshev II, Elliptic)'),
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
    if spec_norm_mode not in ("per-pcap", "global"):
        raise typer.BadParameter("spec_norm_mode must be 'per-pcap' or 'global'")
    if spec_scale_mode not in ("linear", "log"):
        raise typer.BadParameter("spec_scale_mode must be 'linear' or 'log'")
    if filter_type not in ("butterworth", "chebyshev1", "chebyshev2", "bessel", "elliptic"):
        raise typer.BadParameter("filter_type must be butterworth, chebyshev1, chebyshev2, bessel, or elliptic")
    if filter_mode not in ("lowpass", "highpass", "bandpass", "bandstop"):
        raise typer.BadParameter("filter_mode must be lowpass, highpass, bandpass, or bandstop")
    cfg = AnalysisConfig(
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
    )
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
    interface: str = typer.Option(..., help='Network interface to capture from (e.g., eth0, wlan0)'),
    output_dir: Path = typer.Option(Path('./results'), help='Directory for spectrogram dashboard and plots'),
    update_interval: int = typer.Option(5, help='Update interval in seconds for live spectrogram'),
    capture_rotation_sec: int = typer.Option(60, help='Rotation interval in seconds for captured pcap files'),
    bin_ms: int = typer.Option(20, help='Time-bin width in milliseconds for aggregate series'),
    flow_pkt_limit: int = typer.Option(64, help='Packets per flow for LaFFT vectors'),
    stft_window: int = typer.Option(256, help='STFT window length in samples'),
    stft_overlap_ratio: float = typer.Option(0.75, help='STFT overlap ratio'),
    wavelet: str = typer.Option('db1', help='Wavelet family name'),
    wavelet_level: int = typer.Option(2, help='Wavelet decomposition level'),
    top_n_freq: int = typer.Option(32, help='How many FFT bins to keep as explicit features'),
    spec_norm_mode: str = typer.Option("per-pcap", help='Normalization: per-pcap or global', case_sensitive=False),
    spec_scale_mode: str = typer.Option("linear", help='Scale: linear or log', case_sensitive=False),
    spectrogram_duration_sec: int = typer.Option(300, help='Duration of spectrogram X-axis in seconds (rolling window). Use --spectrogram-duration-sec to control the time window shown in plots'),
    live_label: str = typer.Option("live", help='Label prefix for live capture output'),
    enable_flow_analysis: bool = typer.Option(True, help='Enable per-flow analysis in live mode'),
    max_flows_tracked: int = typer.Option(32, help='Maximum number of flows to track in live mode'),
    filter_enable: bool = typer.Option(False, help='Enable frequency-domain filtering before STFT'),
    filter_type: str = typer.Option("butterworth", help='Filter type: butterworth, chebyshev1, chebyshev2, bessel, elliptic'),
    filter_mode: str = typer.Option("lowpass", help='Filter mode: lowpass, highpass, bandpass, bandstop'),
    filter_order: int = typer.Option(4, help='Filter order'),
    filter_cutoff_low: float = typer.Option(0.0, help='Low cutoff frequency in Hz (for highpass, bandpass, bandstop)'),
    filter_cutoff_high: float = typer.Option(0.0, help='High cutoff frequency in Hz (for lowpass, bandpass, bandstop)'),
    filter_passband_ripple_db: float = typer.Option(1.0, help='Passband ripple in dB (for Chebyshev I, Elliptic)'),
    filter_stopband_atten_db: float = typer.Option(40.0, help='Stopband attenuation in dB (for Chebyshev II, Elliptic)'),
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
    if spec_norm_mode not in ("per-pcap", "global"):
        raise typer.BadParameter("spec_norm_mode must be 'per-pcap' or 'global'")
    if spec_scale_mode not in ("linear", "log"):
        raise typer.BadParameter("spec_scale_mode must be 'linear' or 'log'")
    if filter_type not in ("butterworth", "chebyshev1", "chebyshev2", "bessel", "elliptic"):
        raise typer.BadParameter("filter_type must be butterworth, chebyshev1, chebyshev2, bessel, or elliptic")
    if filter_mode not in ("lowpass", "highpass", "bandpass", "bandstop"):
        raise typer.BadParameter("filter_mode must be lowpass, highpass, bandpass, or bandstop")

    available = _list_interfaces()
    if available and interface not in available:
        print(f'[yellow]Warning: interface "{interface}" not found in {available}[/yellow]')
        print(f'[yellow]Available interfaces: {", ".join(available)}[/yellow]')

    print(f'[bold green]Starting live capture on {interface}[/bold green]')
    print(f'Update interval: {update_interval}s, pcap rotation: {capture_rotation_sec}s')
    print('Press Ctrl+C to stop')

    cfg = AnalysisConfig(
        input_dir=Path('/tmp'),
        output_dir=output_dir,
        bin_ms=bin_ms,
        flow_pkt_limit=flow_pkt_limit,
        stft_window=stft_window,
        stft_overlap_ratio=stft_overlap_ratio,
        wavelet=wavelet,
        wavelet_level=wavelet_level,
        top_n_freq=top_n_freq,
        spec_norm_mode=spec_norm_mode,
        spec_scale_mode=spec_scale_mode,
        interface=interface,
        update_interval=update_interval,
        capture_rotation_sec=capture_rotation_sec,
        live_label=live_label,
        spectrogram_duration_sec=spectrogram_duration_sec,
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
    )

    def signal_handler(sig, frame):
        print('\n[yellow]Stopping capture...[/yellow]')
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    summary = run_live_analysis(cfg)
    print('[bold green]Live capture stopped[/bold green]')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    app()