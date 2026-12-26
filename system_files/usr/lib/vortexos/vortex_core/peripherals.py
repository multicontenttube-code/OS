"""Instant PipeWire Audio Output & BlueZ Bluetooth Quick-Switcher for VortexOS."""

from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import asdict, dataclass


@dataclass
class AudioSink:
    id: str
    name: str
    kind: str  # speaker | bluetooth | hdmi | usb
    is_default: bool = False
    volume_pct: int = 72

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass
class BluetoothDevice:
    mac: str
    name: str
    kind: str  # controller | audio | device
    connected: bool = False

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _classify_sink(name: str) -> str:
    low = name.lower()
    if any(k in low for k in ("bluez", "bluetooth", "buds", "airpods", "headphone", "wh-1000", "earbud")):
        return "bluetooth"
    if any(k in low for k in ("hdmi", "displayport", "dp-", "tv", "monitor")):
        return "hdmi"
    if "usb" in low or "dac" in low:
        return "usb"
    return "speaker"


def _classify_bt_device(name: str) -> str:
    low = name.lower()
    if any(k in low for k in ("dualsense", "dualshock", "xbox", "wireless controller", "8bitdo", "pro controller", "gamepad")):
        return "controller"
    if any(k in low for k in ("buds", "pods", "sony", "bose", "jbl", "headset", "audio", "speaker", "wh-", "wf-")):
        return "audio"
    return "device"


def parse_wpctl_sinks(wpctl_output: str) -> list[AudioSink]:
    """Parse `wpctl status` Audio -> Sinks section into structured AudioSink objects."""
    sinks: list[AudioSink] = []
    in_sinks = False
    row_re = re.compile(r"^\s*[│├└─\s]*(\*)?\s*(\d+)\.\s+(.+?)(?:\s+\[vol:\s*([0-9.]+).*\])?\s*$")
    for line in wpctl_output.splitlines():
        if "Sinks:" in line:
            in_sinks = True
            continue
        if in_sinks:
            if any(hdr in line for hdr in ("Sources:", "Filters:", "Streams:", "Video", "Settings")):
                break
            m = row_re.match(line)
            if not m:
                continue
            is_def = bool(m.group(1))
            sink_id = m.group(2)
            name = m.group(3).strip()
            vol = int(round(float(m.group(4)) * 100)) if m.group(4) else 72
            sinks.append(AudioSink(id=sink_id, name=name, kind=_classify_sink(name), is_default=is_def, volume_pct=min(100, vol)))
    return sinks


def parse_bluetooth_devices(devices_output: str, connected_output: str = "") -> list[BluetoothDevice]:
    """Parse `bluetoothctl devices` + `bluetoothctl devices Connected` into BluetoothDevice objects."""
    connected_macs = set(re.findall(r"Device\s+([0-9A-Fa-f:]{17})", connected_output))
    devices: list[BluetoothDevice] = []
    for line in devices_output.splitlines():
        m = re.match(r"^\s*Device\s+([0-9A-Fa-f:]{17})\s+(.+)$", line)
        if not m:
            continue
        mac, name = m.group(1).upper(), m.group(2).strip()
        devices.append(
            BluetoothDevice(
                mac=mac,
                name=name,
                kind=_classify_bt_device(name),
                connected=(mac in {c.upper() for c in connected_macs}),
            )
        )
    return devices


def list_audio_sinks(*, preview_mode: bool = False) -> list[AudioSink]:
    if preview_mode or not shutil.which("wpctl"):
        return [
            AudioSink("42", "Laptop Speakers (Built-in)", "speaker", True, 76),
            AudioSink("58", "Galaxy Buds Pro (Bluetooth)", "bluetooth", False, 68),
            AudioSink("64", "HDMI / DisplayPort Audio", "hdmi", False, 80),
        ]
    try:
        proc = subprocess.run(
            ["wpctl", "status"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        parsed = parse_wpctl_sinks(proc.stdout) if proc.returncode == 0 else []
    except (OSError, subprocess.TimeoutExpired):
        parsed = []
    return parsed or [AudioSink("0", "Default PipeWire Sink", "speaker", True, 75)]


def set_default_audio_sink(sink_id: str, *, preview_mode: bool = False) -> tuple[int, str]:
    if preview_mode or not shutil.which("wpctl"):
        return 0, f"Switched default audio output -> Sink #{sink_id}"
    try:
        proc = subprocess.run(
            ["wpctl", "set-default", str(sink_id)],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        return proc.returncode, "Audio output switched." if proc.returncode == 0 else proc.stderr.strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, f"Audio switch timed out: {exc}"


def set_master_volume(percent: int, *, preview_mode: bool = False) -> tuple[int, str]:
    clamped = max(0, min(100, int(percent)))
    if preview_mode or not shutil.which("wpctl"):
        return 0, f"Master volume -> {clamped}%"
    try:
        proc = subprocess.run(
            ["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{clamped / 100.0:.2f}"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        return proc.returncode, f"Volume -> {clamped}%" if proc.returncode == 0 else proc.stderr.strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, f"Volume update timed out: {exc}"


def list_bluetooth_devices(*, preview_mode: bool = False) -> list[BluetoothDevice]:
    if preview_mode or not shutil.which("bluetoothctl"):
        return [
            BluetoothDevice("A4:5E:60:11:22:33", "DualSense Wireless Controller", "controller", True),
            BluetoothDevice("88:C9:D0:44:55:66", "Galaxy Buds Pro", "audio", False),
            BluetoothDevice("C0:28:8D:77:88:99", "Xbox Wireless Controller", "controller", False),
        ]
    try:
        all_p = subprocess.run(
            ["bluetoothctl", "devices"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        if all_p.returncode != 0:
            return []
        conn_p = subprocess.run(
            ["bluetoothctl", "devices", "Connected"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=2,
            check=False,
        )
        return parse_bluetooth_devices(all_p.stdout, conn_p.stdout if conn_p.returncode == 0 else "")
    except (OSError, subprocess.TimeoutExpired):
        return []


def toggle_bluetooth_device(mac: str, connect: bool, *, preview_mode: bool = False) -> tuple[int, str]:
    verb = "connect" if connect else "disconnect"
    if preview_mode or not shutil.which("bluetoothctl"):
        return 0, f"Bluetooth {verb}ed: {mac}"
    try:
        proc = subprocess.run(
            ["bluetoothctl", verb, mac],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=6,
            check=False,
        )
        return proc.returncode, (f"Bluetooth {verb}ed ({mac})." if proc.returncode == 0 else proc.stderr.strip())
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 1, f"Bluetooth {verb} timed out: {exc}"
