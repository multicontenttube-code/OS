"""System bridge connecting the VortexOS Qt6/QML Launcher to vortex_core daemons."""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

_REPO_CORE = Path(__file__).resolve().parents[2] / "system_files" / "usr" / "lib" / "vortexos"
for _candidate in (Path("/usr/lib/vortexos"), _REPO_CORE):
    if _candidate.is_dir() and str(_candidate) not in sys.path:
        sys.path.insert(0, str(_candidate))

from vortex_core.axis import (  # noqa: E402
    FREE_TIER_GEMINI_MODELS,
    AxisBrain,
    AxisConfigStore,
    SecuritySentinel,
    enroll_voice_samples,
    fetch_gemini_models,
    normalize_vector,
    parse_wake_utterance,
    verify_face_template,
    verify_voiceprint,
)
from vortex_core.gpu import GpuDevice, GpuProfile, build_gpu_profile, discover_gpus, switch_intel_driver  # noqa: E402
from vortex_core.mode import ModeController, PowerState, read_power_state  # noqa: E402
from vortex_core.peripherals import (  # noqa: E402
    list_audio_sinks,
    list_bluetooth_devices,
    set_default_audio_sink,
    set_master_volume,
    toggle_bluetooth_device,
)
from vortex_core.profiles import UPSCALER_SPECS, GameProfile, GameProfileStore  # noqa: E402
from vortex_core.runners import (  # noqa: E402
    build_android_launch,
    build_linux_launch,
    build_windows_launch,
    configure_boot_menu,
    parse_efi_boot_entries,
    reboot_to_os,
    reboot_to_windows,
)
from vortex_core.updates import (  # noqa: E402
    check_atomic_updates,
    list_deployments,
    pin_deployment,
    trigger_rollback,
)
from .library import GameEntry  # noqa: E402

# Claude VortexOS Console Design Tokens per operating mode
MODE_UI_PRESETS: dict[str, dict[str, str | int]] = {
    "gaming": {
        "accent": "#7B6CFF",
        "power_w": "28 W",
        "temp_c": "74 °C",
        "gpu_clk": "1.30 GHz",
        "default_fps": 60,
        "session_desc": "Gamescope session · scx_lavd performance",
    },
    "normal": {
        "accent": "#4FA8FF",
        "power_w": "15 W",
        "temp_c": "58 °C",
        "gpu_clk": "0.90 GHz",
        "default_fps": 0,
        "session_desc": "KDE Plasma desktop session · balanced",
    },
    "energysave": {
        "accent": "#3FCFA0",
        "power_w": "8 W",
        "temp_c": "46 °C",
        "gpu_clk": "0.45 GHz",
        "default_fps": 30,
        "session_desc": "Gamescope low power · Waydroid frozen",
    },
}


def read_memory_summary(meminfo_path: Path = Path("/proc/meminfo")) -> tuple[str, float]:
    """Read live RAM used/total from Linux /proc/meminfo (returns label and 0..1 fill ratio)."""
    if not meminfo_path.is_file():
        return "6.4 / 16.0 GB", 0.40
    vals: dict[str, int] = {}
    for line in meminfo_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        parts = line.split()
        if len(parts) >= 2 and parts[1].isdigit():
            vals[parts[0].rstrip(":")] = int(parts[1])
    total_kb = vals.get("MemTotal", 0)
    avail_kb = vals.get("MemAvailable", vals.get("MemFree", 0))
    if total_kb <= 0:
        return "6.4 / 16.0 GB", 0.40
    used_kb = max(0, total_kb - avail_kb)
    used_gb = used_kb / (1024 * 1024)
    total_gb = total_kb / (1024 * 1024)
    return f"{used_gb:.1f} / {total_gb:.1f} GB", min(1.0, used_kb / total_kb)


def read_battery_runtime(power_supply_root: Path = Path("/sys/class/power_supply")) -> tuple[str, str]:
    """Compute live battery draw in Watts and estimated time remaining from Linux sysfs."""
    if not power_supply_root.is_dir():
        return "7.8 W", "6h 42m remaining"
    for entry in sorted(power_supply_root.iterdir()):
        tfile = entry / "type"
        if not tfile.is_file() or tfile.read_text(encoding="utf-8", errors="ignore").strip() != "Battery":
            continue
        p_now = entry / "power_now"
        e_now = entry / "energy_now"
        if p_now.is_file():
            raw_p = p_now.read_text(encoding="utf-8", errors="ignore").strip()
            if raw_p.isdigit() and int(raw_p) > 0:
                watts = int(raw_p) / 1_000_000.0
                watt_str = f"{watts:.1f} W"
                if e_now.is_file():
                    raw_e = e_now.read_text(encoding="utf-8", errors="ignore").strip()
                    if raw_e.isdigit() and int(raw_e) > 0:
                        hours = int(raw_e) / int(raw_p)
                        h = int(hours)
                        m = int((hours - h) * 60)
                        return watt_str, f"{h}h {m:02d}m remaining"
                return watt_str, "Estimating runtime..."
    return "7.8 W", "6h 42m remaining"


def _read_live_linux_telemetry(fallback: dict[str, str | int]) -> tuple[str, str, str]:
    """Read real GPU temp / clock / battery watts on Linux sysfs when available; fall back to mode profile."""
    power_w, _ = read_battery_runtime()
    if power_w == "7.8 W":
        power_w = str(fallback["power_w"])
    temp_c = str(fallback["temp_c"])
    gpu_clk = str(fallback["gpu_clk"])

    hwmon_root = Path("/sys/class/hwmon")
    if hwmon_root.is_dir():
        for entry in sorted(hwmon_root.iterdir()):
            t_in = entry / "temp1_input"
            if t_in.is_file():
                raw = t_in.read_text(encoding="utf-8", errors="ignore").strip()
                if raw.isdigit() and int(raw) > 1000:
                    temp_c = f"{int(raw) // 1000} °C"
                    break

    intel_clk = Path("/sys/class/drm/card0/gt_cur_freq_mhz")
    if intel_clk.is_file():
        raw = intel_clk.read_text(encoding="utf-8", errors="ignore").strip()
        if raw.isdigit() and int(raw) > 0:
            gpu_clk = f"{int(raw) / 1000:.2f} GHz"

    return power_w, temp_c, gpu_clk


class SystemBridge:
    """Facade for OS mode switching, live telemetry, GPU probing, Intel driver toggles, and game launching."""

    def __init__(self, preview_mode: bool = False) -> None:
        self.preview_mode = preview_mode or (platform.system() != "Linux")
        self.active_mode: str = "gaming"
        self.fsr_enabled: bool = True
        self.fps_limit: int = 60
        self.mangohud_enabled: bool = False
        self.waydroid_running: bool = True
        self.active_intel_driver: str = "i915"
        self.queued_intel_driver: str = "i915"
        self.upscaler: str = "fsr-quality"
        self.mangohud_level: str = "off"
        self.boot_menu_policy: str = self._load_boot_menu_policy()
        self.profiles = GameProfileStore()
        self.is_locked: bool = False
        self.axis_config_store = AxisConfigStore()
        self.axis_sentinel = SecuritySentinel()
        self.axis_brain = AxisBrain(config_store=self.axis_config_store)
        self.axis_models: list[dict[str, str]] = list(FREE_TIER_GEMINI_MODELS)
        self._voice_enroll_samples: list[list[float]] = []
        self.axis_state: dict[str, object] = {
            "mode": "sleeping",
            "status": "PAUSED (DESKTOP+LOCK ONLY)",
            "heard": "",
            "reply": "Standing by in Desktop & Lock Screen background.",
            "callout": "",
            "guiding": False,
            "summoned": False,
            "auto_hide": True,
            "bg_running": False,
            "security_alert": False,
            "lock_alert": "",
        }
        self._audio_sinks = list_audio_sinks(preview_mode=self.preview_mode)
        self._bt_devices = list_bluetooth_devices(preview_mode=self.preview_mode)
        self._deployments = list_deployments(preview_mode=self.preview_mode)
        self.master_volume: int = self._audio_sinks[0].volume_pct if self._audio_sinks else 75
        self._gpu_profile: GpuProfile = self._load_gpu_profile()
        self._power: PowerState = self._load_power_state()
        self._efi_entries_cache: list[dict[str, str]] | None = None

    def _load_gpu_profile(self) -> GpuProfile:
        cached = Path("/run/vortexos/gpu-profile.json")
        if not self.preview_mode and cached.is_file():
            try:
                data = json.loads(cached.read_text(encoding="utf-8"))
                primary = GpuDevice(**data["primary_gpu"]) if data.get("primary_gpu") else None
                secondary = GpuDevice(**data["secondary_gpu"]) if data.get("secondary_gpu") else None
                devices = [GpuDevice(**d) for d in data.get("devices", [])]
                profile = GpuProfile(
                    topology=data.get("topology", "generic"),
                    primary_gpu=primary,
                    secondary_gpu=secondary,
                    devices=devices,
                    waydroid_gpu_mode=data.get("waydroid_gpu_mode", "hardware"),
                    waydroid_render_node=data.get("waydroid_render_node"),
                    recommend_fsr=bool(data.get("recommend_fsr", False)),
                    intel_driver_switchable=bool(data.get("intel_driver_switchable", False)),
                    active_intel_driver=data.get("active_intel_driver"),
                    intel_pci_device_id=data.get("intel_pci_device_id"),
                    env=data.get("env", {}),
                    notes=data.get("notes", []),
                )
                if profile.active_intel_driver:
                    self.active_intel_driver = profile.active_intel_driver
                    self.queued_intel_driver = profile.active_intel_driver
                return profile
            except (OSError, json.JSONDecodeError, TypeError):
                pass

        if not self.preview_mode:
            probed = build_gpu_profile(discover_gpus())
            if probed.active_intel_driver:
                self.active_intel_driver = probed.active_intel_driver
                self.queued_intel_driver = probed.active_intel_driver
            return probed

        demo_gpu = GpuDevice(
            card="card0",
            vendor_id="0x8086",
            device_id="0x46a8",
            vendor="intel",
            driver="i915",
            name="Intel Iris Xe 80 EU",
            render_node="/dev/dri/renderD128",
            is_integrated=True,
            is_intel_gen12=True,
        )
        return build_gpu_profile([demo_gpu])

    def _load_power_state(self) -> PowerState:
        if self.preview_mode:
            return PowerState(on_ac=True, has_battery=True, battery_percent=64, battery_status="Discharging")
        return read_power_state()

    @property
    def mode_preset(self) -> dict[str, str | int]:
        return MODE_UI_PRESETS.get(self.active_mode, MODE_UI_PRESETS["gaming"])

    @property
    def accent_color(self) -> str:
        return str(self.mode_preset["accent"])

    @property
    def session_summary(self) -> str:
        return str(self.mode_preset["session_desc"])

    @property
    def telemetry(self) -> tuple[str, str, str]:
        if self.preview_mode:
            return (
                str(self.mode_preset["power_w"]),
                str(self.mode_preset["temp_c"]),
                str(self.mode_preset["gpu_clk"]),
            )
        return _read_live_linux_telemetry(self.mode_preset)

    @property
    def ram_summary(self) -> str:
        if self.preview_mode:
            return "6.4 / 16.0 GB"
        return read_memory_summary()[0]

    @property
    def battery_eta(self) -> str:
        if self.preview_mode:
            return "6h 42m remaining"
        return read_battery_runtime()[1]

    @property
    def gpu_summary(self) -> str:
        name = self._gpu_profile.primary_gpu.name if self._gpu_profile.primary_gpu else "Auto GPU"
        if self._gpu_profile.intel_driver_switchable:
            suffix = (
                f" ({self.queued_intel_driver} after reboot)"
                if self.queued_intel_driver != self.active_intel_driver
                else ""
            )
            return f"{name} · {self.active_intel_driver}{suffix}"
        return name

    @property
    def waydroid_gpu_badge(self) -> str:
        mode = self._gpu_profile.waydroid_gpu_mode
        if mode in ("hardware", "hardware-igpu"):
            return "Waydroid 3D · Hardware"
        return "Waydroid 3D · Safe Fallback"

    @property
    def intel_switchable(self) -> bool:
        return self._gpu_profile.intel_driver_switchable

    @property
    def power_label(self) -> str:
        if self.preview_mode:
            return "Battery 64%" if self.active_mode == "energysave" else "AC power"
        if not self._power.on_ac and self._power.battery_percent is not None:
            return f"Battery {self._power.battery_percent}%"
        return "AC power"

    def set_mode(self, mode: str, switch_session: bool = False) -> str:
        if mode not in ("gaming", "normal", "energysave"):
            return f"Invalid mode: {mode}"
        self.active_mode = mode
        preset = MODE_UI_PRESETS[mode]
        self.fps_limit = int(preset["default_fps"])
        if mode != "normal":
            self.fsr_enabled = True
        if mode == "energysave":
            self.waydroid_running = False
        # Axis background daemon runs ONLY in Desktop Mode ("normal") AND Lock Screen (when guard is ON)
        self._sync_axis_scope()

        if self.preview_mode:
            return f"Mode -> {mode.upper()} ({preset['session_desc']})"

        controller = ModeController()
        res = controller.apply_mode(mode, switch_session=switch_session)
        return f"Mode -> {res.mode.upper()} (tuned={res.tuned_profile}, scx_lavd={res.scx_mode})"

    def set_intel_driver(self, target: str) -> str:
        if target not in ("i915", "xe"):
            return f"Invalid Intel driver: {target}"
        self.queued_intel_driver = target
        if self.preview_mode:
            if target == self.active_intel_driver:
                return f"Intel Iris Xe set to stable '{target}' driver."
            return f"Experimental '{target}' driver queued via force_probe — applies after reboot (i915 recovery kept)."
        if not self._gpu_profile.intel_pci_device_id:
            return "No switchable Intel Gen12 GPU detected."
        rc, output, _ = switch_intel_driver(target, self._gpu_profile.intel_pci_device_id)
        if rc == 0:
            return f"Intel driver queued -> '{target}'. Reboot to activate."
        return f"Driver switch failed: {output}"

    def toggle_waydroid(self) -> str:
        self.waydroid_running = not self.waydroid_running
        action = "start" if self.waydroid_running else "stop"
        if self.preview_mode:
            return "Waydroid Android container running." if self.waydroid_running else "Waydroid container frozen (0 W idle)."
        if not shutil.which("waydroid"):
            return "Waydroid is not installed yet."
        if action == "stop":
            subprocess.Popen(["waydroid", "session", "stop"])
            return "Waydroid container frozen to save RAM & battery."
        subprocess.Popen(["waydroid", "session", "start"])
        return "Waydroid Android container starting..."

    def trigger_android_setup(self) -> str:
        if self.preview_mode:
            return "Guided setup queued: Waydroid GAPPS + libhoudini ARM translator + xtmapper."
        if shutil.which("vortex-android-setup"):
            subprocess.Popen(["konsole", "-e", "vortex-android-setup", "init", "auto"])
            return "Launched guided Waydroid GAPPS + ARM translation setup."
        return "vortex-android-setup script not found."

    def _probe_other_os_entries(self, efibootmgr_output: str | None = None) -> list[dict[str, str]]:
        """Auto-detect other installed OS UEFI entries (excludes VortexOS itself & hardware/PXE noise)."""
        if efibootmgr_output is not None:
            return [
                {
                    "bootnum": entry.bootnum,
                    "label": entry.label,
                    "os_family": entry.os_family,
                    "detail": f"UEFI Boot{entry.bootnum} · One-time switch",
                }
                for entry in parse_efi_boot_entries(efibootmgr_output)
            ]
        if self.preview_mode:
            return [
                {"bootnum": "0001", "label": "Windows 11", "os_family": "windows", "detail": "Windows Boot Manager · Boot0001"},
                {"bootnum": "0002", "label": "Ubuntu 24.04 LTS", "os_family": "linux", "detail": "GRUB / Linux · Boot0002"},
                {"bootnum": "0004", "label": "macOS (OpenCore)", "os_family": "macos", "detail": "Apple / OpenCore EFI · Boot0004"},
            ]
        if self._efi_entries_cache is not None:
            return list(self._efi_entries_cache)
        detected: list[dict[str, str]] = []
        if shutil.which("efibootmgr"):
            try:
                probe = subprocess.run(
                    ["efibootmgr", "-v"],
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    timeout=3,
                    check=False,
                )
                if probe.returncode == 0:
                    detected = self._probe_other_os_entries(probe.stdout)
            except (OSError, subprocess.TimeoutExpired):
                pass
        self._efi_entries_cache = detected
        return list(detected)

    @property
    def has_other_os(self) -> bool:
        """True only if at least one non-VortexOS operating system is detected in UEFI."""
        return len(self._probe_other_os_entries()) > 0

    @property
    def boot_entries(self) -> list[dict[str, str]]:
        """Return detected secondary OS entries plus UEFI Firmware Setup fallback."""
        items = self._probe_other_os_entries()
        items.append(
            {
                "bootnum": "firmware",
                "label": "UEFI Boot Menu",
                "os_family": "firmware",
                "detail": "Motherboard firmware selector",
            }
        )
        return items

    def _boot_policy_path(self) -> Path:
        return Path.home() / ".config" / "vortexos" / "boot-policy.json"

    def _load_boot_menu_policy(self) -> str:
        path = self._boot_policy_path()
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                val = str(data.get("menu_policy", "auto"))
                if val in ("auto", "show", "hide"):
                    return val
            except (OSError, json.JSONDecodeError):
                pass
        return "auto"

    def set_boot_menu_policy(self, policy: str) -> str:
        if policy not in ("auto", "show", "hide"):
            return f"Invalid boot menu policy: {policy}"
        self.boot_menu_policy = policy
        try:
            p = self._boot_policy_path()
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps({"menu_policy": policy}, indent=2) + "\n", encoding="utf-8")
        except OSError:
            pass
        if self.preview_mode:
            labels = {
                "auto": "Auto (5s OS picker on dual-boot, auto-hidden on single-boot)",
                "show": "Always show 5s startup OS picker & rollback menu",
                "hide": "Fast boot — skip startup menu (use Switch OS on Lock Screen)",
            }
            return f"Startup Boot Menu -> {labels[policy]}"
        if shutil.which("pkexec") and shutil.which("vortex-boot-menu"):
            proc = subprocess.run(
                ["pkexec", "/usr/bin/vortex-boot-menu", "apply", policy],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode == 0:
                return proc.stdout.strip() or f"Boot menu policy set to '{policy}'."
            return proc.stderr.strip() or f"Failed to update GRUB boot menu ({proc.returncode})."
        _, msg, _ = configure_boot_menu(policy)
        return msg

    def trigger_power_off(self) -> str:
        if self.preview_mode:
            return "Powering off VortexOS (preview)."
        subprocess.Popen(["systemctl", "poweroff"])
        return "Shutting down VortexOS..."

    def trigger_switch_os(self, bootnum: str = "", label: str = "") -> str:
        target = bootnum.strip()
        shown = label.strip() or (f"Boot{target}" if target else "selected OS")
        if self.preview_mode:
            if target.lower() == "firmware":
                return "Scheduled reboot into UEFI Boot Menu (preview)."
            return f"Scheduled one-time BootNext -> {shown} (VortexOS stays default)."
        _, msg = reboot_to_os(target or None, label=shown, dry_run=False)
        return msg

    def trigger_reboot_windows(self) -> str:
        if self.preview_mode:
            return "Scheduled one-time UEFI BootNext -> Windows Boot Manager (preview)."
        _, msg = reboot_to_windows(dry_run=False)
        return msg

    # ---- Feature #1: Per-Game Performance Profiles & Universal Vulkan Upscaler ----
    def get_game_profile(self, game_id: str) -> GameProfile:
        fallback = GameProfile(
            game_id=game_id,
            fps_limit=self.fps_limit,
            upscaler=self.upscaler if self.fsr_enabled else "native",
            mangohud_level=self.mangohud_level if self.mangohud_level != "off" else ("fps" if self.mangohud_enabled else "off"),
        )
        return self.profiles.get(game_id, fallback=fallback)

    def update_game_profile(self, game_id: str, **changes: object) -> tuple[GameProfile, str]:
        prof = self.profiles.update(game_id, **changes)
        ups_label = UPSCALER_SPECS[prof.upscaler]["label"]
        fps_lbl = "Uncapped" if prof.fps_limit == 0 else f"{prof.fps_limit} FPS"
        return prof, f"Saved profile -> {fps_lbl} · {ups_label} · {prof.tdp_bias.title()}"

    def reset_game_profile(self, game_id: str) -> str:
        self.profiles.reset(game_id)
        return "Reset game to global VortexOS defaults."

    # ---- Feature #5: Instant Audio & Bluetooth Switcher ----
    @property
    def audio_sinks(self) -> list[dict[str, object]]:
        return [s.to_dict() for s in self._audio_sinks]

    @property
    def bluetooth_devices(self) -> list[dict[str, object]]:
        return [d.to_dict() for d in self._bt_devices]

    def select_audio_sink(self, sink_id: str) -> str:
        _, msg = set_default_audio_sink(sink_id, preview_mode=self.preview_mode)
        for s in self._audio_sinks:
            s.is_default = (s.id == str(sink_id))
        chosen = next((s.name for s in self._audio_sinks if s.is_default), f"Sink #{sink_id}")
        return f"Audio Output -> {chosen}" if self.preview_mode else msg

    def change_volume(self, percent: int) -> str:
        self.master_volume = max(0, min(100, int(percent)))
        _, msg = set_master_volume(self.master_volume, preview_mode=self.preview_mode)
        return msg

    def toggle_bluetooth(self, mac: str) -> str:
        target = next((d for d in self._bt_devices if d.mac.upper() == mac.upper()), None)
        want_connect = not target.connected if target else True
        _, msg = toggle_bluetooth_device(mac, want_connect, preview_mode=self.preview_mode)
        if target:
            target.connected = want_connect
            return f"{target.name} -> {'Connected' if want_connect else 'Disconnected'}"
        return msg

    # ---- Feature #6b: Visual Atomic bootc Rollback Manager ----
    @property
    def bootc_deployments(self) -> list[dict[str, object]]:
        return [d.to_dict() for d in self._deployments]

    def toggle_pin_deployment(self, index: int) -> str:
        dep = next((d for d in self._deployments if d.index == index), None)
        unpin = bool(dep and dep.is_pinned)
        _, msg = pin_deployment(index, unpin=unpin, preview_mode=self.preview_mode)
        if dep:
            dep.is_pinned = not unpin
        return msg

    def rollback_deployment(self) -> str:
        _, msg = trigger_rollback(preview_mode=self.preview_mode)
        return msg

    def check_updates(self) -> str:
        _, msg = check_atomic_updates(preview_mode=self.preview_mode)
        return msg

    def _axis_scope_allowed(self) -> bool:
        if self.is_locked:
            cfg = self.axis_config_store.config
            # Stealth Lock Screen Guard: never active or visible on first-boot Lock Screen before Axis is configured!
            return bool(cfg.lock_screen_guard and cfg.is_configured)
        return self.active_mode == "normal"

    def _sync_axis_scope(self) -> None:
        allowed = self._axis_scope_allowed()
        auto_hide = bool(self.axis_state.get("auto_hide", True))
        if not allowed:
            self.axis_state = {
                **self.axis_state,
                "mode": "sleeping",
                "guiding": False,
                "summoned": False,
                "bg_running": False,
                "security_alert": False,
                "status": "PAUSED (DESKTOP+LOCK ONLY)",
            }
            return
        self.axis_state = {
            **self.axis_state,
            "mode": "sleeping",
            "guiding": False,
            "summoned": False if (auto_hide or self.is_locked) else True,
            "bg_running": True,
            "security_alert": False,
            "status": "LOCK GUARD · ACTIVE" if self.is_locked else "BG STANDBY · SAY AXIS",
        }

    def set_lock_state(self, locked: bool) -> None:
        self.is_locked = bool(locked)
        if self.is_locked:
            self.axis_state = {**self.axis_state, "lock_alert": ""}
        self._sync_axis_scope()

    def axis_config_public(self) -> dict[str, object]:
        return {
            **self.axis_config_store.config.public_dict(),
            "security": self.axis_sentinel.summary(),
        }

    def save_axis_api_config(self, api_key: str, model: str) -> str:
        cfg = self.axis_config_store.config
        cfg.api_key = api_key.strip()
        if model.strip():
            cfg.model = model.strip()
        self.axis_config_store.save()
        return f"Axis Brain -> {cfg.model} ({'Google AI Studio Key Saved' if cfg.has_api_key else 'Offline Guide'})"

    def fetch_axis_gemini_models(self, api_key: str) -> tuple[list[dict[str, str]], str]:
        key = api_key.strip() or self.axis_config_store.config.api_key
        models, msg = fetch_gemini_models(key)
        self.axis_models = models
        if key:
            self.axis_config_store.config.api_key = key
            if models:
                self.axis_config_store.config.model = models[0]["id"]
            self.axis_config_store.save()
        return models, msg

    def enroll_axis_voice_sample(self, sample: list[float] | None = None) -> str:
        vec = sample if sample else normalize_vector([0.42, 0.68, 0.91, 0.85, 0.64, 0.51, 0.39, 0.32, 0.27, 0.21, 0.17, 0.14, 0.11, 0.08, 0.06, 0.05])
        self._voice_enroll_samples = (self._voice_enroll_samples[-2:] + [vec])
        cfg = self.axis_config_store.config
        cfg.voice_profile = enroll_voice_samples(self._voice_enroll_samples)
        cfg.voice_samples_count = len(self._voice_enroll_samples)
        cfg.auth_mode = "voice_or_face" if cfg.face_enrolled else "voice_only"
        self.axis_config_store.save()
        return f"Owner Voiceprint enrolled ({cfg.voice_samples_count}/3 calibration samples)."

    def enroll_axis_face(self, template: list[float] | None = None) -> str:
        vec = template if template else normalize_vector([max(0.05, 1.0 - (((i % 8) - 3.5) ** 2 + ((i // 8) - 3.5) ** 2) ** 0.5 * 0.19) for i in range(64)])
        cfg = self.axis_config_store.config
        cfg.face_template = normalize_vector(vec)
        cfg.auth_mode = "voice_or_face" if cfg.voice_enrolled else "face_only"
        self.axis_config_store.save()
        return "Face Scanner biometric template enrolled locally (2nd auth option ready)."

    def set_axis_auth_mode(self, mode: str) -> str:
        if mode not in ("voice_only", "face_only", "voice_or_face", "passcode_only"):
            return f"Invalid auth mode: {mode}"
        self.axis_config_store.config.auth_mode = mode
        self.axis_config_store.save()
        return f"Axis auth policy -> {mode}"

    def configure_user_account(self, full_name: str, username: str, password: str) -> tuple[bool, str]:
        from vortex_core.axis import sanitize_username

        clean_name = full_name.strip()
        clean_user = sanitize_username(username or clean_name)
        clean_pw = password.strip()
        if not clean_name:
            return False, "Please enter your Name."
        if not clean_user:
            return False, "Username must start with a letter and use lowercase letters, digits, '-' or '_'."
        if clean_pw and len(clean_pw) < 4:
            return False, "Password must be at least 4 characters (or leave blank for passwordless unlock)."
        cfg = self.axis_config_store.config
        cfg.full_name = clean_name
        cfg.username = clean_user
        cfg.set_passcode(clean_pw)
        cfg.oobe_completed = True
        self.axis_config_store.save()
        return True, f"Account ready -> {clean_name} (@{clean_user})"

    def set_axis_lock_guard(self, enabled: bool) -> str:
        self.axis_config_store.config.lock_screen_guard = bool(enabled)
        self.axis_config_store.save()
        self._sync_axis_scope()
        return f"Lock Screen Security Sentinel -> {'Enabled' if enabled else 'Disabled'}"

    def set_axis_vision(self, enabled: bool) -> str:
        self.axis_config_store.config.vision_enabled = bool(enabled)
        self.axis_config_store.save()
        return f"Axis Gemini Vision -> {'Enabled (Desktop only)' if enabled else 'Disabled'}"

    def set_axis_hands(self, enabled: bool) -> str:
        self.axis_config_store.config.hands_enabled = bool(enabled)
        self.axis_config_store.save()
        return f"Axis Hands (Wayland ydotool) -> {'Enabled (Desktop only)' if enabled else 'Disabled'}"

    def set_axis_voice_cloning(self, enabled: bool) -> str:
        self.axis_config_store.config.voice_cloning_enabled = bool(enabled)
        self.axis_config_store.save()
        return f"Axis Real-Time Sheldon Voice -> {'Enabled (Kyutai Pocket TTS)' if enabled else 'Muted'}"

    def speak_axis_reply(self, text: str) -> tuple[bool, str]:
        from vortex_core.axis import AxisVoiceCloner

        cfg = self.axis_config_store.config
        if not cfg.voice_cloning_enabled:
            return False, "Axis voice cloning is muted."
        cloner = AxisVoiceCloner(cfg.voice_server_url)
        ok, _, engine = cloner.speak(text, play=True)
        if ok:
            return True, f"Axis spoke via real-time {engine} (Sheldon voice)."
        # Local fallback: play bundled Sheldon studio greeting clip via pw-play / paplay / ffplay
        clip = Path(__file__).resolve().parent / "assets" / "voices" / "axis-sheldon-hello.mp3"
        if clip.is_file():
            for player in ("pw-play", "paplay", "ffplay"):
                if shutil.which(player):
                    cmd = [player, "-nodisp", "-autoexit", "-loglevel", "quiet", str(clip)] if player == "ffplay" else [player, str(clip)]
                    try:
                        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                        return True, "Played bundled Sheldon voice sample (start vortex-axis-voice for neural TTS)."
                    except OSError:
                        pass
        return False, f"vortex-axis-voice daemon offline ({engine})."

    def attempt_passcode_unlock(self, candidate: str) -> tuple[bool, str]:
        if self.axis_sentinel.lockout_remaining > 0:
            msg = f"Security lockout active ({self.axis_sentinel.lockout_remaining}s remaining)"
            self.axis_state = {**self.axis_state, "lock_alert": msg}
            return False, msg
        if not self.axis_config_store.config.check_passcode(candidate):
            alert = self.axis_sentinel.record_failed_attempt("passcode")
            msg = str(alert["message"])
            if self.axis_config_store.config.lock_screen_guard and self.axis_config_store.config.is_configured:
                self.axis_state = {
                    **self.axis_state,
                    "mode": "alert",
                    "status": "SECURITY ALERT",
                    "heard": f"[Security Sensor] Failed passcode #{alert['failed_attempts']}",
                    "reply": f"{msg}. Say 'Axis, face scan', 'Axis, voice unlock', or enter valid passcode.",
                    "summoned": True,
                    "security_alert": True,
                    "lock_alert": msg,
                }
            else:
                self.axis_state = {**self.axis_state, "lock_alert": msg}
            return False, msg
        briefing = self.axis_sentinel.record_verified_unlock("passcode")
        self.is_locked = False
        self.axis_state = {**self.axis_state, "lock_alert": "", "security_alert": False}
        self._sync_axis_scope()
        return True, briefing

    def verify_biometric_unlock(self, method: str, sample: list[float] | None = None, *, is_owner: bool = True) -> tuple[bool, str]:
        cfg = self.axis_config_store.config
        if method == "voice":
            if not cfg.voice_enrolled:
                return False, "Owner Voiceprint not enrolled yet (configure in OOBE)."
            vec = sample if sample is not None else (cfg.voice_profile if is_owner else [0.1] * len(cfg.voice_profile))
            ok, score = verify_voiceprint(vec, cfg.voice_profile)
        else:
            if not cfg.face_enrolled:
                return False, "Face Scanner not enrolled yet (configure in OOBE)."
            vec = sample if sample is not None else (cfg.face_template if is_owner else [float((i % 8) + (i // 8)) for i in range(len(cfg.face_template))])
            ok, score = verify_face_template(vec, cfg.face_template)
        if not ok:
            alert = self.axis_sentinel.record_failed_attempt(method, f"{method.title()} mismatch ({int(score * 100)}%)")
            msg = str(alert["message"])
            self.axis_state = {
                **self.axis_state,
                "mode": "alert",
                "status": "SECURITY ALERT",
                "reply": msg,
                "summoned": True,
                "security_alert": True,
                "lock_alert": msg,
            }
            return False, msg
        briefing = self.axis_sentinel.record_verified_unlock(method)
        self.is_locked = False
        self.axis_state = {**self.axis_state, "lock_alert": "", "security_alert": False}
        self._sync_axis_scope()
        return True, briefing or f"Owner verified via {method} ({int(score * 100)}%)."

    def summon_axis(self) -> dict[str, object]:
        if not self._axis_scope_allowed():
            self.axis_state = {
                **self.axis_state,
                "summoned": False,
                "guiding": False,
                "bg_running": False,
                "status": "PAUSED (DESKTOP+LOCK ONLY)",
            }
            return dict(self.axis_state)
        self.axis_state = {
            **self.axis_state,
            "summoned": True,
            "bg_running": True,
            "status": "LOCK GUARD · ACTIVE" if self.is_locked else ("STANDBY · DESKTOP+LOCK" if self.axis_state.get("mode") == "sleeping" else self.axis_state.get("status", "AWAKE")),
        }
        return dict(self.axis_state)

    def dismiss_axis(self, suspend_bg: bool = False) -> dict[str, object]:
        bg_ok = self._axis_scope_allowed() and (not suspend_bg)
        auto_hide = bool(self.axis_state.get("auto_hide", True))
        self.axis_state = {
            **self.axis_state,
            "mode": "sleeping",
            "guiding": False,
            "security_alert": False,
            "summoned": False if (auto_hide or self.is_locked or not bg_ok) else True,
            "bg_running": bg_ok,
            "status": ("LOCK GUARD · ACTIVE" if self.is_locked else "BG STANDBY · SAY AXIS") if bg_ok else "PAUSED (DESKTOP+LOCK ONLY)",
        }
        return dict(self.axis_state)

    def set_axis_auto_hide(self, enabled: bool) -> dict[str, object]:
        is_desktop = (self.active_mode == "normal" and not self.is_locked)
        auto_hide = bool(enabled)
        self.axis_state = {
            **self.axis_state,
            "auto_hide": auto_hide,
            "summoned": (False if auto_hide else is_desktop) if self.axis_state.get("mode") == "sleeping" else bool(self.axis_state.get("summoned")),
        }
        return dict(self.axis_state)

    def ingest_axis_speech(self, raw_text: str, *, speaker_verified: bool = True) -> dict[str, object]:
        if not self._axis_scope_allowed():
            self.axis_state = {
                **self.axis_state,
                "mode": "sleeping",
                "guiding": False,
                "summoned": False,
                "bg_running": False,
                "status": "PAUSED (DESKTOP+LOCK ONLY)",
            }
            return dict(self.axis_state)

        currently_awake = (self.axis_state.get("mode") == "listening")
        parsed = parse_wake_utterance(raw_text, currently_awake=currently_awake)
        if not parsed.triggered:
            self.axis_state = {
                **self.axis_state,
                "status": "IGNORED (NO WAKE WORD)",
                "guiding": False,
                "bg_running": True,
            }
            return dict(self.axis_state)

        cfg = self.axis_config_store.config
        if cfg.voice_enrolled and cfg.auth_mode in ("voice_only", "voice_or_face") and not speaker_verified:
            self.axis_sentinel.record_failed_attempt("voiceprint", f"Unverified voice rejected: {raw_text[:32]}")
            self.axis_state = {
                **self.axis_state,
                "mode": "alert",
                "status": "SECURITY ALERT",
                "heard": f"[Unverified Voice] {raw_text}",
                "reply": "Voiceprint mismatch — Axis is locked to the owner's voice only.",
                "guiding": False,
                "summoned": True,
                "bg_running": True,
                "security_alert": True,
            }
            return dict(self.axis_state)

        low_prompt = parsed.prompt.strip().lower()
        if low_prompt and any(low_prompt.startswith(w) for w in ("dismiss", "hide", "close", "go away", "bye", "sleep")):
            return self.dismiss_axis()

        if parsed.next_state == "awake_listening":
            self.axis_state = {
                **self.axis_state,
                "mode": "listening",
                "status": "LOCK GUARD · LISTENING" if self.is_locked else "AWAKE · LISTENING",
                "heard": f"[Wake: {parsed.wake_phrase}] Listening...",
                "reply": "Lock Screen Sentinel listening. Go ahead." if self.is_locked else "Standing by. Go ahead.",
                "callout": "",
                "guiding": False,
                "summoned": True,
                "bg_running": True,
                "security_alert": False,
            }
            return dict(self.axis_state)
        resp = self.axis_brain.handle_prompt(
            parsed.prompt,
            {"mode": self.active_mode, "locked": self.is_locked, "owner_verified": False, "offline_only": self.preview_mode},
        )
        self.axis_state = {
            **self.axis_state,
            "mode": "alert" if resp.security_alert else ("guiding" if resp.guide_target else "sleeping"),
            "status": "SECURITY ALERT" if resp.security_alert else ("GUIDING" if resp.guide_target else ("LOCK GUARD · ACTIVE" if self.is_locked else "BG STANDBY · SAY AXIS")),
            "heard": parsed.prompt,
            "reply": resp.reply,
            "callout": resp.callout,
            "open_app": resp.open_app,
            "settings_tab": resp.settings_tab,
            "guiding": bool(resp.guide_target),
            "summoned": True,
            "bg_running": True,
            "security_alert": bool(resp.security_alert),
        }
        return dict(self.axis_state)

    def clear_axis_guide(self) -> None:
        self.dismiss_axis()

    def launch_game(self, game: GameEntry) -> str:
        prof = self.get_game_profile(game.id)
        ups_label = UPSCALER_SPECS[prof.upscaler]["label"]
        fps_lbl = "Uncapped" if prof.fps_limit == 0 else f"{prof.fps_limit} FPS"
        if self.preview_mode:
            return f"Launching [{game.platform.upper()}] {game.title} ({fps_lbl} · {ups_label} · {game.runtime_badge})"

        if game.target.startswith("steam://"):
            subprocess.Popen(["steam", game.target])
            return f"Launching via Steam: {game.title}"
        if game.target.startswith("heroic://"):
            subprocess.Popen(["xdg-open", game.target])
            return f"Launching via Heroic: {game.title}"

        if game.platform == "windows":
            spec = build_windows_launch(
                game.target,
                game_name=game.title,
                proton_path=prof.proton_version,
                use_gamescope=False,
                upscaler=prof.upscaler,
                fps_limit=prof.fps_limit,
                mangohud_level=prof.mangohud_level,
                extra_env=self._gpu_profile.env,
            )
            env = os.environ.copy()
            env.update(spec.env)
            subprocess.Popen(spec.command, env=env, cwd=spec.cwd)
            return f"Launching Windows title via {prof.proton_version} + ntsync: {game.title}"

        if game.platform == "android":
            if game.target.lower().endswith((".apk", ".xapk")):
                subprocess.Popen(["vortex-android-setup", "install-apk", game.target])
                return f"Installing & launching Android package: {game.title}"
            spec = build_android_launch(game.target, render_node=self._gpu_profile.waydroid_render_node)
            env = os.environ.copy()
            env.update(spec.env)
            subprocess.Popen(spec.command, env=env)
            return f"Launching Android title in Waydroid ({prof.waydroid_profile}): {game.title}"

        spec = build_linux_launch(
            game.target,
            use_gamescope=False,
            upscaler=prof.upscaler,
            fps_limit=prof.fps_limit,
            mangohud_level=prof.mangohud_level,
            extra_env=self._gpu_profile.env,
        )
        env = os.environ.copy()
        env.update(spec.env)
        subprocess.Popen(spec.command, env=env, cwd=spec.cwd)
        return f"Launching native Linux title: {game.title}"
