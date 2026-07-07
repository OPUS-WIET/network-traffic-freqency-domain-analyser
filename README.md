# Teams Frequency Analysis Project

This project is a ready-to-run Python toolkit for exploring Microsoft Teams traffic pcaps with frequency-domain methods. It combines three complementary ideas: aggregate FFT/STFT on time-binned packet series, LaFFT-style flow fingerprints from packet-length sequences, and optional wavelet features inspired by time-frequency detection papers.

The project is designed for a workflow where you place several labeled pcaps in one folder, run a single command, and inspect interactive Plotly outputs plus CSV summaries. The intended capture set matches your use case: `idle`, `idle_clicking`, `video`, `audio`, and `audio_video`, but the code also works with any similarly labeled filenames.

## What it implements

### Aggregate time-series analysis

The toolkit converts each pcap into packet-count and byte-count time series using fixed-width time bins, because STFT and related time-frequency methods operate on sampled signals rather than raw packet lists. It then computes FFT descriptors and STFT spectrograms, following the same packet-count-signal framing used in the time-frequency network analysis paper.

### Flow-level LaFFT analysis

For every bidirectional flow, the toolkit builds a signed packet-length sequence, pads or truncates it to a fixed number of packets, and computes FFT magnitude and phase features. This follows the LaFFT idea that packet-length sequences can be transformed into equal-length frequency-domain fingerprints that work well with non-linear classifiers such as Random Forests.

### Optional wavelet descriptors

The aggregate packet-count and byte-count signals also get DWT-based summary features. This is included because DWT is often effective for non-stationary network traffic and was reported as especially useful when traffic patterns have structured transient behavior.

## Project structure

```text
teams_freq_project/
├── pyproject.toml
├── README.md
├── AGENTS.md
├── docs/
│   ├── index.md                    # Documentation home
│   ├── getting-started/           # Installation & quick start
│   ├── guides/                     # How-to guides
│   ├── reference/                  # CLI, YAML, output refs
│   ├── explanation/                # Methodology & concepts
│   └── migration/                   # Changelog
├── examples/                       # Example YAML configs
└── teams_freq_project/
    ├── cli.py
    ├── config.py
    ├── features.py
    ├── filters.py
    ├── live_capture.py
    ├── pcap_reader.py
    ├── pipeline.py
    ├── plots.py
    └── utils.py
```

For full documentation, see [docs/index.md](docs/index.md).

## Installation

### 0. Set up environment (recommended)

Before starting, source the environment setup script to configure paths and create the virtual environment:

```bash
source env.bash
```

This will:
- Create a Python virtual environment if it doesn't exist
- Install the package in development mode
- Activate the virtual environment
- Set up your PATH and PYTHONPATH correctly
- Create the `sudo-teams-freq` alias for easy sudo execution

### Manual Setup (alternative)

If you prefer to set up the environment manually:

```bash
# Create a virtual environment
python -m venv .venv

# Activate it
source .venv/bin/activate

# Install the package
pip install -U pip
pip install -e .
```

On Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -U pip
pip install -e .
```

## Input layout

Put your pcaps in a directory such as `./pcaps/`:

```text
pcaps/
├── idle.pcap
├── idle_clicking.pcap
├── video.pcap
├── audio.pcap
└── audio_video.pcap
```

The filename stem becomes the class label and the figure prefix. That means `audio_video.pcap` is treated as label `audio_video` automatically.

## Run

```bash
# Basic batch analysis
teams-freq analyze --input-dir ./pcaps --output-dir ./results
```

A more explicit run with tunable parameters:

```bash
teams-freq analyze \
  --input-dir ./pcaps \
  --output-dir ./results \
  --bin-ms 20 \
  --flow-pkt-limit 64 \
  --stft-window 256 \
  --stft-overlap-ratio 0.75 \
  --wavelet db1 \
  --wavelet-level 2 \
  --top-n-freq 32 \
  --spec-norm-mode per-pcap \
  --spec-scale-mode linear
```

With frequency-domain filtering:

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

## Configuration File (YAML)

You can also load configuration from a YAML file instead of specifying all options on the command line:

```bash
teams-freq analyze --load config.yaml
```

### Config File Structure

**For analyze mode:**
```yaml
version: "1.0"
mode: "analyze"           # Required: must be "analyze" or "live"
input_dir: "./pcaps"      # Required for analyze mode
output_dir: "./results"
bin_ms: 20
flow_pkt_limit: 64
stft_window: 256
stft_overlap_ratio: 0.75
wavelet: "db1"
wavelet_level: 2
top_n_freq: 32
start_sec: 0.0
end_sec: 0.0
spec_norm_mode: "per-pcap"
spec_scale_mode: "linear"
filter_enable: false
filter_type: "butterworth"
filter_mode: "lowpass"
filter_order: 4
filter_cutoff_low: 0.0
filter_cutoff_high: 0.0
filter_passband_ripple_db: 1.0
filter_stopband_atten_db: 40.0
```

**For live mode:**
```yaml
version: "1.0"
mode: "live"              # Required: must be "analyze" or "live"
interface: "eth0"         # Required for live mode
output_dir: "./results"
bin_ms: 20
flow_pkt_limit: 64
stft_window: 256
stft_overlap_ratio: 0.75
wavelet: "db1"
wavelet_level: 2
top_n_freq: 32
spec_norm_mode: "per-pcap"
spec_scale_mode: "linear"
update_interval: 5
capture_rotation_sec: 60
live_label: "live"
spectrogram_duration_sec: 300
enable_flow_analysis: true
max_flows_tracked: 32
filter_enable: false
filter_type: "butterworth"
filter_mode: "lowpass"
filter_order: 4
filter_cutoff_low: 0.0
filter_cutoff_high: 0.0
filter_passband_ripple_db: 1.0
filter_stopband_atten_db: 40.0
```

### Mode Validation

The config file must have `mode` set to match the command you use:
- Use analyze configs with `teams-freq analyze --load config.yaml`
- Use live configs with `sudo teams-freq live --load config.yaml`

If you try to use an analyze config with the live command (or vice versa), you'll get an error:
```
Error: Config file is for 'analyze' mode. Use with 'teams-freq analyze' command.
```

### CLI Override

You can still override specific values from the config file using CLI arguments:
```bash
teams-freq analyze --load config.yaml --bin-ms 10
```

This will use the config from `config.yaml` but override `bin-ms` to 10.

## Live Capture

You can also analyze live network traffic from an interface with **enhanced features** and **full parameter support**:

### Basic Usage
```bash
# Basic live capture
sudo-teams-freq live --interface eth0 --output-dir ./results
```

### Enhanced Live Mode (NEW!)
The live mode now includes **all the same outputs and parameters as batch processing**:

- ✅ **Time series plots** - Packet and byte counts over time
- ✅ **FFT spectrum plots** - Frequency domain analysis
- ✅ **STFT spectrograms** - Time-frequency visualization
- ✅ **Wavelet features** - DWT-based summaries (when enabled)
- ✅ **Flow-level LaFFT** - Flow fingerprinting (when enabled)
- ✅ **Complete dashboard** - Unified HTML dashboard
- ✅ **CSV data tables** - All raw data exported
- ✅ **Full parameter support** - All batch mode parameters available

### Fixed-Duration Spectrograms (NEW!)
Use `--spectrogram-duration-sec` to maintain constant X-axis length:

```bash
# Live capture with 120-second rolling window
sudo-teams-freq live \
  --interface eth0 \
  --spectrogram-duration-sec 120 \
  --output-dir ./results
```

**Rolling Window Behavior:**
- **At start (t=0)**: Shows time range from **-120s to 0s** (all blank)
- **As time progresses**: Window slides forward, always showing most recent 120 seconds
- **At t=60s**: Shows **-60s to 60s** (first half blank, second half with real data)
- **At t=120s**: Shows **0s to 120s** (fully filled with real data)
- **At t=240s**: Shows **120s to 240s** (oldest data scrolls out)

**Key Features:**
- **True rolling window** - always shows the most recent data
- **Real elapsed time** - X-axis shows actual time elapsed since capture start
- **Zero-filled beginning** - starts with blank data at negative times
- **Real data fills from left** - packets appear and move right as time advances
- **Consistent size** - spectrogram maintains same dimensions
- **Clear time labeling** - shows actual elapsed time ranges in plot titles
- **Full parameter parity** - all batch mode features now available in live mode

### All Live Parameters
```bash
# Full live capture with all parameters
sudo-teams-freq live \
  --interface eth0 \
  --output-dir ./results \
  --update-interval 2 \
  --spectrogram-duration-sec 60 \
  --bin-ms 20 \
  --flow-pkt-limit 64 \
  --stft-window 512 \
  --stft-overlap-ratio 0.75 \
  --wavelet db1 \
  --wavelet-level 2 \
  --top-n-freq 32 \
  --spec-scale-mode linear
```

With frequency filtering enabled:

```bash
sudo-teams-freq live \
  --interface eth0 \
  --filter-enable \
  --filter-type butterworth \
  --filter-mode lowpass \
  --filter-order 4 \
  --filter-cutoff-low 10.0
```

- `--interface`: Network interface name (e.g., eth0, wlan0)
- `--update-interval`: Seconds between updates (default: 5)
- `--spectrogram-duration-sec`: X-axis duration in seconds (default: 300)
- `--capture-rotation-sec`: PCAP rotation interval (default: 60)
- `--live-label`: Output label prefix (default: "live")
- `--enable-flow-analysis`: Enable per-flow analysis (default: true)
- `--max-flows-tracked`: Maximum number of flows to track (default: 32)
- `--filter-enable`: Enable frequency-domain filtering (default: false)
- `--filter-type`: Filter type - butterworth, chebyshev1, chebyshev2, bessel, elliptic
- `--filter-mode`: Filter mode - lowpass, highpass, bandpass, bandstop
- `--filter-order`: Filter order (default: 4)
- `--filter-cutoff-low`: Low cutoff frequency in Hz
- `--filter-cutoff-high`: High cutoff frequency in Hz
- `--filter-passband-ripple-db`: Passband ripple in dB (for Chebyshev I, Elliptic)
- `--filter-stopband-atten-db`: Stopband attenuation in dB (for Chebyshev II, Elliptic)
- **All other parameters match batch mode** (bin-ms, flow-pkt-limit, stft-window, etc.)

### Direct CLI Usage

Use the `sudo-teams-freq` alias for full control:

```bash
# Basic live capture
sudo-teams-freq live --interface eth0 --output-dir ./results

# With 2-minute fixed window
sudo-teams-freq live --interface eth0 --spectrogram-duration-sec 120 --output-dir ./results

# All parameters
sudo-teams-freq live --interface eth0 \
  --output-dir ./results \
  --update-interval 5 \
  --spectrogram-duration-sec 120 \
  --capture-rotation-sec 60 \
  --bin-ms 20 \
  --flow-pkt-limit 64 \
  --stft-window 256 \
  --stft-overlap-ratio 0.75 \
  --wavelet db1 \
  --wavelet-level 2 \
  --top-n-freq 32 \
  --spec-scale-mode linear \
  --enable-flow-analysis \
  --max-flows-tracked 32
```

### Per-Flow Analysis (NEW!)
Live mode now includes per-flow analysis that divides traffic into separate flows based on 5-tuple (src_ip, src_port, dst_ip, dst_port, protocol):

```bash
# Enable per-flow analysis (enabled by default)
sudo-teams-freq live --interface eth0 --enable-flow-analysis --max-flows-tracked 32
```

**Features:**
- **Flow Grid View**: 5-column grid showing packet spectrograms for each active flow
- **Flow Detail Pages**: Individual pages with packet/byte time series, FFT, and spectrogram
- **Auto-Refresh**: Both grid and detail pages refresh every 5 seconds
- **Stale Flow Removal**: Flows disappear from the grid after no packets for `spectrogram-duration-sec` seconds (their detail pages remain accessible)

**Output Structure:**
```
results/figures/live/
├── index.html              # Main aggregate dashboard + link to flows
├── flows.html              # 5-column grid with all active flow spectrograms
├── time_series.html        # Aggregate time series
├── packet_fft.html         # Aggregate FFT
├── packet_spectrogram.html # Aggregate spectrogram
└── flows/
    ├── 192.168.1.5_443_10.0.0.1_80_TCP/
    │   ├── index.html      # Flow detail page
    │   ├── time_series.html
    │   ├── packet_fft.html
    │   └── packet_spectrogram.html
    └── ...
```

**Flow Naming**: Flows are named as `srcip_srcport_dstip_dstport_prot` (e.g., `192.168.1.5_443_10.0.0.1_80_TCP`)

**LRU Eviction**: When more than `--max-flows-tracked` flows are active, the oldest (least recently used) flow is removed from tracking.

### Aggregate Mode
You can also aggregate existing per-pcap plots into combined multi-subplot figures:

```bash
# Aggregate specific pcaps using CLI
teams-freq aggregate \
  --input-dir ./results/figures \
  --pcap-names "audio,audio_video,teams-audio,google-meets-audio" \
  --plot-type all \
  --output-dir ./results/figures/aggregated

# Or using a YAML config file
teams-freq aggregate --load examples/aggregate-default.yaml
```

**Aggregated Output Structure:**
```
results/figures/aggregated/
├── index.html
├── spectrogram_packet_...html         # Packet count spectrograms
├── spectrogram_byte_...html           # Byte count spectrograms
├── fft_packet_...html                 # Packet count FFT
├── fft_byte_...html                   # Byte count FFT
├── time_series_packet_...html         # Packet count time series
└── time_series_byte_...html          # Byte count time series
```

**Features:**
- **Separate packet/byte plots**: Each plot type generates two variants (packet + byte)
- **Shared colorbar**: Spectrograms use a consistent colorscale across all subplots
- **2-column grid layout**: Subplots arranged in auto-sized grid
- **Config file support**: Load aggregate settings from YAML

**YAML Config Structure for aggregate mode:**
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
output_dir: "./results/figures/aggregated"
```

List available interfaces:
```bash
sudo-teams-freq live --help
```

## Output

The output directory contains:

- `summary.json`: top-level run summary.
- `tables/*.csv`: extracted time series, spectra, wavelet summaries, LaFFT flow tables, classifier report, confusion matrix, and similarity matrices.
- `figures/*.html`: interactive Plotly graphs for time series, FFT spectra, spectrograms, similarity heatmaps, t-SNE projections, and feature importance.

## How to read the graphs

### Time series

These plots show packet count and byte count over time. Long flat plateaus suggest sustained behavior, while short spikes often correspond to user-driven bursts such as interface activity or signaling bursts.

### FFT spectrum

The x-axis is variation frequency, not packet rate itself. A strong low-frequency concentration means the traffic changes slowly over time, while peaks at specific frequencies suggest periodic packetization or repeated burst cycles.

### Spectrogram

The spectrogram is the most useful “what changed when” view. Horizontal bands point to periodic behavior, and vertical streaks show short-lived events such as clicks, UI actions, or abrupt media-rate changes.

### Spectrum similarity heatmap

This compares average spectra across capture types using cosine similarity. Values closer to 1 mean the two capture types have similar aggregate frequency signatures.

### LaFFT t-SNE and feature importance

The t-SNE chart is a visual sanity check for cluster separation, while the feature importance chart reveals which magnitude or phase bins matter most to the Random Forest classifier. LaFFT reports that early low-frequency bins often contribute strongly, which is why the project highlights them clearly.

## Practical expectations for your Teams captures

For Teams-like workloads, the most plausible separation pattern is that `idle` and `idle_clicking` remain relatively low energy, `audio` appears steadier with periodic packetization, `video` shows stronger and broader burst structure, and `audio_video` combines both behaviors. The code does not assume these outcomes, but the graphs are arranged to make those differences easy to inspect.

## Limitations

- The classifier is exploratory, not a production detector.
- Flow extraction uses classic 5-tuple grouping and does not reconstruct every higher-level application transaction.
- Frequency-domain results depend strongly on bin width, flow length, and STFT window size, so parameter tuning matters.
- HHT is intentionally not included in the first version because recent work notes instability under noisy conditions and variable decomposition behavior.

## Suggested first adjustments

- Use `--bin-ms 10` if you want finer detail for media packetization patterns.
- Use `--flow-pkt-limit 128` if your media flows are long and stable, but remember that LaFFT warns that too-large vectors can add zero-padding and reduce usefulness.
- Compare `db1` level 2 and `sym5` level 4 when exploring wavelet descriptors, since those combinations performed well in the comparative DWT study under different traffic conditions.

## Next steps before extending the project

A good next iteration is to inspect a few initial runs, decide whether the aggregate or flow view is more informative for your pcaps, and then tighten the defaults around that choice. For example, if spectrograms are the clearest discriminator, focus on better binning and thresholding; if flow clusters separate cleanly, expand the LaFFT classifier pipeline.
