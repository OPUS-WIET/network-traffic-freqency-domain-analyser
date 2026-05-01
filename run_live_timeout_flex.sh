#!/bin/bash

# Flexible Timed Live Capture Script
# Passes through all CLI arguments

echo "=========================================="
echo "Timed Live Capture"
echo "=========================================="

# Extract duration if provided, otherwise use default
if [[ "$1" =~ ^[0-9]+$ ]]; then
    DURATION=$1
    shift  # Remove duration from arguments
else
    DURATION=60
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
echo "Duration: ${DURATION}s"
echo "Additional args: $@"
echo "=========================================="
echo "Starting capture..."

# Run with all remaining arguments passed through
timeout $DURATION python -m teams_freq_project.cli live --interface "$INTERFACE" "$@"

if [ $? -eq 124 ]; then
    echo "✓ Capture completed after ${DURATION} seconds"
fi

echo "Output files are in: ./results/"