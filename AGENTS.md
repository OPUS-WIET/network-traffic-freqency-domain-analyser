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