# Interpreting Results

This document explains what each output means and how to avoid common interpretation mistakes.

## Time-series charts

Use these first. They show whether one capture is mostly steady, mostly bursty, or has distinct phases over time. A quiet idle capture should often look sparse and stable, while user interaction usually introduces uneven spikes.

## FFT spectra

The FFT spectrum summarizes the whole capture. It is best for asking whether one capture is broadly more periodic or more dominated by slow drift than another capture.

Do not read the frequency axis as “packets per second.” It is the rate of change in the binned signal. The time-frequency paper explicitly warns about this distinction.

## STFT spectrograms

These are the most informative graphs for short captures.

- Horizontal lines: periodic behavior, often recurring packetization or repeated service activity.
- Vertical lines: abrupt bursts or short user-driven events.
- Broad low-frequency blocks: sustained stable regimes, such as a continuous media stream or steady background exchange.

## Similarity heatmap

This is a quick triage view. If `audio` and `audio_video` appear highly similar while `idle` stays far apart, that suggests the aggregate media structure dominates the spectrum. If `video` and `audio` differ strongly, the spectral pattern is capturing mode-specific timing or burst size changes.

## LaFFT t-SNE

This plot does not prove classifier quality on its own. It is a visual sanity check. If flows from two classes overlap heavily, the classifier may still separate them with non-linear boundaries, but the overlap is a warning that the classes are structurally similar.

## Feature importance

If early magnitude bins dominate, that usually means coarse burst structure is doing most of the work. This matches the LaFFT observation that early low-frequency components often carry the strongest discriminative information.

## Classification report

Use macro F1 when class balance is uneven. Accuracy alone can look good even when one class is poorly recognized.

## What to compare first for Teams captures

A sensible order is:

1. Compare `idle` vs `idle_clicking` spectrograms.
2. Compare `audio` vs `video` FFT and STFT views.
3. Compare `audio_video` against both `audio` and `video` in the similarity heatmap.
4. Only then inspect flow-level LaFFT classifier outputs.

That sequence keeps interpretation anchored in visible traffic behavior before moving into model-driven summaries.
