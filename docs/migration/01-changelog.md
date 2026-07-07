# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

### Added
- **Aggregate mode** (`teams-freq aggregate`): combine plots from multiple pcaps into
  multi-subplot figures with shared colorbar (spectrogram), shared axis ranges (FFT),
  or per-pcap subplot grid (time series). Supports packet/byte variants for each
  plot type. See [Aggregate Plots](../guides/05-aggregate-plots.md).
- YAML schema now accepts `mode: aggregate` and `pcap_names: [...]`. See
  [YAML Schema](../reference/02-yaml-schema.md).

### Changed
- Plotly axes (titles and ticks) bumped to font size 20 across all existing plots
  for better readability in dashboard view.

## [0.1.0] - 2024

### Added
- Initial release
- Batch pcap analysis with FFT/STFT
- LaFFT flow fingerprinting
- Wavelet DWT features
- Live packet capture
- Per-flow analysis in live mode
- Rolling window spectrograms
- Frequency filtering (Butterworth, Chebyshev, Bessel, Elliptic)
- YAML configuration support
- Plotly interactive visualizations

### Output Formats
- HTML dashboards with interactive plots
- CSV tables for all features
- JSON summary with classifier metrics

---

For methodology details, see [Methodology](../explanation/01-methodology.md).
For parameter tuning, see [Tuning Parameters](../guides/04-tune-parameters.md).