# Quick Start

Get up and running with Teams Frequency Analysis in 5 minutes.

## Step 1: Prepare Your Data

Place your `.pcap` or `.pcapng` files in a directory:

```text
pcaps/
├── idle.pcap
├── idle_clicking.pcap
├── video.pcap
├── audio.pcap
└── audio_video.pcap
```

The **filename stem** becomes the class label automatically.

## Step 2: Run Analysis

```bash
teams-freq analyze --input-dir ./pcaps --output-dir ./results
```

## Step 3: View Results

Open `results/figures/index.html` in your browser to see interactive plots:

- **Time Series** - Packet and byte counts over time
- **FFT Spectrum** - Frequency domain view
- **Spectrogram** - Time-frequency visualization
- **Similarity Heatmap** - Compare captures
- **t-SNE** - Visual cluster check

## Common Variations

### With Custom Parameters

```bash
teams-freq analyze \
  --input-dir ./pcaps \
  --output-dir ./results \
  --bin-ms 10 \
  --stft-window 512 \
  --wavelet sym5
```

### With YAML Config

```bash
teams-freq analyze --load examples/analyze-default.yaml
```

### With Frequency Filtering

```bash
teams-freq analyze \
  --input-dir ./pcaps \
  --output-dir ./results \
  --filter-enable \
  --filter-type butterworth \
  --filter-mode lowpass \
  --filter-cutoff-high 10.0
```

## Live Capture

Monitor network traffic in real-time:

```bash
sudo teams-freq live --interface eth0 --output-dir ./results
```

With fixed-duration window:

```bash
sudo teams-freq live \
  --interface eth0 \
  --spectrogram-duration-sec 120 \
  --output-dir ./results
```

## Output Files

After running, check:

| File | Description |
|------|-------------|
| `results/summary.json` | Run summary |
| `results/tables/time_series.csv` | Raw time series data |
| `results/figures/time_series.html` | Interactive time series plot |
| `results/figures/spectrogram.html` | Interactive spectrogram |

---

**Next Step**: [Running Analysis](guides/01-run-analysis.md) - More detailed usage