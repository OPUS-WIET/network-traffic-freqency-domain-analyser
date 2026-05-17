# Output Format Reference

What each output file contains.

## Directory Structure

```
results/
├── summary.json
├── tables/
│   ├── time_series_ID.csv
│   ├── fft_spectrum_ID.csv
│   ├── wavelet_features_ID.csv
│   ├── lafft_flows.csv
│   ├── classifier_report.csv
│   └── confusion_matrix.csv
└── figures/
    ├── index.html
    ├── time_series_ID.html
    ├── fft_spectrum_ID.html
    ├── spectrogram_ID.html
    ├── similarity_heatmap.html
    ├── tsne.html
    └── feature_importance.html
```

## summary.json

```json
{
  "pcaps": ["idle", "video", "audio"],
  "n_flows": 386,
  "n_features": 64,
  "macro_f1": 0.20,
  "accuracy": 0.31,
  "output_dir": "results"
}
```

## Tables

### time_series_ID.csv

| Column | Description |
|--------|-------------|
| bin_idx | Time bin index |
| time_s | Time in seconds |
| packet_count | Packets in this bin |
| byte_count | Bytes in this bin |

### fft_spectrum_ID.csv

| Column | Description |
|--------|-------------|
| freq_hz | Frequency (Hz) |
| magnitude | Magnitude value |
| metric | "packet_count" or "byte_count" |

### lafft_flows.csv

| Column | Description |
|--------|-------------|
| flow_id | Flow identifier |
| flow_packets | Total packets in flow |
| flow_bytes | Total bytes in flow |
| mag_00-mag_31 | FFT magnitude bins |
| phase_00-phase_31 | FFT phase bins |

### classifier_report.csv

Per-class metrics: precision, recall, f1-score, support.

### confusion_matrix.csv

Rows = actual class, Columns = predicted class.

## Figures

All figures are interactive Plotly HTML with:
- Zoom and pan
- Hover tooltips
- Export to PNG/SVG

### index.html

Main dashboard with links to all per-pcap dashboards.

### similarity_heatmap.html

Cosine similarity between capture FFT spectra.

### tsne.html

t-SNE projection of LaFFT features, colored by class.

### feature_importance.html

Random Forest feature importance for top features.

---

**Next**: [Filter Design](04-filter-design.md) - Filter parameters