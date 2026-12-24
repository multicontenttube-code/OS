#!/usr/bin/env python3
"""Launch a local desktop preview of the VortexOS Cyberpunk/Indigo Qt6/QML Launcher."""

from __future__ import annotations

import sys
from pathlib import Path

LAUNCHER_DIR = Path(__file__).resolve().parent
if str(LAUNCHER_DIR) not in sys.path:
    sys.path.insert(0, str(LAUNCHER_DIR))

from vortex_launcher.app import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main(["--preview", *sys.argv[1:]]))
