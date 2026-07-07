"""YAML configuration file loader for Teams Frequency Analysis."""

from pathlib import Path
from typing import Any

import yaml

from .config import AnalysisConfig, AggConfig

CONFIG_SCHEMA_VERSION = "1.0"

COMMON_OPTIONS = {
    "input_dir": {"type": str, "default": "./pcaps"},
    "output_dir": {"type": str, "default": "./results"},
    "bin_ms": {"type": int, "default": 20},
    "flow_pkt_limit": {"type": int, "default": 64},
    "stft_window": {"type": int, "default": 256},
    "stft_overlap_ratio": {"type": float, "default": 0.75},
    "wavelet": {"type": str, "default": "db1"},
    "wavelet_level": {"type": int, "default": 2},
    "top_n_freq": {"type": int, "default": 32},
    "spec_norm_mode": {"type": str, "default": "per-pcap"},
    "spec_scale_mode": {"type": str, "default": "linear"},
    "random_state": {"type": int, "default": 42},
}

ANALYZE_OPTIONS = {
    "start_sec": {"type": float, "default": 0.0},
    "end_sec": {"type": float, "default": 0.0},
}

LIVE_OPTIONS = {
    "interface": {"type": str, "default": ""},
    "update_interval": {"type": int, "default": 5},
    "capture_rotation_sec": {"type": int, "default": 60},
    "live_label": {"type": str, "default": "live"},
    "spectrogram_duration_sec": {"type": int, "default": 300},
    "enable_flow_analysis": {"type": bool, "default": True},
    "max_flows_tracked": {"type": int, "default": 32},
}

FILTER_OPTIONS = {
    "filter_enable": {"type": bool, "default": False},
    "filter_type": {"type": str, "default": "butterworth"},
    "filter_mode": {"type": str, "default": "lowpass"},
    "filter_order": {"type": int, "default": 4},
    "filter_cutoff_low": {"type": float, "default": 0.0},
    "filter_cutoff_high": {"type": float, "default": 0.0},
    "filter_passband_ripple_db": {"type": float, "default": 1.0},
    "filter_stopband_atten_db": {"type": float, "default": 40.0},
}

AGGREGATE_OPTIONS = {
    "input_dir": {"type": str, "default": "./results/figures"},
    "output_dir": {"type": str, "default": "./results/figures/aggregated"},
    "pcap_names": {"type": list, "default": []},
    "plot_type": {"type": str, "default": "all"},
    "spec_scale_mode": {"type": str, "default": "linear"},
}

AGGREGATE_REQUIRED = ["mode", "pcap_names"]

ALL_OPTIONS = {**COMMON_OPTIONS, **ANALYZE_OPTIONS, **LIVE_OPTIONS, **FILTER_OPTIONS, **AGGREGATE_OPTIONS}

ANALYZE_REQUIRED = ["mode", "input_dir"]
LIVE_REQUIRED = ["mode"]


class ConfigValidationError(Exception):
    """Raised when configuration validation fails."""
    pass


def _convert_value(key: str, value: Any) -> Any:
    """Convert YAML value to expected type."""
    if key == "pcap_names":
        if isinstance(value, list):
            return [str(v) for v in value]
        raise ConfigValidationError(f"Invalid value for '{key}': expected list, got {type(value).__name__}")
    expected_type = ALL_OPTIONS.get(key, {}).get("type")
    if expected_type is None:
        return value
    try:
        return expected_type(value)
    except (ValueError, TypeError) as e:
        raise ConfigValidationError(f"Invalid value for '{key}': expected {expected_type.__name__}, got {type(value).__name__}") from e


def load_config(config_path: Path) -> dict:
    """Load and validate YAML configuration file.

    Args:
        config_path: Path to the YAML configuration file.
    Returns:
        Dictionary with validated configuration values.
    Raises:
        FileNotFoundError: If config file doesn't exist.
        ConfigValidationError: If config is invalid.
    """
    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    try:
        with open(config_path, "r") as f:
            data = yaml.safe_load(f) or {}
    except yaml.YAMLError as e:
        raise ConfigValidationError(f"Failed to parse YAML: {e}") from e
    if not isinstance(data, dict):
        raise ConfigValidationError("Configuration must be a YAML dictionary")
    version = data.get("version", "1.0")
    if version != CONFIG_SCHEMA_VERSION:
        raise ConfigValidationError(f"Unsupported config version: {version}. Expected {CONFIG_SCHEMA_VERSION}")
    mode = data.get("mode")
    if mode is None:
        raise ConfigValidationError("Missing required field: 'mode' (must be 'analyze', 'live', or 'aggregate')")
    if mode not in ("analyze", "live", "aggregate"):
        raise ConfigValidationError(f"Invalid mode: '{mode}'. Must be 'analyze', 'live', or 'aggregate'")
    validated = {}
    required_fields = ANALYZE_REQUIRED if mode == "analyze" else (LIVE_REQUIRED if mode == "live" else AGGREGATE_REQUIRED)
    for field in required_fields:
        if field not in data:
            raise ConfigValidationError(f"Missing required field for {mode} mode: '{field}'")
    for key, spec in ALL_OPTIONS.items():
        if key in data:
            value = data[key]
            if value is not None:
                validated[key] = _convert_value(key, value)
            else:
                validated[key] = spec["default"]
        elif key in required_fields:
            raise ConfigValidationError(f"Missing required field: '{key}'")
        else:
            validated[key] = spec["default"]
    validated["mode"] = mode
    return validated


def config_to_analysis_config(config_dict: dict, command_mode: str) -> AnalysisConfig:
    """Convert validated config dict to AnalysisConfig dataclass.

    Args:
        config_dict: Validated configuration dictionary.
        command_mode: The command mode ('analyze' or 'live').

    Returns:
        AnalysisConfig instance.

    Raises:
        ConfigValidationError: If config mode doesn't match command mode.
    """
    config_mode = config_dict.get("mode")

    if config_mode != command_mode:
        if command_mode == "live":
            raise ConfigValidationError(
                f"Config file is for '{config_mode}' mode. Use with 'teams-freq analyze' command."
            )
        else:
            raise ConfigValidationError(
                f"Config file is for '{config_mode}' mode. Use with 'teams-freq live' command."
            )

    kwargs = {}

    for field in ["input_dir", "output_dir"]:
        if field in config_dict:
            kwargs[field] = Path(config_dict[field])

    for field, default in [
        ("bin_ms", 20),
        ("flow_pkt_limit", 64),
        ("stft_window", 256),
        ("stft_overlap_ratio", 0.75),
        ("wavelet", "db1"),
        ("wavelet_level", 2),
        ("random_state", 42),
        ("top_n_freq", 32),
        ("start_sec", 0.0),
        ("end_sec", 0.0),
        ("spec_norm_mode", "per-pcap"),
        ("spec_scale_mode", "linear"),
        ("interface", ""),
        ("update_interval", 5),
        ("capture_rotation_sec", 60),
        ("live_label", "live"),
        ("spectrogram_duration_sec", 300),
        ("enable_flow_analysis", True),
        ("max_flows_tracked", 32),
        ("filter_enable", False),
        ("filter_type", "butterworth"),
        ("filter_mode", "lowpass"),
        ("filter_order", 4),
        ("filter_cutoff_low", 0.0),
        ("filter_cutoff_high", 0.0),
        ("filter_passband_ripple_db", 1.0),
        ("filter_stopband_atten_db", 40.0),
    ]:
        kwargs[field] = config_dict.get(field, default)

    return AnalysisConfig(**kwargs)


def config_to_agg_config(config_dict: dict) -> AggConfig:
    """Convert validated config dict to AggConfig dataclass.

    Args:
        config_dict: Validated configuration dictionary.

    Returns:
        AggConfig instance.
    """
    mode = config_dict.get("mode")
    if mode != "aggregate":
        raise ConfigValidationError(
            f"Config file is for '{mode}' mode. Use with 'teams-freq aggregate' command."
        )
    input_dir = config_dict.get("input_dir", "./results/figures")
    if isinstance(input_dir, str):
        input_dir = Path(input_dir)
    output_dir = config_dict.get("output_dir", "./results/figures/aggregated")
    if isinstance(output_dir, str):
        output_dir = Path(output_dir)
    pcap_names = config_dict.get("pcap_names", [])
    plot_type = config_dict.get("plot_type", "all")
    spec_scale_mode = config_dict.get("spec_scale_mode", "linear")
    return AggConfig(
        input_dir=input_dir,
        output_dir=output_dir,
        pcap_names=pcap_names,
        plot_type=plot_type,
        spec_scale_mode=spec_scale_mode,
    )