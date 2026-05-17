# Tuning Parameters

Optimize parameters based on your captures and what you want to see.

## Quick Parameter Guide

| Symptom | Try |
|---------|-----|
| Spectrogram too smooth | Reduce `bin_ms` or `stft_window` |
| Spectrogram too noisy | Increase `bin_ms` or `stft_window` |
| LaFFT classes overlap | Try different `flow_pkt_limit` |
| Identical aggregate spectra | Split by protocol/port first |
| Weak signals hard to see | Use `--spec-scale-mode log` |
| Compare energy across captures | Use `--spec-norm-mode global` |

## bin_ms - Time Resolution

```bash
--bin-ms 10   # Finer detail, more data points
--bin-ms 50   # Smoother, more aggregate
```

- **Smaller** (10ms): Reveal fine timing, short bursts
- **Larger** (50-100ms): Emphasize slower changes

Recommended: 10-20ms for Teams captures

## stft_window - Frequency Resolution

```bash
--stft-window 128   # Better time resolution
--stft-window 512   # Better frequency resolution
```

- **Smaller**: Better event localization
- **Larger**: Better frequency precision

Default: 256 with 0.75 overlap

## flow_pkt_limit - LaFFT Vector Size

```bash
--flow-pkt-limit 32   # Focus on early packets
--flow-pkt-limit 128  # More flow structure
```

- **Smaller**: Focus on early packets, less padding
- **Larger**: More structure, but more zero-padding

Note: Larger isn't always better. Too much padding reduces quality.

## spectrogram_duration_sec - Live Window

```bash
--spectrogram-duration-sec 60   # Quick updates
--spectrogram-duration-sec 300 # Long-term trends
```

- **Smaller**: Faster updates, less history
- **Larger**: More context, slower updates

## spec_norm_mode - Normalization

```bash
--spec-norm-mode per-pcap   # Compare relative structure
--spec-norm-mode global    # Compare absolute energy
```

- **per-pcap**: Best for comparing structure within captures
- **global**: Best for comparing energy levels across captures

## spec_scale_mode - Display Scale

```bash
--spec-scale-mode linear   # Default
--spec-scale-mode log      # Reveal weak signals
```

- **linear**: Show relative intensity
- **log**: Show weak signals alongside strong ones

## When to Use Filters

| Goal | Filter |
|------|--------|
| Remove high-frequency noise | Lowpass |
| Remove low-frequency drift | Highpass |
| Isolate specific band | Bandpass |
| Remove interference | Bandstop |

Example:
```bash
--filter-enable \
--filter-type butterworth \
--filter-mode lowpass \
--filter-order 4 \
--filter-cutoff-high 10.0
```

See [Filter Design](../reference/04-filter-design.md) for detailed filter parameters.

## Recommended Review Cycle

1. Run once with defaults
2. Inspect spectrograms and similarity heatmap
3. Adjust `bin_ms` and `stft_window` if needed
4. Check LaFFT t-SNE and classifier report
5. Adjust `flow_pkt_limit` only after flow inspection

## Parameter Examples

### Fine-Grained Media Analysis
```bash
teams-freq analyze \
  --input-dir ./pcaps \
  --output-dir ./results \
  --bin-ms 10 \
  --stft-window 512 \
  --spec-scale-mode log
```

### Compare Energy Across Captures
```bash
teams-freq analyze \
  --input-dir ./pcaps \
  --output-dir ./results \
  --spec-norm-mode global \
  --spec-scale-mode log
```

### Isolate Periodic Patterns
```bash
teams-freq analyze \
  --input-dir ./pcaps \
  --output-dir ./results \
  --filter-enable \
  --filter-mode bandpass \
  --filter-cutoff-low 2.0 \
  --filter-cutoff-high 8.0
```

---

**Next**: [CLI Options](../reference/01-cli-options.md) - Complete reference