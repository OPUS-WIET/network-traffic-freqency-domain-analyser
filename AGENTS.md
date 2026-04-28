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

## Constraints

- Keep outputs as HTML + CSV only
- Keep `random_state=42` for deterministic outputs
- Do NOT add heavy ML pipelines without explicit user request
- Do NOT add HHT - noted as unstable under noise
- Preserve interpretability: every graph explainable in traffic terms

## Implementation

- **Aggregate path**: pcap → packet/byte count time series (bin-ms) → FFT spectrum + STFT spectrogram (Hamming window)
- **Flow path**: 5-tuple bidirectional flows → signed packet-length sequence (padded to flow-pkt-limit) → FFT magnitude/phase features (LaFFT-style)
- **Wavelet path**: DWT summary features from same aggregate signals

See `docs/02_methodology.md` before modifying feature extraction.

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
- Pre-fills with zero values until real packets arrive
- Ensures spectrogram starts at full duration immediately
- Prevents growing window effect

### Usage
```bash
# Basic live capture
teams-freq live --interface eth0

# With 2-minute fixed window
teams-freq live --interface eth0 --spectrogram-duration-sec 120
```

### Scripts
- `run_live_flex.sh` - Continuous capture
- `run_live_timeout_flex.sh` - Auto-stop after duration
- Both support all CLI arguments

## NEW: Zero-Filled Warm-Up

When packets start after the window begins:
1. Empty bins (zeros) fill the gap
2. Full duration maintained from first update
3. Clear visualization of when packets arrive
4. No dummy packets - uses real zeros

## Agent Workflow for Live Mode

1. Use `run_live_flex.sh` for continuous monitoring
2. Use `run_live_timeout_flex.sh` for timed captures
3. All outputs match batch processing format
4. Fixed-duration ensures stable visualizations