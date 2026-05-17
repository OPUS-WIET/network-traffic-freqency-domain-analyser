# Filter Design Reference

Frequency-domain filtering parameters.

## Quick Reference

| Filter Type | Use Case | Ripple |
|-------------|----------|--------|
| Butterworth | General purpose | None in passband |
| Chebyshev I | Steep roll-off | Passband |
| Chebyshev II | Steep roll-off | Stopband |
| Bessel | Preserve wave shape | None |
| Elliptic | Steepest roll-off | Both bands |

## Filter Modes

| Mode | Description | Required Parameters |
|------|-------------|---------------------|
| Lowpass | Pass low frequencies | `filter_cutoff_high` |
| Highpass | Pass high frequencies | `filter_cutoff_low` |
| Bandpass | Pass frequency range | `filter_cutoff_low`, `filter_cutoff_high` |
| Bandstop | Block frequency range | `filter_cutoff_low`, `filter_cutoff_high` |

## Key Parameters

### filter_order

- Default: 4
- Higher = steeper roll-off, more computation
- Lower = gentler, less artifacts

### cutoff frequencies

**Important**: Cutoffs must be below Nyquist frequency.

Nyquist = `fs / 2` where `fs = 1000 / bin_ms` Hz

Examples:
- `bin_ms=20` → fs=50Hz → Nyquist=25Hz → cutoff ≤ 25Hz
- `bin_ms=10` → fs=100Hz → Nyquist=50Hz → cutoff ≤ 50Hz

### filter_passband_ripple_db

- Chebyshev I and Elliptic only
- Lower = flatter passband (0.5 dB)
- Higher = steeper roll-off (3 dB)

### filter_stopband_atten_db

- Chebyshev II and Elliptic only
- Higher = more attenuation (40-60 dB)
- Lower = less aggressive (20 dB)

## Common Examples

### Lowpass - Remove High-Frequency Noise

```bash
--filter-enable \
--filter-type butterworth \
--filter-mode lowpass \
--filter-order 4 \
--filter-cutoff-high 10.0
```

### Highpass - Remove Low-Frequency Drift

```bash
--filter-enable \
--filter-type bessel \
--filter-mode highpass \
--filter-order 4 \
--filter-cutoff-low 2.0
```

### Bandpass - Isolate Specific Range

```bash
--filter-enable \
--filter-type chebyshev1 \
--filter-mode bandpass \
--filter-order 4 \
--filter-cutoff-low 5.0 \
--filter-cutoff-high 20.0 \
--filter-passband-ripple-db 1.0
```

### Bandstop - Remove Interference

```bash
--filter-enable \
--filter-type butterworth \
--filter-mode bandstop \
--filter-order 4 \
--filter-cutoff-low 58.0 \
--filter-cutoff-high 62.0
```

## When to Use Filters

| Symptom | Solution |
|---------|-----------|
| Unwanted high-freq noise | Lowpass with low cutoff |
| Slow drift in spectrogram | Highpass with cutoff above drift |
| Want specific frequency band | Bandpass |
| Specific interference (e.g., 60Hz) | Bandstop centered on interference |

## Filter Pipeline

Filters are applied to the time series **before STFT**:

1. Read packets → build time series
2. Apply filter → filtered time series
3. Compute FFT/STFT → spectrogram
4. Generate visualizations

Both packet_count and byte_count are filtered independently.

---

**Related**: [Tuning Parameters](../guides/04-tune-parameters.md) - Using filters in analysis