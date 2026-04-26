#!/usr/bin/env bash
set -euo pipefail

INPUT_DIR="./pcaps"
BASE_OUTPUT_DIR="./sweep_results"

DEFAULT_BIN_MS=20
DEFAULT_FLOW_PKT_LIMIT=64
DEFAULT_STFT_WINDOW=256
DEFAULT_STFT_OVERLAP_RATIO=0.75
DEFAULT_WAVELET="db1"
DEFAULT_WAVELET_LEVEL=2
DEFAULT_TOP_N_FREQ=32

mkdir -p "$BASE_OUTPUT_DIR"

run_variant() {
  local variant_name="$1"
  local output_dir="${BASE_OUTPUT_DIR}/${variant_name}"

  echo "=================================================="
  echo "Running variant: ${variant_name}"
  echo "Output dir: ${output_dir}"
  echo "=================================================="

  rm -rf "$output_dir"
  mkdir -p "$output_dir"

  teams-freq \
    --input-dir "$INPUT_DIR" \
    --output-dir "$output_dir" \
    --bin-ms "$BIN_MS" \
    --flow-pkt-limit "$FLOW_PKT_LIMIT" \
    --stft-window "$STFT_WINDOW" \
    --stft-overlap-ratio "$STFT_OVERLAP_RATIO" \
    --wavelet "$WAVELET" \
    --wavelet-level "$WAVELET_LEVEL" \
    --top-n-freq "$TOP_N_FREQ"

  echo "Finished: ${variant_name}"
  echo
}

sweep_bin_ms() {
  for value in 5 10 20 30 40 50; do
    BIN_MS="$value"
    FLOW_PKT_LIMIT="$DEFAULT_FLOW_PKT_LIMIT"
    STFT_WINDOW="$DEFAULT_STFT_WINDOW"
    STFT_OVERLAP_RATIO="$DEFAULT_STFT_OVERLAP_RATIO"
    WAVELET="$DEFAULT_WAVELET"
    WAVELET_LEVEL="$DEFAULT_WAVELET_LEVEL"
    TOP_N_FREQ="$DEFAULT_TOP_N_FREQ"

    run_variant "bin_ms_${value}"
  done
}

sweep_flow_pkt_limit() {
  for value in 32 64 128 256; do
    BIN_MS="$DEFAULT_BIN_MS"
    FLOW_PKT_LIMIT="$value"
    STFT_WINDOW="$DEFAULT_STFT_WINDOW"
    STFT_OVERLAP_RATIO="$DEFAULT_STFT_OVERLAP_RATIO"
    WAVELET="$DEFAULT_WAVELET"
    WAVELET_LEVEL="$DEFAULT_WAVELET_LEVEL"
    TOP_N_FREQ="$DEFAULT_TOP_N_FREQ"

    run_variant "flow_pkt_limit_${value}"
  done
}

sweep_stft_window() {
  for value in 64 128 256 512; do
    BIN_MS="$DEFAULT_BIN_MS"
    FLOW_PKT_LIMIT="$DEFAULT_FLOW_PKT_LIMIT"
    STFT_WINDOW="$value"
    STFT_OVERLAP_RATIO="$DEFAULT_STFT_OVERLAP_RATIO"
    WAVELET="$DEFAULT_WAVELET"
    WAVELET_LEVEL="$DEFAULT_WAVELET_LEVEL"
    TOP_N_FREQ="$DEFAULT_TOP_N_FREQ"

    run_variant "stft_window_${value}"
  done
}

sweep_stft_overlap_ratio() {
  for value in 0.5 0.75 0.9; do
    BIN_MS="$DEFAULT_BIN_MS"
    FLOW_PKT_LIMIT="$DEFAULT_FLOW_PKT_LIMIT"
    STFT_WINDOW="$DEFAULT_STFT_WINDOW"
    STFT_OVERLAP_RATIO="$value"
    WAVELET="$DEFAULT_WAVELET"
    WAVELET_LEVEL="$DEFAULT_WAVELET_LEVEL"
    TOP_N_FREQ="$DEFAULT_TOP_N_FREQ"

    run_variant "stft_overlap_${value}"
  done
}

sweep_wavelet() {
  for value in db1 db4 sym5; do
    BIN_MS="$DEFAULT_BIN_MS"
    FLOW_PKT_LIMIT="$DEFAULT_FLOW_PKT_LIMIT"
    STFT_WINDOW="$DEFAULT_STFT_WINDOW"
    STFT_OVERLAP_RATIO="$DEFAULT_STFT_OVERLAP_RATIO"
    WAVELET="$value"
    WAVELET_LEVEL="$DEFAULT_WAVELET_LEVEL"
    TOP_N_FREQ="$DEFAULT_TOP_N_FREQ"

    run_variant "wavelet_${value}"
  done
}

sweep_wavelet_level() {
  for value in 2 3 4; do
    BIN_MS="$DEFAULT_BIN_MS"
    FLOW_PKT_LIMIT="$DEFAULT_FLOW_PKT_LIMIT"
    STFT_WINDOW="$DEFAULT_STFT_WINDOW"
    STFT_OVERLAP_RATIO="$DEFAULT_STFT_OVERLAP_RATIO"
    WAVELET="$DEFAULT_WAVELET"
    WAVELET_LEVEL="$value"
    TOP_N_FREQ="$DEFAULT_TOP_N_FREQ"

    run_variant "wavelet_level_${value}"
  done
}

sweep_top_n_freq() {
  for value in 16 32 64; do
    BIN_MS="$DEFAULT_BIN_MS"
    FLOW_PKT_LIMIT="$DEFAULT_FLOW_PKT_LIMIT"
    STFT_WINDOW="$DEFAULT_STFT_WINDOW"
    STFT_OVERLAP_RATIO="$DEFAULT_STFT_OVERLAP_RATIO"
    WAVELET="$DEFAULT_WAVELET"
    WAVELET_LEVEL="$DEFAULT_WAVELET_LEVEL"
    TOP_N_FREQ="$value"

    run_variant "top_n_freq_${value}"
  done
}

# Choose exactly one sweep to run by uncommenting it:

sweep_bin_ms
# sweep_flow_pkt_limit
# sweep_stft_window
# sweep_stft_overlap_ratio
# sweep_wavelet
# sweep_wavelet_level
# sweep_top_n_freq