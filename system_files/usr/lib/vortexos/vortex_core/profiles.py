"""Per-Game Performance Profiles (Windows, Linux, Android) & GPU-Agnostic Vulkan Upscaler presets.

All Gamescope scalers (FSR, NIS, Integer, Native) run purely on open-source Vulkan shaders and work
natively on Intel Iris Xe / Arc, AMD Radeon, and NVIDIA GPUs.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

UPSCALER_SPECS: dict[str, dict[str, object]] = {
    "native": {
        "label": "Native",
        "detail": "1080p Native · No Upscaling",
        "gamescope_scaler": None,
        "render_w": 1920,
        "render_h": 1080,
    },
    "fsr-quality": {
        "label": "FSR Quality",
        "detail": "Open Vulkan FSR · 77% scale (Intel/AMD/NVIDIA)",
        "gamescope_scaler": "fsr",
        "render_w": 1477,
        "render_h": 831,
    },
    "fsr-balanced": {
        "label": "FSR Balanced",
        "detail": "Open Vulkan FSR · 720p -> 1080p",
        "gamescope_scaler": "fsr",
        "render_w": 1280,
        "render_h": 720,
    },
    "fsr-performance": {
        "label": "FSR Performance",
        "detail": "Open Vulkan FSR · Max FPS for iGPUs",
        "gamescope_scaler": "fsr",
        "render_w": 1130,
        "render_h": 636,
    },
    "nis": {
        "label": "NIS Sharp",
        "detail": "Open Vulkan Image Scaling · Crisp edges",
        "gamescope_scaler": "nis",
        "render_w": 1280,
        "render_h": 720,
    },
    "integer": {
        "label": "Integer Pixel",
        "detail": "1:1 Sharp Pixel Scaling for 2D / Indie titles",
        "gamescope_scaler": "integer",
        "render_w": 960,
        "render_h": 540,
    },
}

VALID_MANGOHUD_LEVELS = ("off", "fps", "full")
VALID_TDP_BIASES = ("performance", "balanced", "eco")


@dataclass
class GameProfile:
    game_id: str
    fps_limit: int = 60
    upscaler: str = "fsr-quality"
    proton_version: str = "GE-Proton9-25"
    waydroid_profile: str = "Gamepad (xtmapper)"
    mangohud_level: str = "off"
    tdp_bias: str = "balanced"
    custom_args: str = ""

    def normalized(self) -> "GameProfile":
        upscaler = self.upscaler if self.upscaler in UPSCALER_SPECS else "fsr-quality"
        mh = self.mangohud_level if self.mangohud_level in VALID_MANGOHUD_LEVELS else "off"
        tdp = self.tdp_bias if self.tdp_bias in VALID_TDP_BIASES else "balanced"
        fps = int(self.fps_limit) if int(self.fps_limit) in (0, 30, 40, 60, 90, 120) else 60
        return GameProfile(
            game_id=self.game_id,
            fps_limit=fps,
            upscaler=upscaler,
            proton_version=self.proton_version.strip() or "GE-Proton9-25",
            waydroid_profile=self.waydroid_profile.strip() or "Gamepad (xtmapper)",
            mangohud_level=mh,
            tdp_bias=tdp,
            custom_args=self.custom_args.strip(),
        )

    def to_dict(self) -> dict[str, object]:
        d = asdict(self.normalized())
        d["upscaler_label"] = UPSCALER_SPECS[str(d["upscaler"])]["label"]
        return d


class GameProfileStore:
    """JSON-backed per-game profile manager stored in `~/.config/vortexos/game-profiles.json`."""

    def __init__(self, store_path: Path | None = None) -> None:
        self.store_path = store_path or (Path.home() / ".config" / "vortexos" / "game-profiles.json")
        self._profiles: dict[str, GameProfile] = {}
        self._load()

    def _load(self) -> None:
        if not self.store_path.is_file():
            return
        try:
            raw = json.loads(self.store_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                for gid, payload in raw.items():
                    if isinstance(payload, dict):
                        payload.pop("upscaler_label", None)
                        payload["game_id"] = gid
                        self._profiles[gid] = GameProfile(**payload).normalized()
        except (OSError, json.JSONDecodeError, TypeError):
            self._profiles = {}

    def _save(self) -> None:
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        serial = {gid: asdict(prof.normalized()) for gid, prof in self._profiles.items()}
        self.store_path.write_text(json.dumps(serial, indent=2) + "\n", encoding="utf-8")

    def has_custom(self, game_id: str) -> bool:
        return game_id in self._profiles

    def get(self, game_id: str, *, fallback: GameProfile | None = None) -> GameProfile:
        if game_id in self._profiles:
            return self._profiles[game_id]
        if fallback is not None:
            return fallback
        return GameProfile(game_id=game_id)

    def update(self, game_id: str, **changes: object) -> GameProfile:
        cur = asdict(self.get(game_id))
        cur.update(changes)
        cur["game_id"] = game_id
        prof = GameProfile(**cur).normalized()
        self._profiles[game_id] = prof
        self._save()
        return prof

    def reset(self, game_id: str) -> None:
        if game_id in self._profiles:
            del self._profiles[game_id]
            self._save()
