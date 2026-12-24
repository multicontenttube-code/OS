"""Configuration loader for VortexOS (/etc/vortexos/config.toml + user overrides)."""

from __future__ import annotations

import copy
import tomllib
from pathlib import Path
from typing import Any

DEFAULT_CONFIG: dict[str, Any] = {
    "os": {"name": "VortexOS", "theme": "cyberpunk-indigo"},
    "modes": {
        "boot_policy": "power-aware",
        "ac_default_mode": "gaming",
        "battery_default_mode": "energysave",
        "auto_switch_session_on_power_change": False,
        "auto_switch_power_profile_on_ac_change": True,
        "freeze_waydroid_in_energysave": True,
    },
    "gaming": {
        "compositor": "gamescope",
        "default_fsr": True,
        "default_fps_limit": 0,
        "energysave_fps_limit": 40,
        "mangohud_default": False,
        "proton_ntsync": True,
    },
    "gpu": {
        "auto_probe": True,
        "intel_gen12_preferred_driver": "i915",
        "auto_fsr_on_igpu": True,
    },
    "android": {
        "runtime": "waydroid",
        "image_type": "GAPPS",
        "arm_translator": "auto",
        "touch_mapper": "xtmapper",
    },
    "windows": {
        "prefix_root": "~/Games/VortexPrefixes",
        "proton_default": "GE-Proton",
        "enable_uefi_reboot_helper": True,
    },
}


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def load_config(
    system_path: Path = Path("/etc/vortexos/config.toml"),
    user_path: Path | None = None,
) -> dict[str, Any]:
    """Load merged VortexOS configuration from system defaults and optional user overrides."""
    cfg = copy.deepcopy(DEFAULT_CONFIG)
    if user_path is None:
        user_path = Path.home() / ".config" / "vortexos" / "config.toml"

    for path in (system_path, user_path):
        if path and path.is_file():
            with path.open("rb") as fh:
                parsed = tomllib.load(fh)
            cfg = _deep_merge(cfg, parsed)
    return cfg
