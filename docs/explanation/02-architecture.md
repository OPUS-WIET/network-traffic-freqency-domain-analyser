# Architecture

Project design and component overview.

## Component Map

```
teams_freq_project/
├── cli.py           # Command-line interface
├── config.py        # Configuration dataclass
├── pcap_reader.py   # PCAP file parsing (dpkt)
├── live_capture.py # Live capture (scapy)
├── features.py      # Feature extraction
├── filters.py       # Frequency filter design
├── plots.py         # Plotly visualizations
├── pipeline.py      # Main orchestration
├── utils.py         # Shared utilities
└── yaml_loader.py   # Config file loading
```

## Data Flow

```
PCAP Files → pcap_reader → features.py → plots.py
                                    ↓
                              pipeline.py
                                    ↓
                              Output Files
```

## Key Components

### cli.py
- Typer-based CLI with `analyze` and `live` commands
- Handles config loading and CLI argument merging
- Validates parameters

### config.py
- `AnalysisConfig` dataclass with all parameters
- Centralizes default values

### pcap_reader.py
- Reads pcap/pcapng files with dpkt
- Supports IPv4 and IPv6
- Groups packets into bidirectional flows

### live_capture.py
- Uses scapy for live capture
- FlowTracker class manages per-flow data
- Rolling window with fixed duration

### features.py
- `build_time_series()` - Aggregate packets into bins
- `aggregate_fft_features()` - FFT descriptors
- `stft_spectrogram()` - Time-frequency heatmap
- `wavelet_features()` - DWT decomposition
- `flow_lafft_features()` - LaFFT fingerprints
- `apply_frequency_filter()` - Filter time series

### filters.py
- Filter design using scipy.signal
- Supports Butterworth, Chebyshev I/II, Bessel, Elliptic
- Zero-phase filtering with sosfiltfilt

### plots.py
- Plotly-based interactive visualizations
- Consistent HTML wrapper with descriptions

### pipeline.py
- Main `run_analysis()` and `run_live_analysis()`
- Orchestrates all components
- Generates HTML dashboards

### utils.py
- Shared IP address parsing
- Shared transport layer parsing

### yaml_loader.py
- Loads and validates YAML configs
- Converts to AnalysisConfig

## Design Principles

1. **Interpretability first** - All outputs explainable in traffic terms
2. **CSV + HTML as primary outputs** - Human-readable and interactive
3. **Explicit parameters** - Every tuning point is adjustable
4. **No heavy ML** - Exploratory classifier only, no deep learning

## Extension Points

### Adding a new feature
1. Add function to `features.py`
2. Call from `pipeline.py`
3. Add visualization to `plots.py` if needed

### Adding a new plot
1. Add function to `plots.py`
2. Use `_write()` helper for consistent format
3. Call from `pipeline.py`

### Adding a new CLI option
1. Add to command in `cli.py`
2. Add to `config.py` if needed
3. Add to `yaml_loader.py` if config support needed

---

**Next**: [Frequency Analysis Concepts](03-frequency-analysis.md) - FFT/STFT background