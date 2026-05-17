# Running Batch Analysis

Analyze pcap files to extract frequency-domain features and generate visualizations.

## Basic Usage

```bash
teams-freq analyze --input-dir ./pcaps --output-dir ./results
```

This will:
1. Find all `.pcap`/`.pcapng` files in `./pcaps/`
2. Extract packet/byte time series per capture
3. Compute FFT spectra and STFT spectrograms
4. Group packets into flows and compute LaFFT fingerprints
5. Train a Random Forest classifier (if enough data)
6. Generate interactive Plotly HTML visualizations

## Required Arguments

| Argument | Description |
|----------|-------------|
| `--input-dir` | Directory containing pcap files |
| `--output-dir` | Directory for output files |

## Common Options

```bash
teams-freq analyze \
  --input-dir ./pcaps \
  --output-dir ./results \
  --bin-ms 20 \
  --flow-pkt-limit 64 \
  --stft-window 256 \
  --stft-overlap-ratio 0.75 \
  --wavelet db1 \
  --wavelet-level 2 \
  --top-n-freq 32 \
  --spec-norm-mode per-pcap
```

### Time Series Options

| Parameter | Description | Default |
|-----------|-------------|---------|
| `--bin-ms` | Time bin width (ms) | 20 |
| `--start-sec` | Skip packets before N seconds | 0.0 |
| `--end-sec` | Stop at N seconds (0=end) | 0.0 |

### LaFFT Options

| Parameter | Description | Default |
|-----------|-------------|---------|
| `--flow-pkt-limit` | Packets per flow for FFT | 64 |

### STFT Options

| Parameter | Description | Default |
|-----------|-------------|---------|
| `--stft-window` | Window size in samples | 256 |
| `--stft-overlap-ratio` | Overlap ratio (0-1) | 0.75 |

### Wavelet Options

| Parameter | Description | Default |
|-----------|-------------|---------|
| `--wavelet` | Wavelet family name | db1 |
| `--wavelet-level` | Decomposition level | 2 |

### Output Options

| Parameter | Description | Default |
|-----------|-------------|---------|
| `--spec-norm-mode` | Normalization: per-pcap or global | per-pcap |
| `--spec-scale-mode` | Scale: linear or log | linear |

## With Frequency Filtering

```bash
teams-freq analyze \
  --input-dir ./pcaps \
  --output-dir ./results \
  --filter-enable \
  --filter-type butterworth \
  --filter-mode lowpass \
  --filter-order 4 \
  --filter-cutoff-high 10.0
```

See [Filter Design](../reference/04-filter-design.md) for filter parameter details.

## With YAML Config

```bash
teams-freq analyze --load examples/analyze-default.yaml
```

## With CLI Overrides

```bash
teams-freq analyze --load config.yaml --bin-ms 10 --stft-window 512
```

## Input File Naming

Files are automatically labeled from filenames:

| Filename | Label |
|----------|-------|
| `idle.pcap` | idle |
| `idle_clicking.pcap` | idle_clicking |
| `video.pcap` | video |
| `audio.pcap` | audio |
| `teams-video.pcap` | teams-video |

## Output Files

After running, check:

```
results/
├── summary.json                    # Run summary
├── tables/
│   ├── time_series_*.csv           # Time series per pcap
│   ├── fft_spectrum_*.csv          # FFT spectrum per pcap
│   ├── wavelet_features_*.csv      # Wavelet features
│   ├── lafft_flows.csv             # LaFFT flow data
│   ├── classifier_report.csv       # Classification results
│   └── confusion_matrix.csv         # Confusion matrix
└── figures/
    ├── index.html                  # Dashboard
    ├── time_series_*.html          # Time series plots
    ├── fft_spectrum_*.html         # FFT plots
    ├── spectrogram_*.html          # Spectrograms
    ├── similarity_heatmap.html      # Cross-capture similarity
    ├── tsne.html                   # t-SNE projection
    └── feature_importance.html      # RF feature importance
```

---

**Next**: [Live Capture](02-live-capture.md) - Real-time monitoring