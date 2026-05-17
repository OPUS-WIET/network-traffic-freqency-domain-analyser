# Installation

This guide covers setting up the Teams Frequency Analysis toolkit.

## Requirements

- Python 3.10+
- Linux (recommended for live capture)
- Root/sudo access for live packet capture

## Quick Install

```bash
# Clone or navigate to the project directory
cd /path/to/network-traffic-freqency-domain-analyser

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate

# Install the package
pip install -U pip
pip install -e .
```

## Alternative: Using env.bash

```bash
source env.bash
```

This script will:
- Create a Python virtual environment if needed
- Install the package in development mode
- Activate the virtual environment
- Set up PATH and PYTHONPATH
- Create `sudo-teams-freq` alias for live capture

## Verify Installation

```bash
# Check CLI is available
teams-freq --help

# Run a test analysis
teams-freq analyze --input-dir ./pcaps --output-dir ./results
```

## System Requirements

### For Live Capture (sudo required)
- `libpcap` development headers
- Root access for packet capture

```bash
# Debian/Ubuntu
sudo apt install libpcap-dev

# RHEL/CentOS
sudo yum install libpcap-devel
```

## Optional: Full Dependencies

The `pyproject.toml` lists all dependencies. The main ones are:

| Package | Purpose |
|---------|---------|
| `dpkt` | PCAP file parsing |
| `scapy` | Live packet capture |
| `numpy` | Numerical computing |
| `scipy` | FFT and signal processing |
| `scikit-learn` | ML classification |
| `plotly` | Interactive visualizations |
| `pywavelets` | Wavelet decomposition |
| `typer` | CLI framework |

## Troubleshooting

### "command not found: teams-freq"

Ensure the virtual environment is activated:
```bash
source .venv/bin/activate
```

Or reinstall:
```bash
pip install -e .
```

### Permission denied for live capture

Live capture requires root privileges:
```bash
sudo teams-freq live --interface eth0
```

Or use the alias if configured:
```bash
sudo-teams-freq live --interface eth0
```

### Missing libpcap

Install development headers:
```bash
# Ubuntu/Debian
sudo apt install libpcap-dev

# macOS
brew install libpcap

# Fedora/RHEL
sudo dnf install libpcap-devel
```

---

**Next Step**: [Quick Start](02-quick-start.md) - Run your first analysis