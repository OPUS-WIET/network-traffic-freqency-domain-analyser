# YAML Schema Reference

Complete configuration file format.

## Version Header

Every config file must start with:

```yaml
version: "1.0"
mode: "analyze"  # or "live", "aggregate"
```

## Common Options

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| `output_dir` | string | "./results" | Output directory |
| `bin_ms` | int | 20 | Time bin width (ms) |
| `flow_pkt_limit` | int | 64 | Packets per flow |
| `stft_window` | int | 256 | STFT window size |
| `stft_overlap_ratio` | float | 0.75 | STFT overlap |
| `wavelet` | string | "db1" | Wavelet family |
| `wavelet_level` | int | 2 | Wavelet level |
| `top_n_freq` | int | 32 | FFT bins to export |
| `spec_norm_mode` | string | "per-pcap" | Normalization |
| `spec_scale_mode` | string | "linear" | Scale mode |

## Analyze Mode

Required: `input_dir`

```yaml
version: "1.0"
mode: "analyze"
input_dir: "./pcaps"
output_dir: "./results"

# Optional: time range
start_sec: 0.0
end_sec: 0.0

# Optional: frequency filtering
filter_enable: false
filter_type: "butterworth"
filter_mode: "lowpass"
filter_order: 4
filter_cutoff_low: 0.0
filter_cutoff_high: 10.0
filter_passband_ripple_db: 1.0
filter_stopband_atten_db: 40.0
```

## Live Mode

Required: `interface`

```yaml
version: "1.0"
mode: "live"
interface: "eth0"
output_dir: "./results"

# Live capture settings
update_interval: 5
capture_rotation_sec: 60
live_label: "live"

# Spectrogram window
spectrogram_duration_sec: 300

# Per-flow analysis
enable_flow_analysis: true
max_flows_tracked: 32

# Optional: frequency filtering
filter_enable: false
filter_type: "butterworth"
filter_mode: "lowpass"
filter_order: 4
filter_cutoff_low: 0.0
filter_cutoff_high: 10.0
filter_passband_ripple_db: 1.0
filter_stopband_atten_db: 40.0
```

## Valid Values

| Key | Allowed Values |
|-----|---------------|
| `mode` | "analyze", "live", "aggregate" |
| `wavelet` | "db1", "db2", "sym2", "sym5", etc. (PyWavelets names) |
| `spec_norm_mode` | "per-pcap", "global" |
| `spec_scale_mode` | "linear", "log" |
| `filter_type` | "butterworth", "chebyshev1", "chebyshev2", "bessel", "elliptic" |
| `filter_mode` | "lowpass", "highpass", "bandpass", "bandstop" |
| `plot_type` | "spectrogram", "fft", "time_series", "all" |

## Aggregate Mode

Required: `pcap_names`


```yaml
version: "1.0"
mode: "aggregate"
input_dir: "./results/figures"
output_dir: "./results/figures/aggregated"
pcap_names:
  - audio
  - audio_video
  - teams-audio
  - google-meets-audio
plot_type: "all"  # spectrogram, fft, time_series, all
```

---

**Next**: [Output Format](03-output-format.md) - Output file structure