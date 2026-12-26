#!/usr/bin/env bash
set -ouex pipefail

echo "==> Building VortexOS (${VORTEX_VARIANT:-open}) v${VORTEX_VERSION:-0.1.0}"

# 1. Install core gaming, power-mode, scheduling, Waydroid, and Qt6/QML dependencies
# Note: Bazzite base already includes KDE Plasma (Qt6), Mesa, gamescope, Steam,
# Waydroid support, and the OGC kernel (ntsync + binder_linux + sched_ext).
PACKAGES=(
    tuned
    tuned-ppd
    thermald
    firewalld
    scx-scheds
    scx-tools
    gamemode
    steam-devices
    waydroid
    umu-launcher
    cabextract
    efibootmgr
    brightnessctl
    pciutils
    wl-clipboard
    grim
    spectacle
    ydotool
    wtype
    ffmpeg
    espeak-ng
    alsa-utils
    pipewire-utils
    git
    htop
    fastfetch
    nano
    vim-enhanced
    ripgrep
    curl
    wget
    jq
    rsync
    tree
    p7zip
    lzip
    unzip
    python3
    python3-pip
    python3-gobject
    python3-evdev
    python3-pillow
    python3-numpy
    python3-scipy
    virtualbox-guest-additions
    qemu-guest-agent
    spice-vdagent
    qt6-qtbase
    qt6-qtdeclarative
    qt6-qtwayland
    qt6-qtsvg
    qt6-qt5compat
    qt6-qtvirtualkeyboard
    xcb-util-cursor
    plymouth
    plymouth-plugin-script
    rsms-inter-fonts
    jetbrains-mono-fonts
    papirus-icon-theme
    papirus-icon-theme-dark
    plasma-workspace-wallpapers
)

# Dynamically exclude base names of all preinstalled Bazzite/Terra override packages
# (e.g. terra-gamescope, terra-mangohud) so Fedora stock RPMs never collide with them
DNF_EXCLUDES=()
while IFS= read -r tpkg; do
    [ -n "${tpkg}" ] || continue
    base_pkg="${tpkg#terra-}"
    DNF_EXCLUDES+=(--exclude="${base_pkg}")
done < <(rpm -qa --qf '%{NAME}\n' 'terra-*' 2>/dev/null | sort -u)

# Skip packages already present in Bazzite (either exact name or terra-<name>)
INSTALL_PKGS=()
for pkg in "${PACKAGES[@]}"; do
    if rpm -q "${pkg}" >/dev/null 2>&1 || rpm -q "terra-${pkg}" >/dev/null 2>&1; then
        echo "  [skip] ${pkg} (already provided in base image)"
        continue
    fi
    INSTALL_PKGS+=("${pkg}")
done

if [ "${#INSTALL_PKGS[@]}" -gt 0 ]; then
    dnf5 install -y --setopt=install_weak_deps=False --skip-unavailable --skip-broken \
        ${DNF_EXCLUDES[@]+"${DNF_EXCLUDES[@]}"} "${INSTALL_PKGS[@]}"
fi

# Only install stock Fedora gamescope/mangohud if Bazzite/Terra variants are not already present
if ! command -v gamescope >/dev/null 2>&1; then
    dnf5 install -y --setopt=install_weak_deps=False --skip-unavailable --skip-broken \
        ${DNF_EXCLUDES[@]+"${DNF_EXCLUDES[@]}"} gamescope || true
fi
if ! command -v mangohud >/dev/null 2>&1; then
    dnf5 install -y --setopt=install_weak_deps=False --skip-unavailable --skip-broken \
        ${DNF_EXCLUDES[@]+"${DNF_EXCLUDES[@]}"} mangohud || true
fi

# Ensure PySide6 is available in immutable /usr/lib/vortexos (never /usr/local on bootc!)
if ! python3 -c "import PySide6" 2>/dev/null; then
    dnf5 install -y --setopt=install_weak_deps=False --skip-unavailable --skip-broken \
        ${DNF_EXCLUDES[@]+"${DNF_EXCLUDES[@]}"} python3-pyside6 || true
fi
if ! python3 -c "import PySide6" 2>/dev/null; then
    mkdir -p /usr/lib/vortexos/site-packages
    pip3 install --no-cache-dir --target /usr/lib/vortexos/site-packages "PySide6-Essentials>=6.7" || true
fi

# Install real-time CPU zero-shot voice cloning engine (Kyutai Pocket TTS, ~200ms TTFA on CPU)
# into immutable /usr/lib/vortexos/axis-voice-venv (never /opt on bootc/ostree!).
# Fedora 45 ships Python 3.15 where PyTorch CPU wheels lag behind, so prefer python3.12/3.13 when available.
if [ ! -x /usr/lib/vortexos/axis-voice-venv/bin/python3 ]; then
    echo "==> Installing Kyutai Pocket TTS real-time CPU voice cloning runtime..."
    if ! command -v python3.12 >/dev/null 2>&1 && ! command -v python3.13 >/dev/null 2>&1; then
        dnf5 install -y --setopt=install_weak_deps=False --skip-unavailable --skip-broken \
            ${DNF_EXCLUDES[@]+"${DNF_EXCLUDES[@]}"} python3.12 || \
        dnf5 install -y --setopt=install_weak_deps=False --skip-unavailable --skip-broken \
            ${DNF_EXCLUDES[@]+"${DNF_EXCLUDES[@]}"} python3.13 || true
    fi
    VOICE_PY="$(command -v python3.12 || command -v python3.13 || command -v python3)"
    echo "  -> Using ${VOICE_PY} for axis-voice-venv"
    mkdir -p /usr/lib/vortexos
    "${VOICE_PY}" -m venv /usr/lib/vortexos/axis-voice-venv || true
    if [ -x /usr/lib/vortexos/axis-voice-venv/bin/pip ]; then
        /usr/lib/vortexos/axis-voice-venv/bin/pip install --no-cache-dir --upgrade pip || true
        /usr/lib/vortexos/axis-voice-venv/bin/pip install --no-cache-dir \
            --extra-index-url https://download.pytorch.org/whl/cpu \
            torch pocket-tts "tokenizers<1.0.0" scipy numpy || true
    fi
fi

# Pre-seed gaming Flatpaks installed cleanly by vortex-firstboot.service on initial boot
mkdir -p /usr/share/vortexos/flatpaks
cat << 'EOF' > /usr/share/vortexos/flatpaks/preinstall.list
com.heroicgameslauncher.hgl
com.github.Matoking.protontricks
net.davidotek.pupgui2
com.moonlight_stream.Moonlight
EOF

# 2. Overlay VortexOS system files into root filesystem
cp -av /ctx/system_files/etc/. /etc/
cp -av /ctx/system_files/usr/. /usr/

# 3. Install the unified Qt6/QML Vortex Launcher package into /usr/lib/vortexos
mkdir -p /usr/lib/vortexos
cp -av /ctx/launcher/vortex_launcher /usr/lib/vortexos/

# Copy bundled 4K wallpapers into /usr/share/wallpapers/VortexOS/contents/images/
if [ -d /ctx/launcher/vortex_launcher/assets/wallpapers ]; then
    mkdir -p /usr/share/wallpapers/VortexOS/contents/images
    cp -av /ctx/launcher/vortex_launcher/assets/wallpapers/. /usr/share/wallpapers/VortexOS/contents/images/
fi

# Ensure all VortexOS binaries are executable and register .exe/.apk MIME handlers & icons
chmod 0755 /usr/bin/vortex-*
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database /usr/share/applications || true
fi
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -f -t /usr/share/icons/hicolor || true
fi

# 4. Write variant marker so runtime tools know whether open or nvidia flavor is installed
mkdir -p /etc/vortexos
echo "${VORTEX_VARIANT:-open}" > /etc/vortexos/variant
echo "${VORTEX_VERSION:-0.1.0}" > /etc/vortexos/version

# 5. Apply VortexOS branding to /usr/lib/os-release (atomic image standard)
# Keep ID=fedora so bootc-image-builder resolves fedora-<VERSION_ID> installer repos cleanly
if [ -f /usr/lib/os-release ]; then
    sed -i 's/^NAME=.*/NAME="VortexOS"/' /usr/lib/os-release
    sed -i "s/^PRETTY_NAME=.*/PRETTY_NAME=\"VortexOS ${VORTEX_VERSION:-2.0.0} (${VORTEX_VARIANT:-open})\"/" /usr/lib/os-release
    sed -i 's/^ID=.*/ID=fedora/' /usr/lib/os-release
    sed -i 's/^DEFAULT_HOSTNAME=.*/DEFAULT_HOSTNAME="vortexos"/' /usr/lib/os-release
    if ! grep -q '^VARIANT=' /usr/lib/os-release; then
        echo 'VARIANT="VortexOS"' >> /usr/lib/os-release
    else
        sed -i 's/^VARIANT=.*/VARIANT="VortexOS"/' /usr/lib/os-release
    fi
    if ! grep -q '^VARIANT_ID=' /usr/lib/os-release; then
        echo "VARIANT_ID=${VORTEX_VARIANT:-open}" >> /usr/lib/os-release
    else
        sed -i "s/^VARIANT_ID=.*/VARIANT_ID=${VORTEX_VARIANT:-open}/" /usr/lib/os-release
    fi
fi

# 5b. Disable upstream Bazzite terminal MOTD & first-login popups (Portal + Announcements)
rm -f \
    /etc/profile.d/user-motd.sh \
    /etc/profile.d/ublue-os-motd.sh \
    /usr/etc/profile.d/user-motd.sh \
    /etc/xdg/autostart/bazzite-announcement.desktop \
    /etc/xdg/autostart/bazzite-portal.desktop \
    /etc/skel/.config/autostart/bazzite-portal.desktop \
    /usr/etc/skel/.config/autostart/bazzite-portal.desktop || true
if [ -f /usr/libexec/ublue-motd ]; then
    printf '#!/usr/bin/env bash\nexit 0\n' > /usr/libexec/ublue-motd
    chmod 0755 /usr/libexec/ublue-motd
fi

# 6. Enable VortexOS systemd services & mask slow/conflicting upstream Bazzite/Fedora boot hogs
# tuned-ppd provides the D-Bus PowerProfiles API, so mask standalone power-profiles-daemon
systemctl mask power-profiles-daemon.service || true
systemctl mask flatpak-add-fedora-repos.service || true
systemctl mask bazzite-hardware-setup.service || true
systemctl mask bazzite-iwd-migration.service || true
systemctl mask input-remapper.service || true
systemctl mask fedora-atomic-desktop-mandb-update.service || true
systemctl mask NetworkManager-wait-online.service || true
systemctl enable tuned.service || true
systemctl enable tuned-ppd.service || true
systemctl enable thermald.service || true
systemctl enable firewalld.service || true
systemctl enable scx_loader.service || true
systemctl enable bootc-fetch-apply-updates.timer || true
systemctl enable vortex-gpu-probe.service
systemctl enable vortex-boot-sound.service || true
systemctl enable vortex-power-boot.service
systemctl enable vortex-firstboot.service
systemctl enable vortex-flatpak-preinstall.service || true
systemctl enable vortex-ydotoold.service || true
systemctl enable vortex-axis-voice.service || true
# Note: vortex-mode-watcher.service is triggered dynamically by udev (99-vortex-power-mode.rules)

# 7. Configure Plymouth theme & rebuild bootc initramfs via dracut so the splash actually renders
if [ -d /usr/share/plymouth/themes ] && [ -d /usr/share/vortexos/plymouth/vortexos ]; then
    mkdir -p /usr/share/plymouth/themes/vortexos
    cp -av /usr/share/vortexos/plymouth/vortexos/. /usr/share/plymouth/themes/vortexos/
    if command -v plymouth-set-default-theme >/dev/null 2>&1; then
        plymouth-set-default-theme vortexos || true
    fi
    KVER="$(find /usr/lib/modules -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | sort -V | tail -n 1 || true)"
    if [ -n "${KVER}" ] && command -v dracut >/dev/null 2>&1; then
        echo "==> Rebuilding bootc initramfs for kernel ${KVER} with VortexOS 3D Plymouth animation..."
        DRACUT_NO_XATTR=1 dracut --no-hostonly --kver "${KVER}" --reproducible -v --add ostree \
            --include /usr/share/plymouth/themes/vortexos /usr/share/plymouth/themes/vortexos \
            -f "/usr/lib/modules/${KVER}/initramfs.img" || true
    fi
fi

echo "==> VortexOS build phase complete."
