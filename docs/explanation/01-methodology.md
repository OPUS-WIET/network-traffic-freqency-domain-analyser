# Methodology

How the analysis works, step by step.

## Overview

The toolkit combines three complementary analysis approaches:

1. **Aggregate FFT/STFT** - Packet counts as time series
2. **LaFFT Flow Fingerprints** - Flow-level frequency features
3. **Wavelet DWT** - Time-frequency decomposition

## Step 1: Convert Packets to Signals

Raw packets aren't suitable for FFT/STFT. First, convert them to signal-like representations.

### Aggregate Representation

Each pcap becomes a regularly-sampled time series:
- Packet count per time bin
- Byte count per time bin

The bin width (`bin_ms`) determines resolution. Smaller bins = more detail but more data.

### Flow Representation

Packets are grouped into bidirectional flows (5-tuple). Each flow becomes a signed packet-length sequence:
- Positive = forward direction
- Negative = reverse direction

This preserves interaction structure before FFT.

## Step 2: FFT on Aggregate Signals

FFT converts time series to frequency domain.

**Important**: The frequency axis is **rate of change**, not packet rate. Low frequency means the signal changes slowly; high frequency means rapid changes.

What you learn:
- Low-frequency heavy = slow-changing traffic (idle)
- Sharp peaks = periodic patterns (media streams)
- Flat/noise = random/erratic

## Step 3: STFT Spectrograms

STFT applies FFT over sliding windows, preserving time information.

The project uses:
- Hamming window
- Configurable window size (`stft_window`)
- Overlap ratio (`stft_overlap_ratio`)

What you see:
- Horizontal bands → periodic behavior
- Vertical streaks → short bursts
- Low-freq blocks → sustained activity

## Step 4: Optional Frequency Filtering

Before STFT, apply a filter to remove unwanted frequencies.

Filter types:
- Butterworth, Chebyshev I/II, Bessel, Elliptic

Modes:
- Lowpass, highpass, bandpass, bandstop

Uses zero-phase filtering (filtfilt) to avoid phase distortion.

## Step 5: LaFFT Flow Fingerprints

LaFFT creates fixed-size frequency fingerprints for each flow:

1. Take first N packets (`flow_pkt_limit`)
2. Zero-pad if needed
3. Apply FFT
4. Keep magnitude + phase from first half

Result: Same-length feature vectors for all flows, regardless of actual size.

Why this works for encrypted traffic:
- Packet sizes are visible
- Timing patterns are preserved
- Low-frequency bins often carry most info

## Step 6: DWT Wavelet Features

Discrete Wavelet Transform decomposes the signal:

- Coarse approximation (low frequencies)
- Fine detail (high frequencies)

The project extracts mean, std, energy, and entropy per level.

DWT captures transient structure that FFT might miss.

## Step 7: Random Forest Classification

When enough flows exist, train a Random Forest on LaFFT features.

Why Random Forest:
- Non-linear features work well with RF
- Handles mixed magnitude+phase features
- Provides feature importance

The classifier is **exploratory** - not a production detector. Its role is to show whether flow fingerprints carry enough structure to separate classes.

---

**Next**: [Architecture](02-architecture.md) - Project design