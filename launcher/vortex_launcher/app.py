"""PySide6 / Qt6 QML application bridge for the VortexOS Console, Desktop & Lock Screen."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from .gamepad import GamepadPoller
from .library import GameEntry, GameLibrary, asset_uri, load_asset_manifest
from .system_bridge import SystemBridge


def scan_desktop_items(desktop_dir: Path | None = None, preview: bool = False) -> list[dict]:
    """Scan ~/Desktop for visible folders and files for the live desktop icon grid."""
    target = desktop_dir if desktop_dir is not None else (Path.home() / "Desktop")
    items: list[dict] = []
    if target.is_dir():
        try:
            entries = [e for e in target.iterdir() if not e.name.startswith(".")]
        except OSError:
            entries = []
        entries.sort(key=lambda e: (not e.is_dir(), e.name.lower()))
        for entry in entries[:48]:
            name = entry.name
            low = name.lower()
            if entry.is_dir():
                kind, icon, badge = "dir", "folder", "Folder"
            elif low.endswith(".exe"):
                kind, icon, badge = "run", "steam", "Windows .exe"
            elif low.endswith(".msi"):
                kind, icon, badge = "run", "settings", "Windows .msi"
            elif low.endswith((".apk", ".xapk")):
                kind, icon, badge = "run", "android", "Android APK"
            elif low.endswith(".appimage"):
                kind, icon, badge = "run", "games", "Linux AppImage"
            else:
                kind, icon, badge = "file", "files", "File"
            items.append({
                "name": name,
                "path": str(entry),
                "kind": kind,
                "icon": icon,
                "badge": badge,
            })
    if not items and desktop_dir is None and preview:
        items = [
            {
                "name": "README.txt",
                "path": str(target / "README.txt"),
                "kind": "file",
                "icon": "files",
                "badge": "Quick Start",
            }
        ]
    return items


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="vortex-launcher", description="VortexOS Unified Shell")
    parser.add_argument("--gaming-mode", action="store_true", help="Run fullscreen inside gamescope.")
    parser.add_argument(
        "--desktop-shell",
        action="store_true",
        help="Run fullscreen as the Aether Tactile desktop shell on KDE Plasma Wayland.",
    )
    parser.add_argument("--preview", action="store_true", help="Run in desktop preview mode with boot & lock screen.")
    args = parser.parse_args(argv)

    try:
        from PySide6.QtCore import QObject, Property, Signal, Slot, QTimer, QUrl
        from PySide6.QtGui import QFont, QGuiApplication
        from PySide6.QtQml import QQmlApplicationEngine
    except ImportError:
        print(
            "PySide6 is required to render the Qt6/QML UI.\n"
            "Install it with:  pip install -r launcher/requirements.txt",
            file=sys.stderr,
        )
        return 1

    class VortexBackend(QObject):
        gamesChanged = Signal()
        selectionChanged = Signal()
        stateChanged = Signal()
        toastChanged = Signal()
        gamepadAction = Signal(str)

        def __init__(self) -> None:
            super().__init__()
            self._bridge = SystemBridge(preview_mode=args.preview)
            if args.desktop_shell:
                self._bridge.active_mode = "normal"
            self._library = GameLibrary(preview_mode=args.preview)
            self._manifest = load_asset_manifest()
            self._wallpapers = [
                {"id": w["id"], "name": w["name"], "uri": asset_uri(w["path"])}
                for w in self._manifest.get("wallpapers", [])
            ]
            self._wp_idx = 0
            self._custom_wp_uri = ""
            self._clock_24h = True
            self._shell_density = "aether"
            self._corner_radius = 18
            self._custom_accent = ""
            self._booting = bool(args.preview)
            self._boot_audio_proc: subprocess.Popen | None = None
            self._oobe_marker = Path.home() / ".config" / "vortexos" / ".run-oobe"
            self._oobe_pending = self._oobe_marker.is_file()
            self._initializing = False
            self._locked = bool(args.preview) and not self._oobe_pending
            self._platform_filter = "all"
            self._search_query = ""
            self._toast_message = "VortexOS Ready · Windows, Linux & Android Runtimes Online"
            self._shell_cwd = Path.home()
            self._desktop_items: list[dict] = scan_desktop_items(preview=args.preview)
            self._all_games: list[GameEntry] = self._library.all_games()
            self._selected_id: str = self._all_games[0].id if self._all_games else ""
            self._gamepad = GamepadPoller(on_action=lambda act: self.gamepadAction.emit(act))
            self._gamepad.start()

        def _filtered_entries(self) -> list[GameEntry]:
            q = self._search_query.strip().lower()
            items: list[GameEntry] = []
            for game in self._all_games:
                if self._platform_filter != "all" and game.platform != self._platform_filter:
                    continue
                if q and q not in game.title.lower() and q not in game.subtitle.lower():
                    continue
                items.append(game)
            return items

        @Property("QVariantList", notify=gamesChanged)
        def games(self) -> list[dict]:
            return [g.to_dict() for g in self._filtered_entries()]

        @Property("QVariantMap", notify=selectionChanged)
        def selectedGame(self) -> dict:
            match = next((g for g in self._all_games if g.id == self._selected_id), None)
            if match is None and self._all_games:
                match = self._all_games[0]
            return match.to_dict() if match else {}

        @Property(str, notify=selectionChanged)
        def selectedGameId(self) -> str:
            return self._selected_id

        @Property("QVariantList", constant=True)
        def wallpapers(self) -> list[dict]:
            return self._wallpapers

        @Property(int, notify=stateChanged)
        def wallpaperIndex(self) -> int:
            return self._wp_idx

        @Property(str, notify=stateChanged)
        def wallpaperUri(self) -> str:
            if self._custom_wp_uri:
                return self._custom_wp_uri
            if self._wallpapers:
                return self._wallpapers[self._wp_idx % len(self._wallpapers)]["uri"]
            return ""

        @Property(str, constant=True)
        def bootPosterUri(self) -> str:
            return asset_uri("boot/vortexos-boot-poster.png")

        @Property(str, constant=True)
        def bootVideoUri(self) -> str:
            return asset_uri("boot/vortexos-boot.mp4")

        @Property(str, constant=True)
        def bootAudioUri(self) -> str:
            return asset_uri("boot/vortexos-boot.mp3")

        @Property(bool, notify=stateChanged)
        def clock24h(self) -> bool:
            return self._clock_24h

        @Property(str, notify=stateChanged)
        def shellDensity(self) -> str:
            return self._shell_density

        @Property(int, notify=stateChanged)
        def cornerRadius(self) -> int:
            return self._corner_radius

        @Property("QVariantMap", notify=selectionChanged)
        def selectedProfile(self) -> dict:
            return self._bridge.get_game_profile(self._selected_id or "global").to_dict()

        @Property(bool, notify=selectionChanged)
        def hasCustomProfile(self) -> bool:
            return self._bridge.profiles.has_custom(self._selected_id)

        @Property("QVariantList", notify=stateChanged)
        def audioSinks(self) -> list[dict]:
            return self._bridge.audio_sinks

        @Property("QVariantList", notify=stateChanged)
        def bluetoothDevices(self) -> list[dict]:
            return self._bridge.bluetooth_devices

        @Property(int, notify=stateChanged)
        def masterVolume(self) -> int:
            return self._bridge.master_volume

        @Property("QVariantList", notify=stateChanged)
        def bootcDeployments(self) -> list[dict]:
            return self._bridge.bootc_deployments

        @Property("QVariantMap", notify=stateChanged)
        def axisState(self) -> dict:
            return dict(self._bridge.axis_state)

        @Property("QVariantMap", notify=stateChanged)
        def axisConfig(self) -> dict:
            return self._bridge.axis_config_public()

        @Property("QVariantList", notify=stateChanged)
        def axisModels(self) -> list[dict]:
            return list(self._bridge.axis_models)

        @Property("QVariantList", notify=stateChanged)
        def desktopItems(self) -> list[dict]:
            return self._desktop_items

        @Property(bool, notify=stateChanged)
        def isBooting(self) -> bool:
            return self._booting

        @Property(bool, notify=stateChanged)
        def isLocked(self) -> bool:
            return self._locked

        @Property(str, notify=stateChanged)
        def activeMode(self) -> str:
            return self._bridge.active_mode

        @Property(str, notify=stateChanged)
        def accentColor(self) -> str:
            return self._custom_accent or self._bridge.accent_color

        @Property(str, notify=stateChanged)
        def sessionSummary(self) -> str:
            return self._bridge.session_summary

        @Property(str, notify=stateChanged)
        def packagePower(self) -> str:
            return self._bridge.telemetry[0]

        @Property(str, notify=stateChanged)
        def gpuTemp(self) -> str:
            return self._bridge.telemetry[1]

        @Property(str, notify=stateChanged)
        def gpuClock(self) -> str:
            return self._bridge.telemetry[2]

        @Property(str, notify=stateChanged)
        def ramSummary(self) -> str:
            return self._bridge.ram_summary

        @Property(str, notify=stateChanged)
        def batteryEta(self) -> str:
            return self._bridge.battery_eta

        @Property(bool, notify=stateChanged)
        def oobePending(self) -> bool:
            return self._oobe_pending

        @Property(bool, notify=stateChanged)
        def isInitializing(self) -> bool:
            return self._initializing

        @Property(str, notify=stateChanged)
        def userFullName(self) -> str:
            return self._bridge.axis_config_store.config.full_name

        @Property(str, notify=stateChanged)
        def userName(self) -> str:
            return self._bridge.axis_config_store.config.username

        @Property(str, notify=stateChanged)
        def userInitials(self) -> str:
            return self._bridge.axis_config_store.config.avatar_initials

        @Property(bool, notify=stateChanged)
        def userHasPassword(self) -> bool:
            return bool(self._bridge.axis_config_store.config.passcode_hash)

        @Property(str, notify=stateChanged)
        def platformFilter(self) -> str:
            return self._platform_filter

        @Property(str, notify=stateChanged)
        def gpuSummary(self) -> str:
            return self._bridge.gpu_summary

        @Property(str, notify=stateChanged)
        def waydroidGpuBadge(self) -> str:
            return self._bridge.waydroid_gpu_badge

        @Property(str, notify=stateChanged)
        def powerLabel(self) -> str:
            return self._bridge.power_label

        @Property(bool, notify=stateChanged)
        def fsrEnabled(self) -> bool:
            return self._bridge.fsr_enabled

        @Property(int, notify=stateChanged)
        def fpsLimit(self) -> int:
            return self._bridge.fps_limit

        @Property(bool, notify=stateChanged)
        def mangohudEnabled(self) -> bool:
            return self._bridge.mangohud_enabled

        @Property(bool, notify=stateChanged)
        def waydroidRunning(self) -> bool:
            return self._bridge.waydroid_running

        @Property(bool, notify=stateChanged)
        def intelSwitchable(self) -> bool:
            return self._bridge.intel_switchable

        @Property(str, notify=stateChanged)
        def intelDriver(self) -> str:
            return self._bridge.queued_intel_driver

        @Property(str, notify=toastChanged)
        def toastMessage(self) -> str:
            return self._toast_message

        @Property(bool, notify=stateChanged)
        def hasOtherOs(self) -> bool:
            return self._bridge.has_other_os

        @Property(str, notify=stateChanged)
        def bootMenuPolicy(self) -> str:
            return self._bridge.boot_menu_policy

        @Property("QVariantList", notify=stateChanged)
        def bootEntries(self) -> list[dict]:
            return self._bridge.boot_entries

        @Property(bool, constant=True)
        def isFullscreen(self) -> bool:
            return bool(args.gaming_mode or args.desktop_shell)

        @Property(str, notify=stateChanged)
        def shellCwd(self) -> str:
            home = str(Path.home())
            cur = str(self._shell_cwd)
            if cur == home:
                return "~"
            if cur.startswith(home + "/") or cur.startswith(home + "\\"):
                return "~" + cur[len(home):].replace("\\", "/")
            return cur.replace("\\", "/")

        @Slot(str, result=str)
        def appIconUri(self, name: str) -> str:
            return asset_uri(f"icons/apps/{name}.svg")

        @Slot(str, result=str)
        def uiIconUri(self, name: str) -> str:
            return asset_uri(f"icons/ui/{name}.svg")

        def _notify(self, text: str) -> None:
            self._toast_message = text
            self.toastChanged.emit()

        @Slot()
        def finishBoot(self) -> None:
            self._booting = False
            self.stopBootAudio()
            self._bridge.set_lock_state(self._locked)
            self.stateChanged.emit()

        @Slot()
        def playBootAudio(self) -> None:
            self.stopBootAudio()
            boot_dir = Path(__file__).resolve().parent / "assets" / "boot"
            wav_path = boot_dir / "vortexos-boot.wav"
            mp3_path = boot_dir / "vortexos-boot.mp3"
            candidates: list[list[str]] = []
            if wav_path.is_file():
                candidates.extend(
                    [
                        ["pw-play", str(wav_path)],
                        ["paplay", str(wav_path)],
                        ["aplay", "-q", str(wav_path)],
                        ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", str(wav_path)],
                    ]
                )
            if mp3_path.is_file():
                candidates.append(["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", str(mp3_path)])
            for cmd in candidates:
                if shutil.which(cmd[0]):
                    try:
                        self._boot_audio_proc = subprocess.Popen(
                            cmd,
                            stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                        )
                    except OSError:
                        self._boot_audio_proc = None
                    return

        @Slot()
        def stopBootAudio(self) -> None:
            proc = self._boot_audio_proc
            self._boot_audio_proc = None
            if proc is not None and proc.poll() is None:
                try:
                    proc.terminate()
                except OSError:
                    pass

        @Slot(str)
        def unlockToMode(self, target_mode: str) -> None:
            self._locked = False
            self._bridge.set_lock_state(False)
            self._bridge.set_mode(target_mode if target_mode in ("gaming", "normal", "energysave") else "normal")
            self.stateChanged.emit()
            self._notify(f"Unlocked into {self._bridge.active_mode.upper()} mode.")

        @Slot(str, str, result=bool)
        def attemptPasscodeUnlock(self, passcode: str, target_mode: str) -> bool:
            ok, msg = self._bridge.attempt_passcode_unlock(passcode)
            if ok:
                self._locked = False
                self._bridge.set_mode(target_mode if target_mode in ("gaming", "normal", "energysave") else "normal")
                self.stateChanged.emit()
                self._notify(msg or f"Unlocked into {self._bridge.active_mode.upper()} mode.")
                return True
            self.stateChanged.emit()
            self._notify(msg)
            return False

        @Slot(str, str, result=bool)
        def verifyBiometricUnlock(self, method: str, target_mode: str) -> bool:
            ok, msg = self._bridge.verify_biometric_unlock(method)
            if ok:
                self._locked = False
                self._bridge.set_mode(target_mode if target_mode in ("gaming", "normal", "energysave") else "normal")
                self.stateChanged.emit()
                self._notify(msg)
                return True
            self.stateChanged.emit()
            self._notify(msg)
            return False

        @Slot()
        def lockSession(self) -> None:
            self._locked = True
            self._bridge.set_lock_state(True)
            self.stateChanged.emit()

        @Slot()
        def openOobe(self) -> None:
            self._oobe_pending = True
            self.stateChanged.emit()

        @Slot(str, str)
        def saveAxisApiConfig(self, api_key: str, model: str) -> None:
            msg = self._bridge.save_axis_api_config(api_key, model)
            self.stateChanged.emit()
            self._notify(msg)

        @Slot(str)
        def fetchAxisModels(self, api_key: str) -> None:
            _, msg = self._bridge.fetch_axis_gemini_models(api_key)
            self.stateChanged.emit()
            self._notify(msg)

        @Slot()
        def enrollAxisVoice(self) -> None:
            msg = self._bridge.enroll_axis_voice_sample()
            self.stateChanged.emit()
            self._notify(msg)

        @Slot()
        def enrollAxisFace(self) -> None:
            msg = self._bridge.enroll_axis_face()
            self.stateChanged.emit()
            self._notify(msg)

        @Slot(str)
        def setAxisAuthMode(self, mode: str) -> None:
            msg = self._bridge.set_axis_auth_mode(mode)
            self.stateChanged.emit()
            self._notify(msg)

        @Slot(bool)
        def setAxisLockGuard(self, enabled: bool) -> None:
            msg = self._bridge.set_axis_lock_guard(enabled)
            self.stateChanged.emit()
            self._notify(msg)

        @Slot(bool)
        def setAxisVision(self, enabled: bool) -> None:
            msg = self._bridge.set_axis_vision(enabled)
            self.stateChanged.emit()
            self._notify(msg)

        @Slot(bool)
        def setAxisHands(self, enabled: bool) -> None:
            msg = self._bridge.set_axis_hands(enabled)
            self.stateChanged.emit()
            self._notify(msg)

        @Slot(bool)
        def setAxisVoiceCloning(self, enabled: bool) -> None:
            msg = self._bridge.set_axis_voice_cloning(enabled)
            self.stateChanged.emit()
            self._notify(msg)

        @Slot()
        def testAxisSheldonVoice(self) -> None:
            _, msg = self._bridge.speak_axis_reply("Hello! Welcome back. Axis vision, hands, and Sheldon voice cloning are ready.")
            self._notify(msg)

        @Slot(int)
        def setWallpaperIndex(self, idx: int) -> None:
            if self._wallpapers:
                self._custom_wp_uri = ""
                self._wp_idx = idx % len(self._wallpapers)
                self.stateChanged.emit()
                self._notify(f"Wallpaper -> {self._wallpapers[self._wp_idx]['name']}")

        @Slot(str)
        def setCustomWallpaper(self, file_uri: str) -> None:
            clean = file_uri.strip()
            if clean:
                self._custom_wp_uri = clean if clean.startswith("file://") else Path(clean).resolve().as_uri()
                self.stateChanged.emit()
                self._notify("Applied custom wallpaper.")

        @Slot(bool)
        def setClock24h(self, use_24h: bool) -> None:
            self._clock_24h = bool(use_24h)
            self.stateChanged.emit()
            self._notify(f"Clock format -> {'24-Hour' if self._clock_24h else '12-Hour'}")

        @Slot(str)
        def setShellDensity(self, density: str) -> None:
            if density in ("aether", "zen", "compact"):
                self._shell_density = density
                self.stateChanged.emit()
                self._notify(f"Shell preset -> {density.title()}")

        @Slot(int)
        def setCornerRadius(self, radius: int) -> None:
            self._corner_radius = max(8, min(28, int(radius)))
            self.stateChanged.emit()

        @Slot(str)
        def setCustomAccent(self, hex_color: str) -> None:
            self._custom_accent = hex_color.strip()
            self.stateChanged.emit()
            self._notify(f"Accent -> {self._custom_accent or 'Mode Default'}")

        @Slot(str, str)
        def updateSelectedProfile(self, field: str, value: str) -> None:
            gid = self._selected_id or "global"
            val: object = int(value) if field == "fps_limit" else value
            _, msg = self._bridge.update_game_profile(gid, **{field: val})
            self.selectionChanged.emit()
            self.stateChanged.emit()
            self._notify(msg)

        @Slot()
        def resetSelectedProfile(self) -> None:
            if self._selected_id:
                msg = self._bridge.reset_game_profile(self._selected_id)
                self.selectionChanged.emit()
                self.stateChanged.emit()
                self._notify(msg)

        @Slot(str)
        def selectAudioSink(self, sink_id: str) -> None:
            msg = self._bridge.select_audio_sink(sink_id)
            self.stateChanged.emit()
            self._notify(msg)

        @Slot(int)
        def setMasterVolume(self, pct: int) -> None:
            msg = self._bridge.change_volume(pct)
            self.stateChanged.emit()
            self._notify(msg)

        @Slot(str)
        def toggleBluetoothDevice(self, mac: str) -> None:
            msg = self._bridge.toggle_bluetooth(mac)
            self.stateChanged.emit()
            self._notify(msg)

        @Slot(int)
        def togglePinDeployment(self, idx: int) -> None:
            msg = self._bridge.toggle_pin_deployment(idx)
            self.stateChanged.emit()
            self._notify(msg)

        @Slot()
        def rollbackOs(self) -> None:
            msg = self._bridge.rollback_deployment()
            self.stateChanged.emit()
            self._notify(msg)

        @Slot()
        def checkUpdates(self) -> None:
            self._notify(self._bridge.check_updates())

        @Slot(str)
        def ingestAxisSpeech(self, raw_text: str) -> None:
            st = self._bridge.ingest_axis_speech(raw_text)
            self.stateChanged.emit()
            if st.get("guiding"):
                self._notify(f"Axis -> {st.get('callout', 'Guiding')}")

        @Slot()
        def clearAxisGuide(self) -> None:
            self._bridge.clear_axis_guide()
            self.stateChanged.emit()

        @Slot()
        def summonAxis(self) -> None:
            self._bridge.summon_axis()
            self.stateChanged.emit()

        @Slot()
        def dismissAxis(self) -> None:
            self._bridge.dismiss_axis()
            self.stateChanged.emit()

        @Slot()
        def toggleAxisSummon(self) -> None:
            if self._bridge.axis_state.get("summoned"):
                self._bridge.dismiss_axis()
            else:
                self._bridge.summon_axis()
            self.stateChanged.emit()

        @Slot(bool)
        def setAxisAutoHide(self, enabled: bool) -> None:
            self._bridge.set_axis_auto_hide(enabled)
            self.stateChanged.emit()

        @Slot()
        def refreshDesktopItems(self) -> None:
            fresh = scan_desktop_items(preview=args.preview)
            if fresh != self._desktop_items:
                self._desktop_items = fresh
                self.stateChanged.emit()

        @Slot(str, str, result=bool)
        def openDesktopItem(self, item_path: str, kind: str) -> bool:
            clean = item_path.strip()
            if not clean:
                return False
            name = Path(clean).name or clean
            if kind == "run":
                self.runDropinFile(clean)
                return True
            if sys.platform.startswith("linux") and not args.preview and shutil.which("xdg-open"):
                try:
                    subprocess.Popen(["xdg-open", clean], start_new_session=True)
                    self._notify(f"Opened {name}")
                    return True
                except OSError:
                    pass
            self._notify(f"Desktop item -> {name}")
            return False

        @Slot(str)
        def runDropinFile(self, file_uri: str) -> None:
            clean = file_uri.strip().removeprefix("file:///")
            if not clean:
                return
            low = clean.lower()
            plat = "android" if low.endswith((".apk", ".xapk")) else ("windows" if low.endswith((".exe", ".msi")) else "linux")
            entry = self._library.add_game(Path(clean).stem, plat, clean, fetch_art=False)
            self._all_games = self._library.all_games()
            self._selected_id = entry.id
            self.gamesChanged.emit()
            self.selectionChanged.emit()
            self._notify(self._bridge.launch_game(entry))

        @Slot()
        def cycleWallpaper(self) -> None:
            self.setWallpaperIndex(self._wp_idx + 1)

        @Slot(str)
        def selectGame(self, game_id: str) -> None:
            if game_id and game_id != self._selected_id:
                self._selected_id = game_id
                self.selectionChanged.emit()

        @Slot(str)
        def setPlatformFilter(self, platform_name: str) -> None:
            self._platform_filter = platform_name
            self.stateChanged.emit()
            self.gamesChanged.emit()

        @Slot(str)
        def setSearchQuery(self, query: str) -> None:
            self._search_query = query
            self.gamesChanged.emit()

        @Slot(str, bool)
        def switchMode(self, mode: str, switch_session: bool) -> None:
            msg = self._bridge.set_mode(mode, switch_session=switch_session)
            self.stateChanged.emit()
            self._notify(msg)

        @Slot(str)
        def launchGameById(self, game_id: str) -> None:
            match = next((g for g in self._all_games if g.id == game_id), None)
            if not match:
                self._notify(f"Game not found: {game_id}")
                return
            self._selected_id = match.id
            self.selectionChanged.emit()
            self._notify(self._bridge.launch_game(match))

        @Slot()
        def launchSelected(self) -> None:
            if self._selected_id:
                self.launchGameById(self._selected_id)

        @Slot(str, str, str, result=bool)
        def configureOobeAccount(self, full_name: str, username: str, password: str) -> bool:
            ok, msg = self._bridge.configure_user_account(full_name, username, password)
            self.stateChanged.emit()
            self._notify(msg)
            return ok

        @Slot()
        def completeOobe(self) -> None:
            self._oobe_pending = False
            self._locked = False
            self._initializing = True
            self._bridge.set_lock_state(False)
            try:
                if self._oobe_marker.is_file():
                    self._oobe_marker.unlink()
            except OSError:
                pass
            self.stateChanged.emit()
            self._notify("VortexOS is being Initialized, Please be patient...")

        @Slot()
        def finishOobeInit(self) -> None:
            self._initializing = False
            self._locked = False
            self._bridge.set_lock_state(False)
            self._bridge.set_mode("normal")
            self.stateChanged.emit()
            fname = self._bridge.axis_config_store.config.full_name.strip().split(" ")[0]
            self._notify(f"Welcome, {fname}!" if fname else "Welcome to VortexOS 2.0!")

        @Slot(str, result=str)
        def runShellCommand(self, raw_cmd: str) -> str:
            cmd_text = raw_cmd.strip()
            if not cmd_text:
                return ""
            if cmd_text == "clear":
                return "__CLEAR__"
            if cmd_text == "cd" or cmd_text.startswith("cd "):
                target_arg = cmd_text[2:].strip()
                dest = Path.home() if not target_arg else Path(target_arg).expanduser()
                if not dest.is_absolute():
                    dest = (self._shell_cwd / dest).resolve()
                if dest.is_dir():
                    self._shell_cwd = dest
                    self.stateChanged.emit()
                    return ""
                return f"bash: cd: {target_arg}: No such file or directory"
            if args.preview and not sys.platform.startswith("linux"):
                return f"[preview] Executed in {self.shellCwd}: {cmd_text}"
            try:
                proc = subprocess.run(
                    ["/bin/bash", "-lc", cmd_text],
                    cwd=str(self._shell_cwd),
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                )
                out = (proc.stdout + proc.stderr).rstrip()
                self.refreshDesktopItems()
                return out
            except subprocess.TimeoutExpired:
                return f"[timeout] Command exceeded 10s limit: {cmd_text}"
            except OSError as exc:
                return f"[error] {exc}"

        @Slot(str, result=bool)
        def launchNativeApp(self, app_id: str) -> bool:
            app_cmds: dict[str, list[list[str]]] = {
                "browser": [["firefox"], ["flatpak", "run", "org.mozilla.firefox"]],
                "files": [["dolphin"], ["xdg-open", str(Path.home())]],
                "terminal": [["konsole"], ["ptyxis"]],
                "monitor": [["plasma-systemmonitor"], ["ksysguard"]],
                "settings": [["systemsettings"]],
                "steam": [["steam"]],
                "heroic": [["flatpak", "run", "com.heroicgameslauncher.hgl"]],
                "android": [["waydroid", "show-full-ui"]],
            }
            if args.preview and not sys.platform.startswith("linux"):
                self._notify(f"[preview] Native app launch: {app_id}")
                return False
            for candidate in app_cmds.get(app_id, []):
                if shutil.which(candidate[0]):
                    try:
                        subprocess.Popen(
                            candidate,
                            stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL,
                            start_new_session=True,
                        )
                        self._notify(f"Launched {candidate[0]}")
                        return True
                    except OSError:
                        continue
            self._notify(f"App '{app_id}' is not installed yet.")
            return False

        @Slot(str, str, str)
        def addCustomGame(self, title: str, platform_name: str, target: str) -> None:
            if not target.strip():
                self._notify("Enter a path or Android package name.")
                return
            clean_target = target.strip().removeprefix("file:///")
            entry = self._library.add_game(title, platform_name, clean_target, fetch_art=True)
            self._all_games = self._library.all_games()
            self._platform_filter = "all"
            self._search_query = ""
            self._selected_id = entry.id
            self.stateChanged.emit()
            self.gamesChanged.emit()
            self.selectionChanged.emit()
            self._notify(f"Added [{entry.platform.upper()}] {entry.title}")

        @Slot()
        def toggleFsr(self) -> None:
            self._bridge.fsr_enabled = not self._bridge.fsr_enabled
            self.stateChanged.emit()
            self._notify(f"Gamescope AMD FSR -> {'ON' if self._bridge.fsr_enabled else 'OFF'}")

        @Slot(int)
        def setFpsLimit(self, limit: int) -> None:
            self._bridge.fps_limit = limit
            self.stateChanged.emit()
            self._notify(f"FPS limit -> {'Uncapped' if limit == 0 else str(limit) + ' FPS'}")

        @Slot()
        def toggleMangohud(self) -> None:
            self._bridge.mangohud_enabled = not self._bridge.mangohud_enabled
            self.stateChanged.emit()
            self._notify(f"MangoHud overlay -> {'ON' if self._bridge.mangohud_enabled else 'OFF'}")

        @Slot(str)
        def setIntelDriver(self, driver_name: str) -> None:
            msg = self._bridge.set_intel_driver(driver_name)
            self.stateChanged.emit()
            self._notify(msg)

        @Slot()
        def toggleWaydroid(self) -> None:
            msg = self._bridge.toggle_waydroid()
            self.stateChanged.emit()
            self._notify(msg)

        @Slot()
        def runAndroidSetup(self) -> None:
            self._notify(self._bridge.trigger_android_setup())

        @Slot(str)
        def setBootMenuPolicy(self, policy: str) -> None:
            msg = self._bridge.set_boot_menu_policy(policy)
            self.stateChanged.emit()
            self._notify(msg)

        @Slot(str, str)
        def switchOs(self, bootnum: str, label: str) -> None:
            self._notify(self._bridge.trigger_switch_os(bootnum, label))

        @Slot()
        def powerOff(self) -> None:
            self._notify(self._bridge.trigger_power_off())

        @Slot()
        def rebootWindows(self) -> None:
            self._notify(self._bridge.trigger_reboot_windows())

    app = QGuiApplication(sys.argv)
    app.setApplicationName("VortexOS")
    app.setOrganizationName("VortexOS")
    base_font = QFont("Inter")
    base_font.setStyleHint(QFont.SansSerif)
    base_font.setPixelSize(13)
    app.setFont(base_font)

    engine = QQmlApplicationEngine()
    backend = VortexBackend()
    engine.rootContext().setContextProperty("vortex", backend)

    qml_main = Path(__file__).resolve().parent / "qml" / "Main.qml"
    engine.load(QUrl.fromLocalFile(str(qml_main)))
    if not engine.rootObjects():
        return 1
    if args.desktop_shell and not Path("/run/vortexos/boot-sound-played").is_file():
        QTimer.singleShot(350, backend.playBootAudio)
    return app.exec()
