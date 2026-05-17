# Live Capture

Monitor network traffic in real-time with rolling window spectrograms.

## Basic Usage

```bash
sudo teams-freq live --interface eth0 --output-dir ./results
```

**Note**: Live capture requires root privileges (sudo).

## Quick Options

```bash
sudo teams-freq live \
  --interface eth0 \
  --output-dir ./results \
  --update-interval 5 \
  --spectrogram-duration-sec 120
```

| Parameter | Description | Default |
|-----------|-------------|---------|
| `--interface` | Network interface (eth0, wlan0, etc.) | Required |
| `--output-dir` | Output directory | ./results |
| `--update-interval` | Seconds between updates | 5 |
| `--spectrogram-duration-sec` | Window size in seconds | 300 |
| `--capture-rotation-sec` | PCAP rotation interval | 60 |

## Rolling Window

The spectrogram shows a fixed-duration window that slides forward:

- **At start (t=0)**: Shows -120s to 0s (blank)
- **At t=60s**: Shows -60s to 60s (half filled)
- **At t=120s**: Shows 0s to 120s (fully filled)
- **At t=240s**: Shows 120s to 240s (old data scrolls out)

Use `--spectrogram-duration-sec` to control window size:

| Window Size | Use Case |
|-------------|----------|
| 30-60s | Real-time monitoring |
| 120-300s | Trend analysis |
| 300-600s | Long-term patterns |

## Per-Flow Analysis

Track individual network flows:

```bash
sudo teams-freq live \
  --interface eth0 \
  --enable-flow-analysis \
  --max-flows-tracked 32
```

Flow data shows:
- Packet time series per flow
- Byte time series per flow
- FFT spectrum per flow
- Spectrogram per flow

## With Frequency Filtering

```bash
sudo teams-freq live \
  --interface eth0 \
  --filter-enable \
  --filter-type butterworth \
  --filter-mode lowpass \
  --filter-cutoff-high 15.0
```

## With YAML Config

```bash
sudo teams-freq live --load examples/live-monitor.yaml
```

## Live Dashboard

Open `results/figures/live/index.html` in your browser:

- Aggregate time series
- FFT spectrum
- Spectrogram
- Link to flow grid (if enabled)

Flow grid at `results/figures/live/flows.html` shows:
- 5-column grid of flow spectrograms
- Auto-refresh every 5 seconds

## Finding Your Interface

```bash
# List network interfaces
ip link show

# Or use the CLI
sudo teams-freq live --help
```

## Common Issues

| Issue | Solution |
|-------|-----------|
| No packets captured | Verify interface with `ip link show` |
| Permission denied | Use sudo |
| Slow updates | Increase `--update-interval` |
| Memory issues | Reduce `--spectrogram-duration-sec` |

## Keyboard Interrupt

Press **Ctrl+C** to stop capture cleanly. The final summary will show total packet counts.

---

**Next**: [Interpreting Results](03-interpret-results.md) - Understand output files