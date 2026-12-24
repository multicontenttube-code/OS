# VortexOS

**VortexOS** is an atomic, container-native (`bootc`) Linux gaming operating system built to run **Windows**, **Linux**, and **Android** games from one high-contrast cyberpunk/indigo glassmorphic interface across **3 live system modes** (**Gaming**, **Normal**, and **Energy Save**) with automatic hardware adaptation for **Intel (including Intel Iris Xe 80 EU)**, **AMD**, **NVIDIA**, and **Hybrid PRIME** GPUs.

---

## Core Capabilities

### 3 Game Platforms
- **Linux Games:** Native ELF/AppImage/Steam execution on Mesa/NVIDIA Vulkan + `gamescope` + PipeWire (zero translation overhead).
- **Windows Games:** Full suite — Steam + Heroic (Epic/GOG/Amazon) + 1-click standalone `.exe` isolated prefix runner (`vortex-windows-run`) powered by `umu-launcher`, `GE-Proton`, DXVK/VKD3D-Proton, and mainline `/dev/ntsync`.
  - **Ring-0 Anti-Cheat Escape Hatch:** Built-in 1-click **Reboot to Windows** (`vortex-reboot-windows` via UEFI `BootNext`) for games requiring Windows kernel anti-cheat (e.g., Vanguard, RICOCHET, Javelin).
- **Android Games:** **Waydroid GAPPS** (native Linux-kernel LineageOS container via `binder_linux`, not a heavy VM) + direct `.apk`/`.xapk` sideloading + guided first-boot ARM64→x86_64 translation (`libhoudini` on Intel / `libndk` on AMD) + `xtmapper` keyboard/controller-to-touch mapping.

### 3 Real System Modes (`vortex-mode`)
- **Gaming Mode** *(default on AC power)*: Dedicated `gamescope` micro-compositor (FSR upscaling, VRR, FPS cap), `tuned` `vortex-gaming` profile (`vm.max_map_count`, `zram` tuning), and `scx_lavd` (`sched_ext`) gaming CPU scheduler.
- **Normal Mode**: Familiar **KDE Plasma (Wayland)** desktop with balanced power scaling (`vortex-normal` + `scx_lavd` autopilot).
- **Energy Save Mode** *(default on battery)*: `vortex-energysave` profile (CPU `power` EPP, Turbo cap, PCIe ASPM `powersupersave`), `scx_lavd` core-compacting powersave scheduler, 60 Hz display/40 FPS cap, dimmed backlight, hybrid dGPU `D3cold` sleep, and **automatic Waydroid container freeze** so background Android never drains battery.

### Automatic GPU Adaptation (`vortex-gpu-probe`)
Two CI-built flavors from one repository:
- **`vortexos-open`** (`ghcr.io/ublue-os/bazzite:stable` base): Lean, zero-proprietary-bloat image for **Intel Iris Xe / Arc** and **AMD Radeon / Ryzen APU**.
  - Auto-enables Mesa `iris`/`ANV` + `iHD` VA-API, `zram` protection for shared RAM, `gamescope` FSR upscaling, native 3D Waydroid acceleration, and a **1-click Intel `i915` ↔ `xe` kernel driver toggle** in the Quick HUD.
- **`vortexos-nvidia`** (`ghcr.io/ublue-os/bazzite-nvidia-open:stable` base): Adds pre-matched, Secure-Boot-signed `nvidia-open` kernel modules.
  - On **Hybrid laptops**, automatically routes PC games to NVIDIA via PRIME offload while routing **Waydroid 3D to the Intel/AMD iGPU**.
  - On **NVIDIA-only desktops**, configures Waydroid's safe compatibility fallback automatically to avoid black screens.

---

## Cloud Build Pipeline (GitHub Actions — Zero Heavy Local Disk Writes)

1. Push this repository to GitHub (`main` branch).
2. **`.github/workflows/build-image.yml`** runs automated tests and builds & pushes both OCI images to GitHub Container Registry:
   - `ghcr.io/<your-user>/vortexos-open:latest`
   - `ghcr.io/<your-user>/vortexos-nvidia:latest`
3. Open **Actions → Build Bootable VortexOS ISO & VM Image → Run workflow**:
   - Choose variant (`open` for Intel Iris Xe / AMD, `nvidia` for NVIDIA/Hybrid, or `all`)
   - Choose output format:
     - `anaconda-iso` — Flashable bare-metal installer ISO (USB / dual-boot)
     - `qcow2` — Ready-to-boot QEMU/KVM VM disk image
4. Download the finished `.iso` directly to an external NTFS drive or flash straight to USB (e.g., with Ventoy or Rufus).

---

## Instant Browser OS Preview (No Install Required)

Open `design/vortexos-os-preview.html` directly in your browser to explore the complete offline OS lifecycle:
- **Cold Boot Splash → Lock Screen → Normal Desktop** (4K KDE wallpapers, Papirus icons, Gaussian dock magnification, 8-edge resizable & Aero-snappable windows, Mission Control `F3`, Notification Center, 7-page System Settings)
- **Full-Screen Gaming Console** (official Steam CDN hero artwork, transparent game logos, 600×900 capsules, Quick HUD `F1`) & **Energy Save Cockpit**
- To refresh downloaded open-source assets: `python scripts\fetch_assets.py`

## Preview the Qt6/QML Launcher Locally on Windows or Linux

```powershell
# Optional: create a virtual environment and install PySide6 (~180 MB)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r launcher\requirements.txt

# Launch the VortexOS Unified 3-Platform Launcher in preview mode
python launcher\run_preview.py
```

Press **`F1`** inside the launcher to toggle the **Vortex Quick HUD** (3-mode switcher, AMD FSR, FPS cap, MangoHud, Intel `i915` ↔ `xe` toggle, Waydroid freeze, and Reboot to Windows).

---

## Run Automated Unit Tests

```powershell
python -m unittest discover -s tests -v
```
