"""Feature extraction functions for frequency-domain analysis."""

from __future__ import annotations
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from scipy import signal, stats
import pywt
from .pcap_reader import group_flows, direction_sign
from . import filters


def apply_frequency_filter(
    series: np.ndarray,
    sample_period_s: float,
    filter_enable: bool,
    filter_type: str,
    filter_mode: str,
    filter_order: int,
    filter_cutoff_low: float,
    filter_cutoff_high: float,
    filter_passband_ripple_db: float,
    filter_stopband_atten_db: float,
) -> np.ndarray:
    """Apply frequency-domain filter to time series before STFT.

    Args:
        series: Input time series array.
        sample_period_s: Sampling period in seconds.
        filter_enable: Whether filtering is enabled.
        filter_type: Filter family (butterworth, chebyshev1, chebyshev2, bessel, elliptic).
        filter_mode: Filter mode (lowpass, highpass, bandpass, bandstop).
        filter_order: Filter order.
        filter_cutoff_low: Low cutoff frequency in Hz.
        filter_cutoff_high: High cutoff frequency in Hz.
        filter_passband_ripple_db: Passband ripple in dB (for Chebyshev I, Elliptic).
        filter_stopband_atten_db: Stopband attenuation in dB (for Chebyshev II, Elliptic).

    Returns:
        Filtered time series array (or original if filtering disabled).
    """
    if not filter_enable:
        return series

    if len(series) < 4:
        return series

    fs = 1.0 / sample_period_s

    valid, error_msg = filters.validate_filter_params(
        filter_type=filter_type,
        filter_mode=filter_mode,
        order=filter_order,
        cutoff_low=filter_cutoff_low if filter_cutoff_low > 0 else None,
        cutoff_high=filter_cutoff_high if filter_cutoff_high > 0 else None,
        fs=fs,
        passband_ripple_db=filter_passband_ripple_db,
        stopband_atten_db=filter_stopband_atten_db,
    )

    if not valid:
        raise ValueError(f"Invalid filter parameters: {error_msg}")

    sos, _ = filters.design_filter(
        filter_type=filter_type,
        filter_mode=filter_mode,
        order=filter_order,
        cutoff_low=filter_cutoff_low,
        cutoff_high=filter_cutoff_high,
        fs=fs,
        passband_ripple_db=filter_passband_ripple_db,
        stopband_atten_db=filter_stopband_atten_db,
    )

    return filters.apply_filter(series, sos)


def build_time_series(packet_rows: List[Tuple], bin_ms: int) -> pd.DataFrame:
    """Build binned time series from packet list.

    Aggregates packets into fixed-width time bins, producing
    packet count and byte count per bin.

    Args:
        packet_rows: List of PacketTuple (timestamp, length, ...).
        bin_ms: Bin width in milliseconds.

    Returns:
        DataFrame with columns: bin_idx, time_s, packet_count, byte_count.
    """
    if not packet_rows:
        return pd.DataFrame(columns=['bin_idx', 'time_s', 'packet_count', 'byte_count'])
    t0 = min(r[0] for r in packet_rows)
    bins = {}
    for ts, length, *_ in packet_rows:
        idx = int((ts - t0) * 1000 // bin_ms)
        rec = bins.setdefault(idx, {'packet_count': 0, 'byte_count': 0})
        rec['packet_count'] += 1
        rec['byte_count'] += length
    max_idx = max(bins) if bins else -1
    rows = []
    for idx in range(max_idx + 1):
        rec = bins.get(idx, {'packet_count': 0, 'byte_count': 0})
        rows.append({'bin_idx': idx, 'time_s': idx * bin_ms / 1000.0, **rec})
    return pd.DataFrame(rows)


def aggregate_fft_features(series: np.ndarray, sample_period_s: float, top_n_freq: int = 32) -> Dict[str, float]:
    """Extract FFT features from aggregate time series.

    Computes spectral descriptors including total power, low-frequency
    ratio, centroid, and flatness.

    Args:
        series: Time series array (packet counts or byte counts).
        sample_period_s: Sampling period in seconds.
        top_n_freq: Number of magnitude bins to return.

    Returns:
        Dictionary with FFT features: fft_total_power, fft_low_power_ratio,
        fft_centroid_hz, fft_flatness, and fft_mag_XX for top N bins.
    """
    if len(series) == 0:
        return {}
    x = series.astype(float)
    x = x - x.mean()
    fft = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), d=sample_period_s)
    mag = np.abs(fft)
    power = mag ** 2
    total_power = float(power.sum()) + 1e-12
    low_cut = min(1.0, freqs.max() if len(freqs) else 0.0)
    low_mask = freqs <= low_cut
    centroid = float((freqs * power).sum() / total_power) if len(freqs) else 0.0
    flatness = float(np.exp(np.mean(np.log(mag[1:] + 1e-12))) / (np.mean(mag[1:] + 1e-12))) if len(mag) > 2 else 0.0
    feats = {
        'fft_total_power': total_power,
        'fft_low_power_ratio': float(power[low_mask].sum() / total_power),
        'fft_centroid_hz': centroid,
        'fft_flatness': flatness,
    }
    for i in range(min(top_n_freq, len(mag))):
        feats[f'fft_mag_{i:02d}'] = float(mag[i])
    return feats


def stft_spectrogram(series: np.ndarray, sample_period_s: float, window: int, overlap_ratio: float, as_db: bool = False):
    """Compute STFT spectrogram for time-frequency analysis.

    Args:
        series: Time series array.
        sample_period_s: Sampling period in seconds.
        window: Window length in samples.
        overlap_ratio: Overlap ratio (0.0 to 1.0).
        as_db: If True, return magnitude in decibels.

    Returns:
        Tuple of (frequencies, time_bins, spectrogram_array).
    """
    if len(series) < 4:
        return np.array([]), np.array([]), np.array([[]])
    noverlap = int(window * overlap_ratio)
    nperseg = min(window, len(series))
    noverlap = min(noverlap, max(0, nperseg - 1))
    f, t, z = signal.stft(series.astype(float) - np.mean(series), fs=1.0 / sample_period_s, window='hamming', nperseg=nperseg, noverlap=noverlap, boundary=None)
    z = np.abs(z)
    if as_db:
        z = 20 * np.log10(z + 1e-12)
    return f, t, z


def wavelet_features(series: np.ndarray, wavelet: str, level: int) -> Dict[str, float]:
    """Extract DWT wavelet features.

    Computes mean, std, energy, and entropy for each decomposition level.

    Args:
        series: Time series array.
        wavelet: PyWavelets wavelet family name.
        level: Number of decomposition levels.

    Returns:
        Dictionary with DWT features: dwt_X_mean, dwt_X_std,
        dwt_X_energy, dwt_X_entropy for each level X.
    """
    x = series.astype(float)
    if len(x) < 4:
        return {}
    coeffs = pywt.wavedec(x, wavelet=wavelet, level=min(level, pywt.dwt_max_level(len(x), pywt.Wavelet(wavelet).dec_len)))
    feats = {}
    for i, c in enumerate(coeffs):
        arr = np.asarray(c)
        energy = float(np.sum(arr ** 2))
        probs = np.abs(arr) / (np.abs(arr).sum() + 1e-12)
        entropy = float(-(probs * np.log2(probs + 1e-12)).sum())
        feats[f'dwt_{i}_mean'] = float(np.mean(arr))
        feats[f'dwt_{i}_std'] = float(np.std(arr))
        feats[f'dwt_{i}_energy'] = energy
        feats[f'dwt_{i}_entropy'] = entropy
    return feats


def flow_lafft_features(packet_rows: List[Tuple], pkt_limit: int) -> pd.DataFrame:
    """Extract LaFFT features from bidirectional flows.

    Builds fixed-length packet-length sequences per flow and applies FFT
    to produce magnitude and phase features.

    Args:
        packet_rows: List of PacketTuple objects.
        pkt_limit: Maximum packets per flow to include.

    Returns:
        DataFrame with flow metadata and FFT magnitude/phase features.
    """
    flows = group_flows(packet_rows)
    rows = []
    for flow_key, packets in flows.items():
        packets = sorted(packets, key=lambda x: x[0])
        seq = []
        for ts, length, src, sport, dst, dport, proto in packets[:pkt_limit]:
            sign = direction_sign(src, sport, flow_key)
            seq.append(sign * length)
        if len(seq) < pkt_limit:
            seq.extend([0] * (pkt_limit - len(seq)))
        arr = np.asarray(seq, dtype=float)
        fft = np.fft.fft(arr)
        half = pkt_limit // 2
        mag = np.abs(fft[:half])
        phase = np.angle(fft[:half])
        row = {
            'flow_id': str(flow_key),
            'flow_packets': len(packets),
            'flow_bytes': int(sum(p[1] for p in packets)),
        }
        for i, v in enumerate(mag):
            row[f'mag_{i:02d}'] = float(v)
        for i, v in enumerate(phase):
            row[f'phase_{i:02d}'] = float(v)
        rows.append(row)
    return pd.DataFrame(rows)


def summarize_series(series: np.ndarray) -> Dict[str, float]:
    """Compute basic statistics for a time series.

    Args:
        series: Time series array.

    Returns:
        Dictionary with: mean, std, min, max, skew, kurtosis, nonzero_ratio.
    """
    x = np.asarray(series, dtype=float)
    if len(x) == 0:
        return {}
    return {
        'mean': float(np.mean(x)),
        'std': float(np.std(x)),
        'min': float(np.min(x)),
        'max': float(np.max(x)),
        'skew': float(stats.skew(x)) if len(x) > 2 else 0.0,
        'kurtosis': float(stats.kurtosis(x)) if len(x) > 3 else 0.0,
        'nonzero_ratio': float(np.count_nonzero(x) / len(x)),
    }