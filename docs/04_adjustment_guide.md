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

## Recommended review cycle

1. Run once with defaults.
2. Inspect the spectrograms and similarity heatmap.
3. Adjust `bin_ms` and `stft_window` if the visual separation is weak.
4. Inspect LaFFT t-SNE and classification report.
5. Adjust `flow_pkt_limit` only after looking at the flow outputs.

This keeps parameter tuning tied to visible evidence rather than guesswork.
