"""VortexOS 3-Mode Engine (gaming, normal, energysave).

Coordinates tuned profiles, sched_ext (scx_lavd), display/backlight policy,
Waydroid background container lifecycle, and power-aware boot selection.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Callable

from .config import load_config

VALID_MODES = ("gaming", "normal", "energysave")

MODE_SPECS: dict[str, dict[str, str | int | bool]] = {
    "gaming": {
        "tuned_profile": "vortex-gaming",
        "scx_scheduler": "lavd",
        "scx_mode": "gaming",
        "target_session": "vortex-gaming.desktop",
        "refresh_cap_hz": 0,
        "fps_cap": 0,
        "stop_waydroid_idle": False,
        "brightness_cap_pct": 100,
    },
    "normal": {
        "tuned_profile": "vortex-normal",
        "scx_scheduler": "lavd",
        "scx_mode": "auto",
        "target_session": "plasma.desktop",
        "refresh_cap_hz": 0,
        "fps_cap": 0,
        "stop_waydroid_idle": False,
        "brightness_cap_pct": 100,
    },
    "energysave": {
        "tuned_profile": "vortex-energysave",
        "scx_scheduler": "lavd",
        "scx_mode": "powersave",
        "target_session": "plasma.desktop",
        "refresh_cap_hz": 60,
        "fps_cap": 40,
        "stop_waydroid_idle": True,
        "brightness_cap_pct": 55,
    },
}


@dataclass
class PowerState:
    on_ac: bool
    has_battery: bool
    battery_percent: int | None = None
    battery_status: str = "Unknown"


@dataclass
class ModeTransitionResult:
    mode: str
    tuned_profile: str
    scx_mode: str
    target_session: str
    commands_run: list[list[str]] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    power: PowerState | None = None
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return asdict(self)


def read_power_state(power_supply_root: Path = Path("/sys/class/power_supply")) -> PowerState:
    """Inspect Linux /sys/class/power_supply to determine AC and battery state."""
    if not power_supply_root.exists():
        # Desktop or non-Linux preview fallback
        return PowerState(on_ac=True, has_battery=False, battery_percent=None, battery_status="AC")

    ac_online: bool | None = None
    has_battery = False
    battery_pct: int | None = None
    battery_status = "Unknown"

    for entry in sorted(power_supply_root.iterdir()):
        type_file = entry / "type"
        if not type_file.is_file():
            continue
        supply_type = type_file.read_text(encoding="utf-8", errors="ignore").strip()

        if supply_type in ("Mains", "USB", "USB_PD"):
            online_file = entry / "online"
            if online_file.is_file():
                val = online_file.read_text(encoding="utf-8", errors="ignore").strip()
                if val == "1":
                    ac_online = True
                elif ac_online is None:
                    ac_online = False
        elif supply_type == "Battery":
            has_battery = True
            cap_file = entry / "capacity"
            status_file = entry / "status"
            if cap_file.is_file():
                raw = cap_file.read_text(encoding="utf-8", errors="ignore").strip()
                if raw.isdigit():
                    battery_pct = int(raw)
            if status_file.is_file():
                battery_status = status_file.read_text(encoding="utf-8", errors="ignore").strip()

    if ac_online is None:
        # Infer from battery status if Mains sysfs node is absent
        if has_battery and battery_status.lower() == "discharging":
            ac_online = False
        else:
            ac_online = True

    return PowerState(
        on_ac=ac_online,
        has_battery=has_battery,
        battery_percent=battery_pct,
        battery_status=battery_status,
    )


def choose_boot_mode(
    power: PowerState,
    config: dict | None = None,
    gpu_topology: str | None = None,
) -> str:
    """Resolve initial boot mode according to VortexOS power-aware boot policy.

    VirtualBox/QEMU virtual GPUs default to 'normal' (KDE Plasma) on auto boot because
    bare-metal DRM gamescope requires hardware Vulkan display leasing.
    """
    if gpu_topology in ("vm-virtual", "generic"):
        return "normal"
    cfg = config or load_config()
    modes_cfg = cfg.get("modes", {})
    policy = modes_cfg.get("boot_policy", "power-aware")
    if policy == "power-aware":
        if power.on_ac or not power.has_battery:
            return str(modes_cfg.get("ac_default_mode", "gaming"))
        return str(modes_cfg.get("battery_default_mode", "energysave"))
    if policy in VALID_MODES:
        return policy
    return "gaming"


def _read_gpu_topology(gpu_profile_path: Path = Path("/run/vortexos/gpu-profile.json")) -> str | None:
    if not gpu_profile_path.is_file():
        return None
    try:
        data = json.loads(gpu_profile_path.read_text(encoding="utf-8"))
        topo = str(data.get("topology", "")).strip()
        return topo or None
    except (OSError, json.JSONDecodeError):
        return None


class ModeController:
    """Applies VortexOS operating modes across tuned, scx_loader, Waydroid, and sessions."""

    def __init__(
        self,
        state_path: Path = Path("/run/vortexos/mode.json"),
        sddm_state_path: Path = Path("/etc/sddm.conf.d/30-vortexos-session.conf"),
        plasmalogin_state_path: Path | None = None,
        power_root: Path = Path("/sys/class/power_supply"),
        runner: Callable[[list[str]], tuple[int, str]] | None = None,
        which: Callable[[str], str | None] = shutil.which,
        dry_run: bool = False,
        config: dict | None = None,
    ) -> None:
        self.state_path = state_path
        self.sddm_state_path = sddm_state_path
        if plasmalogin_state_path is not None:
            self.plasmalogin_state_path: Path | None = plasmalogin_state_path
        elif sddm_state_path == Path("/etc/sddm.conf.d/30-vortexos-session.conf"):
            self.plasmalogin_state_path = Path("/etc/plasmalogin.conf.d/30-vortexos-session.conf")
        else:
            self.plasmalogin_state_path = None
        self.power_root = power_root
        self.dry_run = dry_run
        self.which = which
        self.config = config or load_config()
        self._runner = runner or self._default_runner

    @staticmethod
    def _default_runner(cmd: list[str]) -> tuple[int, str]:
        try:
            proc = subprocess.run(
                cmd,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=8,
                check=False,
            )
            output = (proc.stdout + "\n" + proc.stderr).strip()
            return proc.returncode, output
        except subprocess.TimeoutExpired:
            return 124, f"Command timed out after 8s: {' '.join(cmd)}"
        except OSError as exc:
            return 127, str(exc)

    def _exec(
        self,
        cmd: list[str],
        commands_run: list[list[str]],
        warnings: list[str],
        require_binary: bool = True,
    ) -> bool:
        if require_binary and not self.dry_run and not self.which(cmd[0]):
            warnings.append(f"Skipped '{cmd[0]}': binary not installed")
            return False
        commands_run.append(cmd)
        if self.dry_run:
            return True
        rc, output = self._runner(cmd)
        if rc != 0:
            warnings.append(f"Command {' '.join(cmd)} exited {rc}: {output}")
            return False
        return True

    def current_state(self) -> dict:
        if self.state_path.is_file():
            try:
                return json.loads(self.state_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                pass
        power = read_power_state(self.power_root)
        return {
            "mode": choose_boot_mode(power, self.config),
            "power": asdict(power),
        }

    def apply_mode(
        self,
        mode: str,
        switch_session: bool = False,
        manual_override: bool = True,
    ) -> ModeTransitionResult:
        if mode == "auto":
            power = read_power_state(self.power_root)
            mode = choose_boot_mode(power, self.config, gpu_topology=_read_gpu_topology())
        else:
            power = read_power_state(self.power_root)

        if mode not in VALID_MODES:
            raise ValueError(f"Unsupported VortexOS mode '{mode}'. Choose from: {', '.join(VALID_MODES)}")

        spec = MODE_SPECS[mode]
        commands_run: list[list[str]] = []
        warnings: list[str] = []

        # 1. Apply tuned kernel/hardware power profile
        self._exec(
            ["tuned-adm", "profile", str(spec["tuned_profile"])],
            commands_run,
            warnings,
        )

        # 2. Configure sched_ext BPF CPU scheduler (scx_lavd via scxctl)
        # Try switching an active scheduler first; if none is running yet, fall back to `scxctl start`.
        switched = self._exec(
            ["scxctl", "switch", "-s", str(spec["scx_scheduler"]), "-m", str(spec["scx_mode"])],
            commands_run,
            warnings,
        )
        if not switched and (self.dry_run or self.which("scxctl")):
            self._exec(
                ["scxctl", "start", "-s", str(spec["scx_scheduler"]), "-m", str(spec["scx_mode"])],
                commands_run,
                warnings,
            )

        # 3. Energy Save specific power savings (freeze idle Waydroid + absolute cap backlight, never subtract to 0%)
        if mode == "energysave":
            if self.config.get("modes", {}).get("freeze_waydroid_in_energysave", True):
                self._exec(["waydroid", "session", "stop"], commands_run, warnings)
            self._exec(
                ["brightnessctl", "--min-value=20", "set", f"{spec['brightness_cap_pct']}%"],
                commands_run,
                warnings,
            )

        # 3b. Suspend Axis voice cloning daemon during Gaming & Energy Save so games get 100% CPU/RAM
        # Always pass --no-block so boot-time mode selection never deadlocks systemd's transaction queue.
        if mode in ("gaming", "energysave"):
            self._exec(["systemctl", "stop", "--no-block", "vortex-axis-voice.service"], commands_run, warnings)
        else:
            self._exec(["systemctl", "start", "--no-block", "vortex-axis-voice.service"], commands_run, warnings)

        # 4. Persist next session preference for BOTH Plasma Login Manager (Fedora 44/45) & SDDM
        target_session = str(spec["target_session"])
        if not self.dry_run:
            dropin_body = f"# Auto-managed by vortex-mode ({mode})\n[Autologin]\nSession={target_session}\n"
            for dm_path in (self.sddm_state_path, self.plasmalogin_state_path):
                if dm_path is None:
                    continue
                try:
                    dm_path.parent.mkdir(parents=True, exist_ok=True)
                    dm_path.write_text(dropin_body, encoding="utf-8")
                except OSError as exc:
                    warnings.append(f"Could not write display-manager drop-in {dm_path}: {exc}")

        result = ModeTransitionResult(
            mode=mode,
            tuned_profile=str(spec["tuned_profile"]),
            scx_mode=str(spec["scx_mode"]),
            target_session=target_session,
            commands_run=commands_run,
            warnings=warnings,
            power=power,
        )

        if not self.dry_run:
            try:
                self.state_path.parent.mkdir(parents=True, exist_ok=True)
                payload = result.to_dict()
                payload["manual_override"] = manual_override
                self.state_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
            except OSError as exc:
                warnings.append(f"Could not write mode state {self.state_path}: {exc}")

        # 5. Optional display session switch (Gaming Mode gamescope <-> Normal KDE Plasma)
        if switch_session:
            self._exec(
                ["systemctl", "restart", "display-manager.service"],
                commands_run,
                warnings,
            )

        return result
