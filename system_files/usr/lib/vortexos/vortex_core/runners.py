"""Tri-platform game runtime command builders (Linux, Windows/Proton, Android/Waydroid)
plus UEFI BootNext dual-boot helper for Ring-0 anti-cheat Windows titles.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class LaunchSpec:
    command: list[str]
    env: dict[str, str] = field(default_factory=dict)
    cwd: str | None = None
    notes: list[str] = field(default_factory=list)


def slugify_game_id(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "vortex-game"


def find_proton_path(home: Path | None = None) -> str:
    """Locate newest GE-Proton or Valve Proton directory; defaults to 'GE-Proton' for umu auto-fetch."""
    base = home or Path.home()
    search_dirs = [
        base / ".steam" / "root" / "compatibilitytools.d",
        base / ".local" / "share" / "Steam" / "compatibilitytools.d",
        Path("/usr/share/steam/compatibilitytools.d"),
    ]
    candidates: list[Path] = []
    for directory in search_dirs:
        if directory.is_dir():
            for item in directory.iterdir():
                if item.is_dir() and "proton" in item.name.lower():
                    candidates.append(item)
    if candidates:
        candidates.sort(key=lambda p: p.name, reverse=True)
        return str(candidates[0])
    return "GE-Proton"


from .profiles import UPSCALER_SPECS


def _wrap_gaming_layers(
    inner_cmd: list[str],
    *,
    use_gamescope: bool = False,
    fsr: bool = False,
    upscaler: str | None = None,
    fps_limit: int = 0,
    mangohud: bool = False,
    mangohud_level: str | None = None,
    gamemode: bool = True,
    width: int = 1920,
    height: int = 1080,
    which=shutil.which,
) -> list[str]:
    cmd = list(inner_cmd)
    want_mh = (mangohud_level in ("fps", "full")) if mangohud_level is not None else mangohud
    if want_mh and (which is None or which("mangohud")):
        cmd = ["mangohud", *cmd]
    if gamemode and (which is None or which("gamemoderun")):
        cmd = ["gamemoderun", *cmd]
    if use_gamescope and (which is None or which("gamescope")):
        spec = UPSCALER_SPECS.get(upscaler or "", None)
        scaler = spec["gamescope_scaler"] if spec else ("fsr" if fsr else None)
        render_w = int(spec["render_w"]) if (spec and scaler) else width
        render_h = int(spec["render_h"]) if (spec and scaler) else height
        gs = ["gamescope", "-W", str(width), "-H", str(height), "-f"]
        if scaler:
            if render_w != width or render_h != height:
                gs.extend(["-w", str(render_w), "-h", str(render_h)])
            gs.extend(["--scaler", str(scaler)])
        if fps_limit > 0:
            gs.extend(["--framerate-limit", str(fps_limit)])
        cmd = [*gs, "--", *cmd]
    return cmd


def build_linux_launch(
    executable: str,
    args: list[str] | None = None,
    *,
    use_gamescope: bool = False,
    fsr: bool = False,
    upscaler: str | None = None,
    fps_limit: int = 0,
    mangohud: bool = False,
    mangohud_level: str | None = None,
    extra_env: dict[str, str] | None = None,
    which=shutil.which,
) -> LaunchSpec:
    """Build launch command for a native Linux binary, AppImage, or Steam Linux title."""
    inner = [executable, *(args or [])]
    cmd = _wrap_gaming_layers(
        inner,
        use_gamescope=use_gamescope,
        fsr=fsr,
        upscaler=upscaler,
        fps_limit=fps_limit,
        mangohud=mangohud,
        mangohud_level=mangohud_level,
        which=which,
    )
    env = dict(extra_env or {})
    if mangohud_level == "fps":
        env["MANGOHUD_CONFIG"] = "fps_only"
    cwd = str(Path(executable).parent) if Path(executable).is_file() else None
    return LaunchSpec(command=cmd, env=env, cwd=cwd)


def detect_filesystem_type(target_path: Path, mounts_path: Path = Path("/proc/mounts")) -> str | None:
    """Resolve the mounted Linux filesystem type (e.g. 'ext4', 'btrfs', 'ntfs3') for a path."""
    if not mounts_path.is_file():
        return None
    resolved = target_path.as_posix()
    best_mount = ""
    best_fs: str | None = None
    for line in mounts_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        parts = line.split()
        if len(parts) < 3:
            continue
        mountpoint, fstype = parts[1].replace("\\040", " "), parts[2].lower()
        if resolved == mountpoint or resolved.startswith(mountpoint.rstrip("/") + "/"):
            if len(mountpoint) > len(best_mount):
                best_mount = mountpoint
                best_fs = fstype
    return best_fs


def is_ntfs_filesystem(fstype: str | None) -> bool:
    return bool(fstype and fstype.lower() in ("ntfs", "ntfs3", "fuseblk", "exfat", "vfat"))


def build_windows_launch(
    exe_path: str,
    game_name: str | None = None,
    *,
    prefix_root: Path | None = None,
    proton_path: str | None = None,
    game_id: str = "umu-default",
    ntsync: bool = True,
    use_gamescope: bool = False,
    fsr: bool = True,
    upscaler: str | None = None,
    fps_limit: int = 0,
    mangohud: bool = False,
    mangohud_level: str | None = None,
    extra_env: dict[str, str] | None = None,
    which=shutil.which,
    mounts_path: Path = Path("/proc/mounts"),
) -> LaunchSpec:
    """Build isolated umu-launcher + GE-Proton + /dev/ntsync launch spec for ANY Windows .exe or .msi."""
    exe = Path(exe_path)
    slug = slugify_game_id(game_name or exe.stem)
    prefixes = prefix_root or (Path.home() / "Games" / "VortexPrefixes")
    notes: list[str] = []

    # NTFS / exFAT Dual-Boot Safety Guardrail:
    # Never host a Proton WINEPREFIX on NTFS/exFAT (breaks POSIX permissions & case-sensitivity).
    prefix_fs = detect_filesystem_type(prefixes, mounts_path=mounts_path)
    if is_ntfs_filesystem(prefix_fs):
        fallback_prefixes = Path.home() / "Games" / "VortexPrefixes"
        notes.append(
            f"Safety override: prefix path was on '{prefix_fs}' (unsafe for Proton); "
            f"relocated WINEPREFIX to Linux-native {fallback_prefixes}."
        )
        prefixes = fallback_prefixes

    exe_fs = detect_filesystem_type(exe, mounts_path=mounts_path)
    if is_ntfs_filesystem(exe_fs):
        notes.append(
            f"Executable resides on '{exe_fs}' partition: WINEPREFIX kept on Linux-native storage. "
            "Ensure Windows Fast Startup is disabled to avoid NTFS mount locks."
        )

    prefix_dir = prefixes / slug
    resolved_proton = proton_path or find_proton_path()

    env: dict[str, str] = {
        "WINEPREFIX": str(prefix_dir),
        "GAMEID": game_id,
        "PROTONPATH": resolved_proton,
        "PROTON_USE_NTSYNC": "1" if ntsync else "0",
        "PROTON_ENABLE_WAYLAND": "1",
        "DXVK_ASYNC": "0",
    }
    if mangohud_level == "fps":
        env["MANGOHUD_CONFIG"] = "fps_only"
    if extra_env:
        env.update(extra_env)

    is_msi = exe.suffix.lower() == ".msi"
    if which is None or which("umu-run"):
        inner = ["umu-run", "msiexec", "/i", str(exe)] if is_msi else ["umu-run", str(exe)]
    else:
        inner = ["wine", "msiexec", "/i", str(exe)] if is_msi else ["wine", str(exe)]
        notes.append("umu-run not found; falling back to system wine.")

    cmd = _wrap_gaming_layers(
        inner,
        use_gamescope=use_gamescope,
        fsr=fsr,
        upscaler=upscaler,
        fps_limit=fps_limit,
        mangohud=mangohud,
        mangohud_level=mangohud_level,
        which=which,
    )
    cwd = str(exe.parent) if exe.parent.exists() else None
    return LaunchSpec(command=cmd, env=env, cwd=cwd, notes=notes)


def build_android_launch(package_name: str, render_node: str | None = None, which=shutil.which) -> LaunchSpec:
    """Build Waydroid app launch command (uses vortex-android-setup launch to auto-wake frozen containers)."""
    env: dict[str, str] = {}
    if render_node:
        env["VORTEX_WAYDROID_RENDER_NODE"] = render_node
    cmd = (
        ["vortex-android-setup", "launch", package_name]
        if (which is not None and which("vortex-android-setup"))
        else ["waydroid", "app", "launch", package_name]
    )
    return LaunchSpec(
        command=cmd,
        env=env,
        notes=["Auto-starts Waydroid session if currently frozen."],
    )


@dataclass
class BootEntry:
    bootnum: str
    label: str
    os_family: str  # windows | linux | macos | firmware | other
    is_current: bool = False
    efi_path: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "bootnum": self.bootnum,
            "label": self.label,
            "os_family": self.os_family,
            "is_current": self.is_current,
            "efi_path": self.efi_path,
        }


_NOISE_BOOT_TOKENS = (
    "pxe",
    "ipv4",
    "ipv6",
    "http",
    "cdrom",
    "dvd",
    "usb",
    "uefi: ",
    "network",
    "shell",
)


def _classify_os_family(raw_label: str) -> str:
    low = raw_label.lower()
    if "windows" in low or "bootmgfw.efi" in low:
        return "windows"
    if any(k in low for k in ("macos", "os x", "apple", "opencore", "clover", "boot.efi")):
        return "macos"
    if any(
        k in low
        for k in (
            "ubuntu",
            "fedora",
            "arch",
            "debian",
            "pop",
            "steamos",
            "bazzite",
            "cachyos",
            "manjaro",
            "nixos",
            "opensuse",
            "mint",
            "endeavouros",
            "grub",
            "systemd-boot",
            "linux",
            "vortex",
        )
    ):
        return "linux"
    return "other"


def _clean_efi_label(raw_label: str) -> str:
    # Strip trailing device path text such as "HD(1,GPT,...)/File(...)" or tab-separated paths
    cleaned = re.split(r"\t|\s+(?:HD|PciRoot|VenHw|FvFile|Acpi)\(", raw_label, maxsplit=1)[0].strip()
    return cleaned or raw_label.strip()


def parse_efi_boot_entries(efibootmgr_output: str, *, include_current: bool = False) -> list[BootEntry]:
    """Parse `efibootmgr -v` output and return switchable OS entries (Windows, Linux, macOS, etc.)."""
    current_match = re.search(r"^BootCurrent:\s*([0-9A-Fa-f]{4})", efibootmgr_output, re.MULTILINE)
    boot_current = current_match.group(1).upper() if current_match else None

    pattern = re.compile(r"^Boot([0-9A-Fa-f]{4})\*?\s+(.+)$")
    entries: list[BootEntry] = []
    for line in efibootmgr_output.splitlines():
        match = pattern.match(line.strip())
        if not match:
            continue
        bootnum = match.group(1).upper()
        raw_label = match.group(2).strip()
        low = raw_label.lower()
        is_current = bootnum == boot_current
        if is_current and not include_current:
            continue
        if any(tok in low for tok in _NOISE_BOOT_TOKENS):
            continue
        clean_label = _clean_efi_label(raw_label)
        if not include_current and "vortexos" in clean_label.lower():
            continue
        file_match = re.search(r"File\(([^)]+)\)", raw_label)
        efi_path = file_match.group(1).replace("\\", "/") if file_match else None
        entries.append(
            BootEntry(
                bootnum=bootnum,
                label=clean_label,
                os_family=_classify_os_family(raw_label),
                is_current=is_current,
                efi_path=efi_path,
            )
        )
    return entries


def build_grub_user_cfg(entries: list[BootEntry], *, show_menu: bool, timeout_seconds: int = 5) -> str:
    """Generate Fedora bootc-safe /boot/grub2/user.cfg with VortexOS styling and detected OS chainloaders."""
    lines = [
        "# Auto-generated by VortexOS (vortex-boot-menu) — sourced safely by Fedora bootc grub.cfg",
        "set menu_color_normal=light-gray/black",
        "set menu_color_highlight=white/blue",
        f"set timeout={timeout_seconds if show_menu else 0}",
        f"set timeout_style={'menu' if show_menu else 'hidden'}",
        "",
    ]
    if show_menu:
        for entry in entries:
            safe_label = entry.label.replace("'", "")
            if entry.efi_path:
                lines.extend(
                    [
                        f"menuentry '{safe_label} ({entry.os_family.title()})' {{",
                        f"    search --no-floppy --file --set=root {entry.efi_path}",
                        f"    chainloader {entry.efi_path}",
                        "}",
                        "",
                    ]
                )
        lines.extend(
            [
                "menuentry 'UEFI Firmware Settings' {",
                "    fwsetup",
                "}",
                "",
            ]
        )
    return "\n".join(lines)


def configure_boot_menu(
    policy: str = "auto",
    *,
    timeout_seconds: int = 5,
    entries: list[BootEntry] | None = None,
    user_cfg_path: Path = Path("/boot/grub2/user.cfg"),
    runner=None,
    which=shutil.which,
    dry_run: bool = False,
) -> tuple[int, str, bool]:
    """Configure GRUB2 boot picker visibility on Fedora Atomic (bootc).

    policy='auto' (default): shows 5s OS picker when dual/multi-booted; auto-hides on single-boot.
    policy='show': always shows 5s boot picker (includes ostree rollback + firmware menu).
    policy='hide': always skips boot menu for instant console boot (use Switch OS from Lock Screen).
    """
    if policy not in ("auto", "show", "hide"):
        return 1, f"Invalid boot menu policy: {policy} (expected auto, show, or hide)", False

    def _run(cmd: list[str]) -> tuple[int, str]:
        if runner is not None:
            return runner(cmd)
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        return proc.returncode, (proc.stdout + proc.stderr).strip()

    detected = list(entries) if entries is not None else []
    if entries is None and which is not None and which("efibootmgr"):
        rc_probe, out_probe = _run(["efibootmgr", "-v"])
        if rc_probe == 0:
            detected = parse_efi_boot_entries(out_probe)

    if policy == "show":
        show_menu = True
    elif policy == "hide":
        show_menu = False
    else:
        show_menu = len(detected) > 0

    hide_val = "0" if show_menu else "1"
    timeout_val = str(timeout_seconds if show_menu else 0)
    cfg_content = build_grub_user_cfg(detected, show_menu=show_menu, timeout_seconds=timeout_seconds)

    if dry_run:
        mode_desc = f"VISIBLE ({timeout_val}s countdown, {len(detected)} other OS)" if show_menu else "AUTO-HIDDEN (fast direct boot)"
        return 0, f"[dry-run] Policy={policy} -> GRUB boot picker {mode_desc}", show_menu

    if which is not None and which("grub2-editenv"):
        rc_env, out_env = _run(["grub2-editenv", "-", "set", f"menu_auto_hide={hide_val}", f"timeout={timeout_val}"])
        if rc_env != 0:
            return rc_env, f"grub2-editenv failed: {out_env}", show_menu

    try:
        user_cfg_path.parent.mkdir(parents=True, exist_ok=True)
        user_cfg_path.write_text(cfg_content, encoding="utf-8")
    except OSError as exc:
        return 1, f"Failed to write {user_cfg_path}: {exc}", show_menu

    if show_menu:
        return 0, f"Boot OS picker enabled ({timeout_val}s countdown · {len(detected)} other OS detected).", True
    return 0, "Single-boot / fast boot active — GRUB menu auto-hidden (hold Shift/Esc for recovery).", False


def parse_windows_efi_bootnum(efibootmgr_output: str) -> str | None:
    """Parse `efibootmgr` output and return the 4-hex BootXXXX number for Windows Boot Manager."""
    for entry in parse_efi_boot_entries(efibootmgr_output, include_current=True):
        if entry.os_family == "windows":
            return entry.bootnum
    return None


def reboot_to_os(bootnum: str | None = None, *, label: str = "", dry_run: bool = False) -> tuple[int, str]:
    """Schedule a one-time UEFI BootNext reboot into any installed OS (Windows, Linux, macOS) or UEFI Firmware."""
    target = (bootnum or "").strip()
    if target.lower() == "firmware":
        if dry_run:
            return 0, "[dry-run] Would run systemctl reboot --firmware-setup."
        proc = subprocess.run(["systemctl", "reboot", "--firmware-setup"], capture_output=True, text=True, check=False)
        return proc.returncode, "Rebooting into UEFI Boot Menu / Firmware Setup."

    if not dry_run and not shutil.which("efibootmgr"):
        return 1, "efibootmgr is not installed or system is not booted in UEFI mode."

    if dry_run:
        shown = label or (f"Boot{target.upper()}" if target else "detected secondary OS")
        return 0, f"[dry-run] Would set UEFI BootNext to {shown} and run systemctl reboot (VortexOS stays default)."

    if not target:
        probe = subprocess.run(["efibootmgr", "-v"], capture_output=True, text=True, check=False)
        if probe.returncode != 0:
            return probe.returncode, f"Failed to inspect UEFI entries: {probe.stderr.strip()}"
        entries = parse_efi_boot_entries(probe.stdout)
        if not entries:
            return 1, "No other OS UEFI boot entry detected on this machine."
        target = entries[0].bootnum
        label = label or entries[0].label

    if not re.fullmatch(r"[0-9A-Fa-f]{4}", target):
        return 1, f"Invalid UEFI BootNext ID: {target}"

    target = target.upper()
    set_next = subprocess.run(
        ["efibootmgr", "--bootnext", target],
        capture_output=True,
        text=True,
        check=False,
    )
    if set_next.returncode != 0:
        return set_next.returncode, f"Failed to set UEFI BootNext={target}: {set_next.stderr.strip()}"

    reboot = subprocess.run(["systemctl", "reboot"], capture_output=True, text=True, check=False)
    shown = f"{label} (Boot{target})" if label else f"Boot{target}"
    return reboot.returncode, f"Scheduled one-time UEFI boot to {shown} — VortexOS remains default."


def reboot_to_windows(dry_run: bool = False) -> tuple[int, str]:
    """Set one-time UEFI BootNext to Windows Boot Manager and reboot (backwards-compatible helper)."""
    if dry_run:
        return reboot_to_os("0001", label="Windows Boot Manager", dry_run=True)
    if not shutil.which("efibootmgr"):
        return 1, "efibootmgr is not installed or system is not booted in UEFI mode."
    probe = subprocess.run(["efibootmgr", "-v"], capture_output=True, text=True, check=False)
    if probe.returncode != 0:
        return probe.returncode, f"Failed to inspect UEFI entries: {probe.stderr.strip()}"
    bootnum = parse_windows_efi_bootnum(probe.stdout)
    if not bootnum:
        return 1, "No Windows Boot Manager UEFI entry found on this machine."
    return reboot_to_os(bootnum, label="Windows Boot Manager", dry_run=False)


def execute_launch(spec: LaunchSpec, dry_run: bool = False) -> int:
    """Execute a built LaunchSpec with merged environment variables."""
    if dry_run:
        env_preview = " ".join(f"{k}={v}" for k, v in sorted(spec.env.items()))
        print(f"[dry-run] {env_preview} {' '.join(spec.command)}")
        return 0

    merged_env = os.environ.copy()
    merged_env.update(spec.env)
    prefix = spec.env.get("WINEPREFIX")
    if prefix:
        Path(prefix).mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(spec.command, env=merged_env, cwd=spec.cwd, check=False)
    return proc.returncode
