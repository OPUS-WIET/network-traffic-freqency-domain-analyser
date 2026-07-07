"""Configuration for Teams Frequency Analysis."""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

DEFAULT_LABELS = ["idle", "idle_clicking", "video", "audio", "audio_video"]
DEFAULT_EXTENSIONS = {".pcap", ".pcapng", ".cap"}


@dataclass
class AnalysisConfig:
    """Configuration parameters for pcap analysis.

    Attributes:
        input_dir: Directory containing pcap files to analyze.
        output_dir: Directory for output tables and figures.
        bin_ms: Time-bin width in milliseconds for aggregate time series.
        flow_pkt_limit: Number of packets per flow for LaFFT feature vectors.
        stft_window: STFT window length in samples.
        stft_overlap_ratio: STFT window overlap ratio (0.0 to 1.0).
        wavelet: Wavelet family name for DWT features.
        wavelet_level: Wavelet decomposition level.
        random_state: Random seed for reproducibility.
        top_n_freq: Number of FFT magnitude bins to keep as features.
        start_sec: Start processing at N seconds into capture (0=start).
        end_sec: Stop processing at N seconds (0=end of capture).
        spec_norm_mode: Spectrogram normalization mode ("per-pcap" or "global").
        spec_scale_mode: Spectrogram scale mode ("linear" or "log").
        interface: Network interface for live capture.
        update_interval: Update interval in seconds for live visualization.
        capture_rotation_sec: Rotation interval in seconds for live pcap files.
        live_label: Label prefix for live capture output.
        spectrogram_duration_sec: Duration of spectrogram X-axis in seconds (sliding window).
        enable_flow_analysis: Enable per-flow analysis in live mode.
        max_flows_tracked: Maximum number of flows to track in live mode.
        filter_enable: Enable frequency-domain filtering before STFT.
        filter_type: Filter family (butterworth, chebyshev1, chebyshev2, bessel, elliptic).
        filter_mode: Filter mode (lowpass, highpass, bandpass, bandstop).
        filter_order: Filter order.
        filter_cutoff_low: Low cutoff frequency in Hz (required for highpass, bandpass, bandstop).
        filter_cutoff_high: High cutoff frequency in Hz (required for lowpass, bandpass, bandstop).
        filter_passband_ripple_db: Passband ripple in dB (for Chebyshev I, Elliptic).
        filter_stopband_atten_db: Stopband attenuation in dB (for Chebyshev II, Elliptic).
    """

    input_dir: Path
    output_dir: Path
    bin_ms: int = 20
    flow_pkt_limit: int = 64
    stft_window: int = 256
    stft_overlap_ratio: float = 0.75
    wavelet: str = "db1"
    wavelet_level: int = 2
    random_state: int = 42
    top_n_freq: int = 32
    start_sec: float = 0
    end_sec: float = 0
    spec_norm_mode: str = "per-pcap"
    spec_scale_mode: str = "linear"
    interface: str = ""
    update_interval: int = 5
    capture_rotation_sec: int = 60
    live_label: str = "live"
    spectrogram_duration_sec: int = 300
    enable_flow_analysis: bool = True
    max_flows_tracked: int = 32
    filter_enable: bool = False
    filter_type: str = "butterworth"
    filter_mode: str = "lowpass"
    filter_order: int = 4
    filter_cutoff_low: float = 0.0
    filter_cutoff_high: float = 0.0
    filter_passband_ripple_db: float = 1.0
    filter_stopband_atten_db: float = 40.0


@dataclass
class AggConfig:
    """Configuration for aggregate plot generation.

    Attributes:
        input_dir: Directory containing per-pcap figure subdirectories.
        output_dir: Directory for aggregated HTML figures.
        pcap_names: List of pcap stem names to aggregate.
        plot_type: Plot type to aggregate ("spectrogram", "fft", "time_series", "all").
        spec_scale_mode: Spectrogram scale mode ("linear" or "log").
    """

    input_dir: Path
    output_dir: Path
    pcap_names: list[str]
    plot_type: str = "all"
    spec_scale_mode: str = "linear"