#!/usr/bin/env bash
set -ouex pipefail

echo "==> Cleaning build caches and stale logs for bootc container lint compliance"
dnf5 clean all || true
rm -rf /var/cache/dnf /var/cache/libdnf5/* /var/log/dnf* /tmp/* || true
find /usr/lib/vortexos -name "__pycache__" -type d -exec rm -rf {} + || true
