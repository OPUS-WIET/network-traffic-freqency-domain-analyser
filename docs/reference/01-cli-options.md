# CLI Options Reference

Complete list of command-line arguments.

## analyze command

```bash
teams-freq analyze [OPTIONS]
```

### Required Options

| Option | Description |
|--------|-------------|
| `--input-dir PATH` | Directory containing pcap files |
| `--output-dir PATH` | Directory for output files |

### Common Options

| Option | Default | Description |
|--------|---------|-------------|
| `--bin-ms INTEGER` | 20 | Time-bin width in milliseconds |
| `--flow-pkt-limit INTEGER` | 64 | Packets per flow for LaFFT |
| `--stft-window INTEGER` | 256 | STFT window length in samples |
| `--stft-overlap-ratio FLOAT` | 0.75 | STFT overlap ratio |
| `--wavelet TEXT` | db1 | Wavelet family name |
| `--wavelet-level INTEGER` | 2 | Wavelet decomposition level |
| `--top-n-freq INTEGER` | 32 | Number of FFT bins to export |
| `--spec-norm-mode TEXT` | per-pcap | Normalization mode |
| `--spec-scale-mode TEXT` | linear | Scale mode |

### Time Range Options

| Option | Default | Description |
|--------|---------|-------------|
| `--start-sec FLOAT` | 0.0 | Skip packets before N seconds |
| `--end-sec FLOAT` | 0.0 | Stop at N seconds (0=end) |

### Filter Options

| Option | Default | Description |
|--------|---------|-------------|
| `--filter-enable / --no-filter-enable` | false | Enable frequency filtering |
| `--filter-type TEXT` | butterworth | Filter type |
| `--filter-mode TEXT` | lowpass | Filter mode |
| `--filter-order INTEGER` | 4 | Filter order |
| `--filter-cutoff-low FLOAT` | 0.0 | Low cutoff frequency (Hz) |
| `--filter-cutoff-high FLOAT` | 0.0 | High cutoff frequency (Hz) |
| `--filter-passband-ripple-db FLOAT` | 1.0 | Passband ripple (dB) |
| `--filter-stopband-atten-db FLOAT` | 40.0 | Stopband attenuation (dB) |

### Config Options

| Option | Description |
|--------|-------------|
| `--load FILE` | Load configuration from YAML file |

---

## live command

```bash
teams-freq live [OPTIONS]
```

### Required Options

| Option | Description |
|--------|-------------|
| `--interface TEXT` | Network interface (eth0, wlan0, etc.) |

### Common Options

| Option | Default | Description |
|--------|---------|-------------|
| `--output-dir PATH` | ./results | Output directory |
| `--update-interval INTEGER` | 5 | Seconds between updates |
| `--spectrogram-duration-sec INTEGER` | 300 | Window size in seconds |
| `--capture-rotation-sec INTEGER` | 60 | PCAP rotation interval |
| `--bin-ms INTEGER` | 20 | Time-bin width in ms |
| `--flow-pkt-limit INTEGER` | 64 | Packets per flow |
| `--stft-window INTEGER` | 256 | STFT window size |
| `--stft-overlap-ratio FLOAT` | 0.75 | STFT overlap |
| `--wavelet TEXT` | db1 | Wavelet family |
| `--wavelet-level INTEGER` | 2 | Wavelet level |
| `--top-n-freq INTEGER` | 32 | FFT bins to export |

### Live-Specific Options

| Option | Default | Description |
|--------|---------|-------------|
| `--live-label TEXT` | live | Output label prefix |
| `--enable-flow-analysis / --no-enable-flow-analysis` | true | Enable per-flow analysis |
| `--max-flows-tracked INTEGER` | 32 | Max flows to track |

### Display Options

| Option | Default | Description |
|--------|---------|-------------|
| `--spec-norm-mode TEXT` | per-pcap | Normalization mode |
| `--spec-scale-mode TEXT` | linear | Scale mode |

### Filter Options

Same as analyze command (see above).

---

## Filter Types and Modes

### Filter Types

- `butterworth` - Smooth response, no ripple
- `chebyshev1` - Passband ripple allowed
- `chebyshev2` - Stopband ripple allowed
- `bessel` - Best phase response
- `elliptic` - Both pass/stop ripple

### Filter Modes

- `lowpass` - Pass frequencies below cutoff
- `highpass` - Pass frequencies above cutoff
- `bandpass` - Pass frequencies in range
- `bandstop` - Attenuate frequencies in range

---

**Next**: [YAML Schema](02-yaml-schema.md) - Config file format
---

## aggregate command

```bash
teams-freq aggregate [OPTIONS]
```

Combines plots from multiple pcap directories into a single multi-subplot figure.

### Required Options

| Option | Description |
|--------|-------------|
| `--input-dir PATH` | Directory containing per-pcap figure subdirectories (e.g., `figures/`) |
| `--pcap-names TEXT` | Comma-separated list of pcap stem names (quote the whole value) |

### Optional Options

| Option | Default | Description |
|--------|---------|-------------|
| `--output-dir PATH` | `./results/figures/aggregated` | Output directory for aggregated plots |
| `--plot-type TEXT` | all | Plot type to aggregate: `spectrogram`, `fft`, `time_series`, `all` |
| `--load FILE` | - | Load configuration from YAML file |

### Plot Types

| Value | Generated files |
|-------|-----------------|
| `spectrogram` | `spectrogram_packet/*.html`, `spectrogram_byte/*.html` |
| `fft` | `fft_packet/*.html`, `fft_byte/*.html` |
| `time_series` | `time_series_packet/*.html`, `time_series_byte/*.html` |
| `all` | All of the above |

### Examples

```bash
# Aggregate all plot types
teams-freq aggregate \
  --input-dir ./results/figures \
  --pcap-names "audio,audio_video,teams-audio" \
  --plot-type all

# Aggregate only spectrograms
teams-freq aggregate \
  --input-dir ./results/figures \
  --pcap-names "audio,video,audio_video" \
  --plot-type spectrogram

# Load from config file
teams-freq aggregate --load examples/aggregate-default.yaml
```

