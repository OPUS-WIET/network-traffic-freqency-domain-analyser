# Interpreting Results

Understanding the output files and what they tell you about your captures.

## Output Files

### Summary

- `results/summary.json` - Run overview with counts and classifier metrics

### Tables (CSV)

| File | Contents |
|------|----------|
| `time_series_*.csv` | Packet/byte counts per time bin |
| `fft_spectrum_*.csv` | Frequency magnitudes |
| `wavelet_features_*.csv` | DWT coefficients |
| `lafft_flows.csv` | Flow-level FFT features |
| `classifier_report.csv` | Precision/recall/F1 per class |
| `confusion_matrix.csv` | Actual vs predicted class matrix |

### Figures (HTML)

| File | Description |
|------|-------------|
| `time_series_*.html` | Packet and byte counts over time |
| `fft_spectrum_*.html` | Frequency spectrum plot |
| `spectrogram_*.html` | STFT time-frequency heatmap |
| `similarity_heatmap.html` | Cross-capture similarity matrix |
| `tsne.html` | LaFFT feature visualization |
| `feature_importance.html` | Random Forest feature ranking |

## How to Interpret Each Output

### Time Series

**What it shows**: Packet count and byte count per time bin.

**What to look for**:
- Flat plateaus = sustained steady behavior
- Spikes = bursts (user clicks, media bursts)
- Gaps = silence or no packets

For Teams captures: idle should be sparse, video should have regular bursts.

### FFT Spectrum

**What it shows**: Frequency content of the entire capture.

**Important**: X-axis is **rate of change**, not packet rate.

**What to look for**:
- Low-frequency heavy = slow-changing traffic
- Sharp peaks = periodic patterns
- Flat spectrum = random/noise-like

### Spectrogram

**What it shows**: How frequency content changes over time.

**What to look for**:
- Horizontal bands = periodic behavior
- Vertical streaks = short bursts
- Low-frequency blocks = sustained activity

This is the most informative view for short captures.

### Similarity Heatmap

**What it shows**: How similar captures are based on FFT spectra.

**What to look for**:
- High similarity (near 1) = similar traffic patterns
- Low similarity (near 0) = different patterns

Useful for seeing which captures cluster together.

### t-SNE Plot

**What it shows**: LaFFT flows projected to 2D.

**What to look for**:
- Clear clusters = flows separate well
- Overlap = flows look similar (classifier may still work)

### Feature Importance

**What it shows**: Which FFT bins matter most for classification.

**What to look for**:
- Early bins dominate = coarse structure matters
- Even distribution = multiple frequencies contribute

## Recommended Review Order

1. **Time series** - Get baseline feel for each capture
2. **Spectrograms** - See when patterns occur
3. **Similarity heatmap** - Compare captures to each other
4. **t-SNE** - Check flow-level clustering
5. **Classifier report** - See actual performance

## For Teams Captures

A sensible order:

1. Compare `idle` vs `idle_clicking` spectrograms
2. Compare `audio` vs `video` FFT and STFT views
3. Compare `audio_video` against both in similarity heatmap
4. Then check LaFFT classifier outputs

## Common Patterns

| Pattern | Likely Meaning |
|---------|----------------|
| Flat low spectrum | Idle or background traffic |
| Sharp periodic peaks | Media packetization |
| Vertical bursts | User interaction |
| Strong high-freq | Noisy or erratic traffic |
| Similar audio+video | Media streams dominate |

## Metrics

- **Macro F1** - Use when classes are unbalanced
- **Accuracy** - Can be misleading with imbalanced data
- **Confusion matrix** - Shows which classes confuse each other

---

**Next**: [Tuning Parameters](04-tune-parameters.md) - Optimize for your captures