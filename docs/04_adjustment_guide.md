# Adjustment Guide

This document describes what to tune after the first run and what each parameter changes.

## bin_ms

This sets the time resolution of the aggregate signal.

- Smaller values such as 10 ms reveal finer media timing and short bursts.
- Larger values such as 50 ms or 100 ms smooth the signal and emphasize slower activity changes.

For short Teams captures, 10 to 20 ms is a good starting range when the goal is to inspect media packetization.

## flow_pkt_limit

This sets how many packets from each flow feed into the LaFFT fingerprint.

- Smaller values focus on the early part of the flow.
- Larger values include more structure but also increase zero-padding for short flows.

Note that larger dimensions are not automatically better. Overly long vectors can reduce quality because zero-padding starts to dominate.

## stft_window and stft_overlap_ratio

These control the time-frequency tradeoff.

- Larger windows improve frequency resolution but blur timing.
- Smaller windows improve event localization but reduce frequency precision.
- High overlap gives smoother spectrogram evolution at higher computational cost.

A practical default is window 256 with overlap 0.75, following the reference example.

## wavelet and wavelet_level

These affect the DWT branch.

- `db1` at level 2 is a strong simple baseline for transient structure.
- `sym5` at level 4 is another candidate worth testing when traffic appears more heterogeneous.

## spec_norm_mode

This controls spectrogram normalization across captures.

- `per-pcap`: Normalize each capture independently (default). Best for comparing relative structure within each capture.
- `global`: Use the same min/max bounds across all captures. Best for comparing absolute energy levels between captures.

Use `global` when you want the similarity heatmap to reflect true energy differences.

## spec_scale_mode

This controls the spectrogram color scale.

- `linear`: Linear scaling (default). Best for showing relative intensity.
- `log`: Logarithmic scaling (dB). Best for revealing weak signals alongside strong ones.

Use `log` when you have both very strong bursts and weak background activity in the same capture.

## Frequency Filtering

Frequency-domain filters can be applied to the time series before STFT to remove unwanted frequency components. This is useful when you want to focus on specific frequency ranges or remove noise at certain frequencies.

### filter_enable

Set to `true` to enable filtering. When disabled (default), no filtering is applied and the original signal is unchanged.

### filter_type

- `butterworth`: Smooth frequency response with no ripple in the passband. Good general-purpose choice.
- `chebyshev1`: Allows ripple in the passband. Steeper roll-off than Butterworth.
- `chebyshev2`: Allows ripple in the stopband. Steep roll-off with better stopband attenuation.
- `bessel`: Best phase response, preserves wave shape. Generally gentler roll-off.
- `elliptic`: Allows ripple in both passband and stopband. Steepest roll-off for a given order.

### filter_mode

- `lowpass`: Pass frequencies below `cutoff_high`, attenuate higher frequencies.
- `highpass`: Pass frequencies above `cutoff_low`, attenuate lower frequencies.
- `bandpass`: Pass frequencies between `cutoff_low` and `cutoff_high`.
- `bandstop`: Attenuate frequencies between `cutoff_low` and `cutoff_high`.

### filter_order

Higher order means steeper roll-off (faster transition from passband to stopband) but more computational cost and potential ringing artifacts. Default is 4. Start with 4-6 for most applications.

### filter_cutoff_low / filter_cutoff_high

Frequency boundaries in Hz. The Nyquist frequency is `fs/2` where `fs = 1000/bin_ms` Hz.

For example, with `bin-ms 20`, fs = 50 Hz, so Nyquist = 25 Hz. Cutoff frequencies must be between 0 and Nyquist.

### filter_passband_ripple_db

Passband ripple for Chebyshev I and Elliptic filters. This controls the maximum variation allowed in the passband. Lower values (e.g., 0.5 dB) produce a flatter passband; higher values (e.g., 3 dB) allow more ripple but achieve steeper roll-off.

### filter_stopband_atten_db

Stopband attenuation for Chebyshev II and Elliptic filters. This controls how much the stopband is attenuated. Higher values (e.g., 40-60 dB) mean stronger attenuation; lower values (e.g., 20 dB) are less aggressive.

### Example

```bash
# Lowpass filter to remove high-frequency noise (e.g., >10 Hz)
teams-freq analyze --input-dir ./pcaps --output-dir ./results \
  --filter-enable --filter-type butterworth --filter-mode lowpass \
  --filter-order 4 --filter-cutoff-low 10.0

# Bandpass to focus on specific frequency range (5-20 Hz)
teams-freq analyze --input-dir ./pcaps --output-dir ./results \
  --filter-enable --filter-type chebyshev1 --filter-mode bandpass \
  --filter-order 4 --filter-cutoff-low 5.0 --filter-cutoff-high 20.0 \
  --filter-passband-ripple-db 1.0

# Highpass to remove low-frequency drift
teams-freq analyze --input-dir ./pcaps --output-dir ./results \
  --filter-enable --filter-type bessel --filter-mode highpass \
  --filter-order 4 --filter-cutoff-low 2.0
```

### Filtering in Live Mode

All filter parameters are also available in live mode:

```bash
teams-freq live --interface eth0 \
  --filter-enable --filter-type butterworth --filter-mode lowpass \
  --filter-cutoff-low 15.0
```

**Note:** Filtering is applied to both packet_count and byte_count time series before STFT in both batch and live modes. The filter uses zero-phase filtering (filtfilt) to avoid phase distortion.

### When to use filtering

| Goal | Recommended Filter |
|------|-------------------|
| Remove high-frequency noise | Lowpass with cutoff at desired max frequency |
| Remove low-frequency drift | Highpass with cutoff above unwanted low frequencies |
| Isolate specific frequency band | Bandpass with appropriate low/high cutoffs |
| Remove specific interference (e.g., 60Hz hum) | Bandstop centered on interference frequency |

## When to adjust what

| Symptom | Likely adjustment |
|---|---|
| Spectrogram looks too smooth | Reduce `bin_ms` or reduce `stft_window` |
| Spectrogram is too noisy | Increase `bin_ms` or increase `stft_window` |
| LaFFT classes overlap heavily | Try a different `flow_pkt_limit`, inspect mean/median class spectra, or filter to specific protocols |
| Aggregate spectra look nearly identical | Split traffic by protocol or port before analysis, as protocol-specific STFT can expose hidden periodic structure. |
| Wavelet features seem unhelpful | Compare `db1`/2 with `sym5`/4 or drop DWT from the classifier experiment. |
| Want to compare energy across captures | Use `--spec-norm-mode global` |
| Weak signals hard to see | Use `--spec-scale-mode log` |
| Spectrogram shows unwanted low-frequency drift | Add highpass filter or increase filter_cutoff_low |
| Spectrogram shows unwanted high-frequency noise | Add lowpass filter or decrease filter_cutoff_low |
| Want to isolate specific frequency band | Use bandpass mode with appropriate cutoff_low/high |
| Specific interference visible in spectrum | Use bandstop mode centered on interference frequency |

## Recommended review cycle

1. Run once with defaults.
2. Inspect the spectrograms and similarity heatmap.
3. Adjust `bin_ms` and `stft_window` if the visual separation is weak.
4. Inspect LaFFT t-SNE and classification report.
5. Adjust `flow_pkt_limit` only after looking at the flow outputs.

This keeps parameter tuning tied to visible evidence rather than guesswork.
