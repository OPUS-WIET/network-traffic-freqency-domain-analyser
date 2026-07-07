# Aggregate Plots

After running batch analysis, you may want to compare plots from multiple pcaps side-by-side. The aggregate command combines plots of the same type into a single multi-subplot figure with a shared colorscale.

## Use Cases

- Compare spectrograms across multiple audio pcaps to spot consistent periodic patterns
- Compare FFT spectra to identify shared frequency signatures
- Compare time series to see differences in burst timing

## Command

```bash
teams-freq aggregate \
  --input-dir ./results/figures \
  --pcap-names "audio,audio_video,teams-audio,google-meets-audio" \
  --plot-type all \
  --output-dir ./results/figures/aggregated
```

## Plot Types

| `--plot-type` | Output files | Description |
|---------------|--------------|-------------|
| `spectrogram` | `spectrogram_packet_*.html`, `spectrogram_byte_*.html` | STFT spectrograms with shared colorbar |
| `fft` | `fft_packet_*.html`, `fft_byte_*.html` | FFT frequency spectra |
| `time_series` | `time_series_packet_*.html`, `time_series_byte_*.html` | Packet/byte count over time |
| `all` | All of the above | Creates files for all plot types |

### CLI Options

| Option | Default | Description |
|--------|---------|-------------|
| `--pcap-names` | (required) | Comma-separated list of pcap stem names (quote the whole value) |
| `--plot-type` | all | Plot type: `spectrogram`, `fft`, `time_series`, `all` |
| `--spec-scale-mode` | linear | Spectrogram scale: `linear` or `log` (dB) |

## Packet vs Byte

Each plot type (except `spectrogram`) generates **two** files — one for packet count and one for byte count:

- `spectrogram_packet_*.html` — spectrogram from packet count time series
- `spectrogram_byte_*.html` — spectrogram from byte count time series
- `fft_packet_*.html` — FFT from packet count series
- `fft_byte_*.html` — FFT from byte count series
- `time_series_packet_*.html` — packet count over time
- `time_series_byte_*.html` — byte count over time

## YAML Config

Instead of CLI arguments, use a YAML config file:

```yaml
version: "1.0"
mode: "aggregate"
input_dir: "./results/figures"
pcap_names:
  - audio
  - audio_video
  - teams-audio
  - google-meets-audio
plot_type: "all"
spec_scale_mode: "linear"  # or "log" for dB scale
output_dir: "./results/figures/aggregated"
```

Run with:
```bash
teams-freq aggregate --load examples/aggregate-default.yaml
```

## Output Files

After running, open `index.html` in the output directory to browse all aggregated plots:

```
results/figures/aggregated/
├── index.html
├── spectrogram_packet_audio_audio_video_teams-audio_google-meets-audio.html
├── spectrogram_byte_audio_audio_video_teams-audio_google-meets-audio.html
├── fft_packet_audio_audio_video_teams-audio_google-meets-audio.html
├── fft_byte_audio_audio_video_teams-audio_google-meets-audio.html
├── time_series_packet_audio_audio_video_teams-audio_google-meets-audio.html
└── time_series_byte_audio_audio_video_teams-audio_google-meets-audio.html
```

## How It Works

The aggregate command:

1. Reads time series data from `results/tables/{pcap}_time_series.csv`
2. Reads FFT spectra from `results/tables/{pcap}_{metric}_spectrum.csv`
3. Recomputes spectrograms using STFT from the time series data
4. Creates multi-subplot figures with consistent color scaling across all subplots

This means spectrograms are regenerated from the raw time series data, ensuring consistent STFT parameters (window=256, overlap=0.75, bin_ms=20) across all pcaps being compared.

## Tips

- Use `--plot-type spectrogram` if you only want spectrogram comparisons
- The pcap names in `--pcap-names` must match directory names in `input_dir` (the `figures/` directory)
- Quote the comma-separated list to prevent shell parsing issues, e.g. `--pcap-names "a,b,c"`
- All spectrograms use a shared colorbar scale so differences are visible at a glance
