#!/bin/bash

# Enhanced Live Spectrogram Capture Script
# Passes through all CLI arguments for maximum flexibility

echo "=========================================="
echo "Enhanced Live Spectrogram Capture"
echo "=========================================="

# Extract duration if provided, otherwise use default
if [[ "$1" =~ ^[0-9]+$ ]]; then
    DURATION=$1
    shift  # Remove duration from arguments
else
    DURATION=30
fi

# If no interface specified, use default
if [ $# -eq 0 ] || [[ ! "$1" =~ ^- ]]; then
    INTERFACE=${1:-eno1}
    shift  # Remove interface from arguments
else
    INTERFACE="eno1"
fi

# Activate virtual environment
source /home/kacper/network-traffic-freqency-domain-analyser/.venv/bin/activate

echo "Interface: ${INTERFACE}"
echo "Duration: ${DURATION}s (Press Ctrl+C to stop early)"
echo "Additional args: $@"
echo "=========================================="
echo "Starting capture..."
echo "---"

# Run with all remaining arguments passed through
timeout $DURATION python -m teams_freq_project.cli live --interface "$INTERFACE" "$@"

RESULT=$?

if [ $RESULT -eq 124 ]; then
    echo "---"
    echo "✓ Capture completed after ${DURATION} seconds"
else
    echo "---"
    echo "Capture stopped (exit code: $RESULT)"
fi

echo ""
echo "Output files are in: ./results/"
echo "  - figures/live/* (HTML visualizations)"
echo "  - tables/live* (CSV data)"
echo ""
echo "To view: sudo chown \$USER:\$USER ./results/figures/live/*.html"
echo "Then open: firefox ./results/figures/live/index.html"