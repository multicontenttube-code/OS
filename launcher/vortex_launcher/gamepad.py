"""Linux evdev Gamepad / Controller listener for VortexOS Gaming Mode.

Supports Xbox, PlayStation DualSense/DualShock, Nintendo Switch Pro, and 8BitDo controllers
without requiring Steam Input or heavy SDL2 dependencies. Gracefully no-ops on non-Linux hosts.
"""

from __future__ import annotations

import threading
import time
from typing import Callable

# Linux input-event-codes.h standard constants
EV_KEY = 0x01
EV_ABS = 0x03

BTN_SOUTH = 0x130   # Xbox A / PS Cross -> Confirm / Launch
BTN_EAST = 0x131    # Xbox B / PS Circle -> Back / Close overlay
BTN_TL = 0x136      # LB / L1 -> Previous platform filter
BTN_TR = 0x137      # RB / R1 -> Next platform filter
BTN_START = 0x13B   # Start / Options -> Toggle Quick HUD
BTN_MODE = 0x13C    # Xbox Guide / PS Home -> Toggle Quick HUD

BTN_DPAD_UP = 0x220
BTN_DPAD_DOWN = 0x221
BTN_DPAD_LEFT = 0x222
BTN_DPAD_RIGHT = 0x223

ABS_HAT0X = 0x10
ABS_HAT0Y = 0x11

KEY_ACTION_MAP: dict[int, str] = {
    BTN_SOUTH: "confirm",
    BTN_EAST: "back",
    BTN_TL: "prev_tab",
    BTN_TR: "next_tab",
    BTN_START: "toggle_hud",
    BTN_MODE: "toggle_hud",
    BTN_DPAD_UP: "up",
    BTN_DPAD_DOWN: "down",
    BTN_DPAD_LEFT: "left",
    BTN_DPAD_RIGHT: "right",
}


def decode_evdev_event(ev_type: int, code: int, value: int) -> str | None:
    """Translate a Linux evdev (type, code, value) tuple into a VortexOS UI action."""
    if ev_type == EV_KEY and value == 1:
        return KEY_ACTION_MAP.get(code)
    if ev_type == EV_ABS:
        if code == ABS_HAT0X:
            if value < 0:
                return "left"
            if value > 0:
                return "right"
        elif code == ABS_HAT0Y:
            if value < 0:
                return "up"
            if value > 0:
                return "down"
    return None


class GamepadPoller:
    """Background thread polling connected Linux evdev gamepads and dispatching UI actions."""

    def __init__(self, on_action: Callable[[str], None]) -> None:
        self._on_action = on_action
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> bool:
        try:
            import evdev  # type: ignore  # noqa: F401
        except ImportError:
            return False
        if self._thread and self._thread.is_alive():
            return True
        self._stop.clear()
        self._thread = threading.Thread(target=self._run_loop, name="vortex-gamepad", daemon=True)
        self._thread.start()
        return True

    def stop(self) -> None:
        self._stop.set()

    def _run_loop(self) -> None:
        import select
        import evdev  # type: ignore

        while not self._stop.is_set():
            devices = []
            try:
                for path in evdev.list_devices():
                    try:
                        dev = evdev.InputDevice(path)
                        caps = dev.capabilities()
                        keys = caps.get(EV_KEY, [])
                        if BTN_SOUTH in keys:
                            devices.append(dev)
                        else:
                            dev.close()
                    except OSError:
                        continue
            except OSError:
                time.sleep(2.0)
                continue

            if not devices:
                time.sleep(2.0)
                continue

            fd_map = {d.fd: d for d in devices}
            try:
                while not self._stop.is_set():
                    readable, _, _ = select.select(list(fd_map.keys()), [], [], 0.5)
                    for fd in readable:
                        dev = fd_map[fd]
                        for event in dev.read():
                            action = decode_evdev_event(event.type, event.code, event.value)
                            if action:
                                self._on_action(action)
            except OSError:
                # Controller disconnected; re-scan cleanly
                time.sleep(1.0)
            finally:
                for dev in devices:
                    try:
                        dev.close()
                    except OSError:
                        pass
