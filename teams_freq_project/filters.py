"""Frequency domain filters for time-series preprocessing before STFT."""

from __future__ import annotations
from typing import Optional, Tuple
import numpy as np
from scipy import signal


FilterType = str
FilterMode = str


VALID_FILTER_TYPES = {"butterworth", "chebyshev1", "chebyshev2", "bessel", "elliptic"}
VALID_FILTER_MODES = {"lowpass", "highpass", "bandpass", "bandstop"}


def validate_filter_params(
    filter_type: FilterType,
    filter_mode: FilterMode,
    order: int,
    cutoff_low: Optional[float],
    cutoff_high: Optional[float],
    fs: float,
    passband_ripple_db: Optional[float] = None,
    stopband_atten_db: Optional[float] = None,
) -> Tuple[bool, str]:
    """Validate filter parameters.

    Args:
        filter_type: Filter family (butterworth, chebyshev1, chebyshev2, bessel, elliptic).
        filter_mode: Filter mode (lowpass, highpass, bandpass, bandstop).
        order: Filter order.
        cutoff_low: Low cutoff frequency in Hz.
        cutoff_high: High cutoff frequency in Hz.
        fs: Sampling frequency in Hz.
        passband_ripple_db: Passband ripple in dB (for Chebyshev I, Elliptic).
        stopband_atten_db: Stopband attenuation in dB (for Chebyshev II, Elliptic).

    Returns:
        Tuple of (is_valid, error_message).
    """
    nyquist = fs / 2.0

    if filter_type not in VALID_FILTER_TYPES:
        return False, f"filter_type must be one of {VALID_FILTER_TYPES}"

    if filter_mode not in VALID_FILTER_MODES:
        return False, f"filter_mode must be one of {VALID_FILTER_MODES}"

    if order < 1:
        return False, "filter_order must be >= 1"

    if filter_mode in ("lowpass", "highpass"):
        if cutoff_low is None or cutoff_low <= 0:
            return False, f"{filter_mode} requires filter_cutoff_low > 0"
        if cutoff_low > nyquist:
            return False, f"filter_cutoff_low ({cutoff_low}) exceeds Nyquist frequency ({nyquist})"
    elif filter_mode in ("bandpass", "bandstop"):
        if cutoff_low is None or cutoff_high is None:
            return False, f"{filter_mode} requires both filter_cutoff_low and filter_cutoff_high"
        if cutoff_low <= 0 or cutoff_high <= 0:
            return False, f"{filter_mode} requires cutoff_low and cutoff_high > 0"
        if cutoff_low > nyquist or cutoff_high > nyquist:
            return False, f"cutoff frequencies exceed Nyquist frequency ({nyquist})"
        if cutoff_low >= cutoff_high:
            return False, "filter_cutoff_low must be less than filter_cutoff_high"

    if filter_type in ("chebyshev1", "elliptic"):
        if passband_ripple_db is None or passband_ripple_db <= 0:
            return False, f"{filter_type} requires filter_passband_ripple_db > 0"

    if filter_type in ("chebyshev2", "elliptic"):
        if stopband_atten_db is None or stopband_atten_db <= 0:
            return False, f"{filter_type} requires filter_stopband_atten_db > 0"

    return True, ""


def design_filter(
    filter_type: FilterType,
    filter_mode: FilterMode,
    order: int,
    cutoff_low: Optional[float],
    cutoff_high: Optional[float],
    fs: float,
    passband_ripple_db: Optional[float] = None,
    stopband_atten_db: Optional[float] = None,
):
    """Design a digital filter using scipy.signal.

    Args:
        filter_type: Filter family (butterworth, chebyshev1, chebyshev2, bessel, elliptic).
        filter_mode: Filter mode (lowpass, highpass, bandpass, bandstop).
        order: Filter order.
        cutoff_low: Low cutoff frequency in Hz.
        cutoff_high: High cutoff frequency in Hz.
        fs: Sampling frequency in Hz.
        passband_ripple_db: Passband ripple in dB (for Chebyshev I, Elliptic).
        stopband_atten_db: Stopband attenuation in dB (for Chebyshev II, Elliptic).

    Returns:
        Tuple of (sos, zi) where sos is second-order sections and zi is initial state.
    """
    btype_map = {
        "lowpass": "lowpass",
        "highpass": "highpass",
        "bandpass": "bandpass",
        "bandstop": "bandstop",
    }
    btype = btype_map[filter_mode]

    # For bandpass/bandstop, need to pass [low, high] as cutoff
    if filter_mode in ("bandpass", "bandstop"):
        critical_freqs = [cutoff_low, cutoff_high]
    else:
        critical_freqs = cutoff_low

    if filter_type == "butterworth":
        sos = signal.butter(order, critical_freqs, btype=btype, output='sos', fs=fs)
    elif filter_type == "chebyshev1":
        sos = signal.cheby1(order, passband_ripple_db, critical_freqs, btype=btype, output='sos', fs=fs)
    elif filter_type == "chebyshev2":
        sos = signal.cheby2(order, stopband_atten_db, critical_freqs, btype=btype, output='sos', fs=fs)
    elif filter_type == "bessel":
        sos = signal.bessel(order, critical_freqs, btype=btype, output='sos', fs=fs)
    elif filter_type == "elliptic":
        if filter_mode in ("bandpass", "bandstop"):
            sos = signal.ellip(order, passband_ripple_db, stopband_atten_db, critical_freqs, btype=btype, output='sos', fs=fs)
        else:
            sos = signal.ellip(order, passband_ripple_db, stopband_atten_db, critical_freqs, btype=btype, output='sos', fs=fs)
    else:
        raise ValueError(f"Unknown filter type: {filter_type}")

    num_sections = int(np.asarray(sos).shape[0])
    zi = np.zeros((num_sections, 2))
    return sos, zi


def apply_filter(
    data: np.ndarray,
    sos: np.ndarray,
) -> np.ndarray:
    """Apply designed filter to data using zero-phase filtering (filtfilt).

    Args:
        data: Input time series array.
        sos: Second-order sections from design_filter.

    Returns:
        Filtered data array.
    """
    if len(data) < 3:
        return data.copy()

    filtered = signal.sosfiltfilt(sos, data)
    return filtered


def get_filter_response(
    sos: np.ndarray,
    fs: float,
    n_freqs: int = 512,
):
    """Compute frequency response of a designed filter.

    Args:
        sos: Second-order sections from design_filter.
        fs: Sampling frequency in Hz.
        n_freqs: Number of frequency points.

    Returns:
        Tuple of (freqs, mag, phase) where freqs is in Hz.
    """
    w, h = signal.sosfreqz(sos, worN=n_freqs, fs=fs)
    mag = np.abs(h)
    phase = np.angle(h)
    return w, mag, phase