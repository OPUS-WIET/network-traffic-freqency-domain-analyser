# Teams Frequency Analysis - Documentation

A ready-to-run Python toolkit for exploring network traffic pcaps with frequency-domain methods. Analyzes packet captures using FFT, STFT, LaFFT flow fingerprints, and wavelet features.

## Quick Links

### Getting Started
- [Installation](getting-started/01-installation.md) - Set up the environment
- [Quick Start](getting-started/02-quick-start.md) - Run your first analysis in 5 minutes
- [Configuration Files](getting-started/03-config-files.md) - YAML config reference

### How-To Guides
- [Running Batch Analysis](guides/01-run-analysis.md) - Analyze pcap files
- [Live Capture](guides/02-live-capture.md) - Real-time network monitoring
- [Interpreting Results](guides/03-interpret-results.md) - Understanding output files
- [Tuning Parameters](guides/04-tune-parameters.md) - Optimize for your captures
- [Aggregate Plots](guides/05-aggregate-plots.md) - Combine plots from multiple pcaps

### Reference
- [CLI Options](reference/01-cli-options.md) - Command-line arguments
- [YAML Schema](reference/02-yaml-schema.md) - Configuration file format
- [Output Format](reference/03-output-format.md) - Output file structure
- [Filter Design](reference/04-filter-design.md) - Frequency filter parameters

### Explanation
- [Methodology](explanation/01-methodology.md) - How the analysis works
- [Architecture](explanation/02-architecture.md) - Project design overview
- [Frequency Analysis Concepts](explanation/03-frequency-analysis.md) - FFT/STFT concepts

---

## Common Tasks

| Task | Guide |
|------|-------|
| Analyze pcap files | [Run Analysis](guides/01-run-analysis.md) |
| Monitor live traffic | [Live Capture](guides/02-live-capture.md) |
| Aggregate plots | [Aggregate Plots](guides/05-aggregate-plots.md) |
| Configure filtering | [Filter Design](reference/04-filter-design.md) |
| Understand outputs | [Interpreting Results](guides/03-interpret-results.md) |
| Tune parameters | [Tuning Guide](guides/04-tune-parameters.md) |

---

## Output Structure

```
results/
├── summary.json
├── tables/
│   ├── time_series.csv
│   ├── fft_spectrum.csv
│   ├── wavelet_features.csv
│   └── lafft_flows.csv
└── figures/
    ├── time_series.html
    ├── fft_spectrum.html
    ├── spectrogram.html
    └── ...
```

---

## Version

Current version: **0.1.0**

See [Changelog](migration/01-changelog.md) for version history.