# Frequency Analysis Concepts

Brief introduction to FFT/STFT for network traffic analysis.

## What is FFT?

**Fast Fourier Transform** converts a signal from time domain to frequency domain.

Instead of "how many packets per second" → "how fast does the packet count change."

## Frequency Axis Meaning

| Frequency | What it means in traffic analysis |
|-----------|-----------------------------------|
| Low (near 0) | Slow changes over time |
| High | Rapid changes, bursts |

Example: A steady audio stream might show low frequencies. User clicking generates higher frequencies.

## What STFT Adds

**Short-Time Fourier Transform** applies FFT to overlapping windows.

Trade-off:
- Large window = better frequency resolution, blurry time
- Small window = better time resolution, blurry frequency

## Common Patterns in Network Traffic

### Periodic Behavior
Spectrogram shows horizontal bands at specific frequencies. Media streams often show this.

### Bursts
Short vertical streaks in spectrogram. User interactions like clicks.

### Steady State
Broad low-frequency block. Continuous streaming.

## Filtering

Apply a filter to remove unwanted frequencies before STFT:

- **Lowpass**: Remove high-frequency noise
- **Highpass**: Remove low-frequency drift
- **Bandpass**: Isolate specific range
- **Bandstop**: Remove specific interference

## Wavelets (DWT)

An alternative to STFT that decomposes into scales rather than fixed windows.

Better for:
- Non-stationary signals
- Capturing transients
- Multi-scale analysis

## Key Metrics

### FFT Features
- Total power - overall signal strength
- Low-frequency ratio - how much slow activity
- Centroid - weighted average frequency
- Flatness - how "noise-like" vs "tonal"

### Wavelet Features
- Energy per level
- Entropy per level
- Mean, std per level

## For This Project

The toolkit provides these views:
1. **FFT spectrum** - Overall frequency content
2. **Spectrogram** - When frequencies occur
3. **LaFFT** - Flow-level fingerprints (same idea, per-flow)
4. **DWT** - Multi-scale wavelet features

---

**Related**: [Methodology](01-methodology.md) - How it's applied in this project