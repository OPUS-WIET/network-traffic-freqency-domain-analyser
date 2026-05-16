# AGENTS.md

Quick-start: `pip install -e .` then `teams-freq --input-dir ./pcaps --output-dir ./results`

## Core CLI

```bash
teams-freq \
  --input-dir ./pcaps \
  --output-dir ./results \
  --bin-ms 20 \
  --flow-pkt-limit 64 \
  --stft-window 256 \
  --stft-overlap-ratio 0.75 \
  --wavelet db1 \
  --wavelet-level 2 \
  --top-n-freq 32 \
  --spec-norm-mode per-pcap   # dB clipping: per-pcap or global
```

With frequency filtering:

```bash
teams-freq analyze \
  --input-dir ./pcaps \
  --output-dir ./results \
  --filter-enable \
  --filter-type butterworth \
  --filter-mode lowpass \
  --filter-order 4 \
  --filter-cutoff-low 10.0
```

With YAML config file:

```bash
teams-freq analyze --load config.yaml
sudo teams-freq live --load config.yaml
```

**Config file structure (analyze mode):**
```yaml
version: "1.0"
mode: "analyze"
input_dir: "./pcaps"
output_dir: "./results"
bin_ms: 20
filter_enable: false
# ... all other options
```

**Config file structure (live mode):**
```yaml
version: "1.0"
mode: "live"
interface: "eth0"
output_dir: "./results"
bin_ms: 20
update_interval: 5
spectrogram_duration_sec: 300
# ... all other options
```

**Mode validation**: Using analyze config with live command (or vice versa) returns error. CLI args override config values.

## Constraints

- Keep outputs as HTML + CSV only
- Keep `random_state=42` for deterministic outputs
- Do NOT add heavy ML pipelines without explicit user request
- Do NOT add HHT - noted as unstable under noise
- Preserve interpretability: every graph explainable in traffic terms

## Implementation

- **Aggregate path**: pcap → packet/byte count time series (bin-ms) → optional frequency filter → FFT spectrum + STFT spectrogram (Hamming window)
- **Flow path**: 5-tuple bidirectional flows → signed packet-length sequence (padded to flow-pkt-limit) → FFT magnitude/phase features (LaFFT-style)
- **Wavelet path**: DWT summary features from same aggregate signals

See `docs/02_methodology.md` before modifying feature extraction.

## Frequency Filtering

The project supports frequency-domain filtering before STFT:

- **Filter types**: butterworth, chebyshev1, chebyshev2, bessel, elliptic
- **Filter modes**: lowpass, highpass, bandpass, bandstop
- **Zero-phase**: Uses `scipy.signal.sosfiltfilt` to avoid phase distortion

See `docs/04_adjustment_guide.md` for detailed filter parameter documentation.

## Good Extensions

- Protocol/port filters before time-series (reveals hidden periodic behavior)
- Median spectrum plots per class
- Confusion matrix heatmap in Plotly
- Threshold detector for low-frequency plateaus
- Parquet output when data grows

## Avoid

- Deep learning unless requested
- HHT (instability noted)
- Replacing CLI shape without strong reason

## Review Checklist

- [ ] Preserves interpretability in traffic terms?
- [ ] CLI workflow simpler or clearer?
- [ ] Improves analysis for 5-minute captures?
- [ ] Outputs human-readable + agent-friendly?

## Doc References

- User workflow: `README.md`
- Architecture intent: `docs/01_project_plan.md`
- Methodology: `docs/02_methodology.md`
- Results interpretation: `docs/03_interpreting_results.md`
- Parameter tuning: `docs/04_adjustment_guide.md`

## Output Structure

```
results/
├── summary.json
├── tables/*.csv      # time series, spectra, wavelet, flow tables, classifier, confusion
└── figures/*.html    # Plotly: time series, FFT, spectrogram, similarity heatmap, t-SNE, importance
```

## Agent Workflow

1. Read `README.md` for user-facing overview
2. Read `docs/01_project_plan.md` for architecture intent
3. Read `docs/02_methodology.md` before modifying feature code
4. Implement new features in `plots.py`, wire in `pipeline.py`
5. If changing defaults, update `config.py`, `README.md`, and docs together

## NEW: Enhanced Live Mode

The live mode now includes ALL the same outputs as batch processing:

### Features
- ✅ Time series plots (HTML + CSV)
- ✅ FFT spectrum plots (HTML + CSV)
- ✅ STFT spectrograms with fixed duration
- ✅ Complete dashboard
- ✅ All data tables

### Fixed-Duration Spectrograms
Use `--spectrogram-duration-sec` to maintain constant X-axis length:
- **True rolling window** - always shows most recent data
- **Real elapsed time** - X-axis shows actual time elapsed since capture start
- **At start (t=0)**: Shows **-120s to 0s** (all blank/zero-filled)
- **At t=60s**: Shows **-60s to 60s** (half blank, half real data)
- **At t=120s**: Shows **0s to 120s** (fully filled)
- **At t=240s**: Shows **120s to 240s** (old data scrolls out)
- Zero-filled beginning at negative times
- Real data fills from left as packets arrive
- All plots (time series, FFT, spectrograms) maintain rolling window

### Usage
```bash
# Basic live capture
teams-freq live --interface eth0

# With 2-minute fixed window
teams-freq live --interface eth0 --spectrogram-duration-sec 120
```

## NEW: Zero-Filled Warm-Up

When packets start after the window begins:
1. Empty bins (zeros) fill the gap
2. Full duration maintained from first update
3. Clear visualization of when packets arrive
4. No dummy packets - uses real zeros

## Agent Workflow for Live Mode

1. Use direct CLI with `sudo teams-freq live [args...]` for all live capture tasks
2. All outputs match batch processing format
3. Fixed-duration ensures stable visualizations

## Per-Flow Live Analysis

Live mode can now track individual network flows and display per-flow analysis:

### Features
- **Flow Detection**: Packets grouped by 5-tuple (src_ip, src_port, dst_ip, dst_port, protocol)
- **Flow Grid**: 5-column grid showing packet spectrograms for each active flow
- **Flow Detail Pages**: Individual pages with packet time series, byte time series, FFT, and spectrogram
- **Stale Flow Removal**: Flows hidden from grid after `spectrogram-duration-sec` with no packets (detail pages remain)
- **LRU Eviction**: Oldest flows evicted when exceeding `--max-flows-tracked` (default: 32)
- **Auto-Refresh**: Both grid and flow detail pages refresh every 5 seconds

### CLI Options
```bash
--enable-flow-analysis    # Enable per-flow analysis (default: true)
--max-flows-tracked       # Maximum flows to track (default: 32)
```

### Output Structure
```
results/figures/live/
├── index.html            # Main dashboard with "View All Flows" link
├── flows.html            # 5-column grid with flow spectrograms
├── time_series.html      # Aggregate time series
├── packet_fft.html       # Aggregate FFT
├── packet_spectrogram.html
└── flows/
    ├── <srcip>_<srcport>_<dstip>_<dstport>_<proto>/
    │   ├── index.html    # Flow detail page
    │   ├── time_series.html
    │   ├── packet_fft.html
    │   └── packet_spectrogram.html
    └── ...
```

### Implementation Notes
- FlowTracker class in `live_capture.py` manages per-flow packet storage
- `_generate_flows_overview()` creates the grid view
- `_generate_flow_index()` creates per-flow detail pages
- Time alignment uses consistent `current_time` calculated once per update iteration
- Stale filtering uses `spectrogram_duration_sec` as threshold