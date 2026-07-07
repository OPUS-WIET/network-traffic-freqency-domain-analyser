# Configuration Files

Use YAML configuration files to save and reuse analysis settings.

## Basic Configuration

Create a file like `config.yaml`:

```yaml
version: "1.0"
mode: "analyze"
input_dir: "./pcaps"
output_dir: "./results"
bin_ms: 20
```

Then run:

```bash
teams-freq analyze --load config.yaml
```

## Mode Validation

The `mode` field must match the command:

| Config Mode | Command |
|-------------|---------|
| `"analyze"` | `teams-freq analyze` |
| `"live"` | `teams-freq live` |

Using the wrong command with a config file returns an error.

## Complete Options

### Analyze Mode

```yaml
version: "1.0"
mode: "analyze"
input_dir: "./pcaps"
output_dir: "./results"

# Time series
bin_ms: 20

# LaFFT features
flow_pkt_limit: 64

# STFT settings
stft_window: 256
stft_overlap_ratio: 0.75

# Wavelet DWT
wavelet: "db1"
wavelet_level: 2

# FFT features
top_n_freq: 32

# Time range (0 = use full capture)
start_sec: 0.0
end_sec: 0.0

# Spectrogram display
spec_norm_mode: "per-pcap"  # or "global"
spec_scale_mode: "linear"  # or "log"

# Frequency filtering (optional)
filter_enable: false
filter_type: "butterworth"
filter_mode: "lowpass"
filter_order: 4
filter_cutoff_low: 0.0
filter_cutoff_high: 10.0
filter_passband_ripple_db: 1.0
filter_stopband_atten_db: 40.0
```

### Live Mode

```yaml
version: "1.0"
mode: "live"
interface: "eth0"
output_dir: "./results"

# Time series
bin_ms: 20

# Live capture
update_interval: 5
capture_rotation_sec: 60

# LaFFT features
flow_pkt_limit: 64

# STFT settings
stft_window: 256
stft_overlap_ratio: 0.75

# Wavelet DWT
wavelet: "db1"
wavelet_level: 2

# FFT features
top_n_freq: 32

# Spectrogram
spectrogram_duration_sec: 300

# Per-flow analysis
enable_flow_analysis: true
max_flows_tracked: 32

# Spectrogram display
spec_norm_mode: "per-pcap"
spec_scale_mode: "linear"

# Frequency filtering (optional)
filter_enable: false
filter_type: "butterworth"
filter_mode: "lowpass"
filter_order: 4
filter_cutoff_low: 0.0
filter_cutoff_high: 10.0
```

## CLI Override

CLI arguments override config file values:

```bash
teams-freq analyze --load config.yaml --bin-ms 10
```

This uses `config.yaml` but overrides `bin-ms` to 10.

## Example Configs

The `examples/` directory contains ready-to-use configs:

| File | Description |
|------|-------------|
| `examples/analyze-default.yaml` | Default settings |
| `examples/analyze-with-filter.yaml` | With lowpass filter |
| `examples/analyze-bandpass-filter.yaml` | Bandpass filter |
| `examples/live-monitor.yaml` | Live capture config |

---

**Next**: [Run Analysis](../guides/01-run-analysis.md) - Detailed usage guide