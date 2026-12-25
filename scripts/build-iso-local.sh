#!/usr/bin/env bash
# VortexOS 2.0 Local Bootable ISO Builder (for Linux hosts with Podman installed)
# Produces a hybrid UEFI/BIOS install ISO compatible with Rufus, balenaEtcher, and VirtualBox.
set -euo pipefail

VARIANT="${1:-open}" # open (Intel Iris Xe / AMD / VirtualBox) | nvidia (NVIDIA RTX / PRIME)
OUT_DIR="${2:-./output}"
IMAGE_TAG="localhost/vortexos-${VARIANT}:latest"

if [ "${VARIANT}" = "nvidia" ]; then
    BASE_IMAGE="ghcr.io/ublue-os/bazzite-nvidia-open:stable"
else
    BASE_IMAGE="ghcr.io/ublue-os/bazzite:stable"
fi

if ! command -v podman >/dev/null 2>&1; then
    echo "Error: podman is required on Linux to assemble a bootc ISO." >&2
    exit 1
fi

echo "==> [1/2] Building VortexOS 2.0 (${VARIANT}) bootc OCI image from ${BASE_IMAGE}..."
sudo podman build \
    --build-arg BASE_IMAGE="${BASE_IMAGE}" \
    --build-arg VARIANT="${VARIANT}" \
    --build-arg VORTEX_VERSION="2.0.0-local" \
    -t "${IMAGE_TAG}" \
    -f Containerfile .

echo "==> [2/2] Assembling bootable hybrid UEFI/BIOS ISO into ${OUT_DIR}..."
mkdir -p "${OUT_DIR}"
sudo podman run --rm --privileged \
    --security-opt apparmor=unconfined \
    --security-opt seccomp=unconfined \
    --security-opt label=disable \
    -v "${PWD}/iso-config.toml:/config.toml:ro" \
    -v "$(realpath "${OUT_DIR}"):/output" \
    -v /var/lib/containers/storage:/var/lib/containers/storage \
    quay.io/centos-bootc/bootc-image-builder:latest \
    --type anaconda-iso \
    --config /config.toml \
    "${IMAGE_TAG}"

if [ -f "${OUT_DIR}/bootiso/install.iso" ]; then
    mv -f "${OUT_DIR}/bootiso/install.iso" "${OUT_DIR}/vortexos-2.0-${VARIANT}.iso"
    rmdir "${OUT_DIR}/bootiso" || true
fi
(cd "${OUT_DIR}" && sha256sum "vortexos-2.0-${VARIANT}.iso" > SHA256SUMS.txt)
echo "==> Done! Ready to flash with Rufus/balenaEtcher or boot in VirtualBox:"
ls -lh "${OUT_DIR}/vortexos-2.0-${VARIANT}.iso" "${OUT_DIR}/SHA256SUMS.txt"
