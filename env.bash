#!/bin/bash

# This script sets up the environment for the network-traffic-freqency-domain-analyser project
# Source this file at the beginning of your session to ensure all paths are correctly set

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )"

# Check if Python virtual environment exists, if not create it
if [ ! -d "$SCRIPT_DIR/.venv" ]; then
    echo "Creating Python virtual environment..."
    python -m venv "$SCRIPT_DIR/.venv"
    
    # Install the package in development mode
    echo "Installing package in development mode..."
    "$SCRIPT_DIR/.venv/bin/pip" install -U pip
    "$SCRIPT_DIR/.venv/bin/pip" install -e "$SCRIPT_DIR"
fi

# Activate the virtual environment
if [ -f "$SCRIPT_DIR/.venv/bin/activate" ]; then
    source "$SCRIPT_DIR/.venv/bin/activate"
fi

# Add bin to PATH
export PATH="$SCRIPT_DIR/.venv/bin:$PATH"

# Add the project directory to PYTHONPATH
export PYTHONPATH="$SCRIPT_DIR:$PYTHONPATH"

# Add an alias for running teams-freq with sudo while preserving the environment
alias sudo-teams-freq='sudo -E env PATH="$PATH" teams-freq'

echo "Environment set up for network-traffic-freqency-domain-analyser"
echo "Virtual environment: $(python -c "import sys; print(sys.prefix)")"
echo "You can now use 'teams-freq' directly or 'sudo-teams-freq' for commands requiring sudo"
