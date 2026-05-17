# Changelog

All notable changes to this project will be documented in this file.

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