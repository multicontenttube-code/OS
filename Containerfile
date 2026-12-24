# VortexOS — Atomic Container-Native Gaming OS (Fedora / Universal Blue bootc)
# Supports two automatically built variants from one source tree:
#   open   -> ghcr.io/ublue-os/bazzite:stable              (Intel Iris Xe/Arc + AMD)
#   nvidia -> ghcr.io/ublue-os/bazzite-nvidia-open:stable  (NVIDIA RTX 20xx+ & Hybrid PRIME)

ARG BASE_IMAGE=ghcr.io/ublue-os/bazzite:stable
ARG VARIANT=open
ARG VORTEX_VERSION=0.1.0

FROM scratch AS ctx
COPY build_files /build_files
COPY system_files /system_files
COPY launcher /launcher

FROM ${BASE_IMAGE}

ARG VARIANT
ARG VORTEX_VERSION

LABEL org.opencontainers.image.title="VortexOS (${VARIANT})" \
      org.opencontainers.image.description="Tri-platform (Linux, Windows, Android) 3-mode atomic gaming OS with automatic GPU adaptation" \
      org.opencontainers.image.version="${VORTEX_VERSION}" \
      org.opencontainers.image.licenses="MIT" \
      io.vortexos.variant="${VARIANT}"

ENV VORTEX_VARIANT="${VARIANT}" \
    VORTEX_VERSION="${VORTEX_VERSION}"

RUN --mount=type=bind,from=ctx,source=/,target=/ctx \
    --mount=type=cache,dst=/var/cache/libdnf5 \
    --mount=type=tmpfs,dst=/tmp \
    /ctx/build_files/build.sh && \
    /ctx/build_files/cleanup.sh

RUN bootc container lint || true
