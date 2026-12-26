"""Automated unit test suite for VortexOS core subsystems and unified game library."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "system_files" / "usr" / "lib" / "vortexos"))
sys.path.insert(0, str(REPO_ROOT / "launcher"))

from vortex_core.config import load_config  # noqa: E402
from vortex_core.gpu import (  # noqa: E402
    GpuDevice,
    build_gpu_profile,
    discover_gpus,
    intel_driver_kargs_command,
    write_gpu_profile,
)
from vortex_core.mode import ModeController, PowerState, choose_boot_mode, read_power_state  # noqa: E402
from vortex_core.runners import (  # noqa: E402
    build_android_launch,
    build_linux_launch,
    build_windows_launch,
    parse_windows_efi_bootnum,
)
from vortex_launcher.library import (  # noqa: E402
    GameLibrary,
    discover_heroic_games,
    discover_steam_games,
    parse_steam_acf,
    parse_waydroid_app_list,
)


class TestVortexConfigAndModes(unittest.TestCase):
    def test_repo_config_loads_valid_toml(self) -> None:
        cfg = load_config(system_path=REPO_ROOT / "system_files" / "etc" / "vortexos" / "config.toml")
        self.assertEqual(cfg["os"]["name"], "VortexOS")
        self.assertEqual(cfg["modes"]["boot_policy"], "power-aware")
        self.assertTrue(cfg["gaming"]["proton_ntsync"])

    def test_power_aware_boot_mode_selection(self) -> None:
        ac_laptop = PowerState(on_ac=True, has_battery=True, battery_percent=88, battery_status="Charging")
        bat_laptop = PowerState(on_ac=False, has_battery=True, battery_percent=65, battery_status="Discharging")
        desktop = PowerState(on_ac=True, has_battery=False)

        self.assertEqual(choose_boot_mode(ac_laptop), "gaming")
        self.assertEqual(choose_boot_mode(bat_laptop), "energysave")
        self.assertEqual(choose_boot_mode(desktop), "gaming")

    def test_sysfs_power_supply_parsing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ac = root / "AC0"
            ac.mkdir()
            (ac / "type").write_text("Mains\n", encoding="utf-8")
            (ac / "online").write_text("0\n", encoding="utf-8")

            bat = root / "BAT0"
            bat.mkdir()
            (bat / "type").write_text("Battery\n", encoding="utf-8")
            (bat / "capacity").write_text("42\n", encoding="utf-8")
            (bat / "status").write_text("Discharging\n", encoding="utf-8")

            state = read_power_state(root)
            self.assertFalse(state.on_ac)
            self.assertTrue(state.has_battery)
            self.assertEqual(state.battery_percent, 42)
            self.assertEqual(choose_boot_mode(state), "energysave")

    def test_mode_controller_applies_all_three_modes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ran: list[list[str]] = []

            def fake_runner(cmd: list[str]) -> tuple[int, str]:
                ran.append(cmd)
                return 0, "ok"

            ctrl = ModeController(
                state_path=tmp_path / "mode.json",
                sddm_state_path=tmp_path / "next-session",
                power_root=tmp_path / "no-sysfs",
                runner=fake_runner,
                which=lambda _: "/usr/bin/mock",
            )

            res_g = ctrl.apply_mode("gaming")
            self.assertEqual(res_g.tuned_profile, "vortex-gaming")
            self.assertEqual(res_g.scx_mode, "gaming")
            self.assertIn(["tuned-adm", "profile", "vortex-gaming"], ran)

            ran.clear()
            res_e = ctrl.apply_mode("energysave")
            self.assertEqual(res_e.tuned_profile, "vortex-energysave")
            self.assertEqual(res_e.scx_mode, "powersave")
            self.assertIn(["waydroid", "session", "stop"], ran)

            persisted = json.loads((tmp_path / "mode.json").read_text(encoding="utf-8"))
            self.assertEqual(persisted["mode"], "energysave")
            sddm_dropin = (tmp_path / "next-session").read_text(encoding="utf-8")
            self.assertIn("Session=plasma", sddm_dropin)


class TestUniversalGpuProbe(unittest.TestCase):
    def test_intel_iris_xe_80eu_detection_and_driver_toggle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            drm = Path(tmp)
            card = drm / "card0" / "device"
            (card / "drm" / "renderD128").mkdir(parents=True)
            (card / "vendor").write_text("0x8086\n", encoding="utf-8")
            (card / "device").write_text("0x46a8\n", encoding="utf-8")
            (card / "driver").write_text("i915\n", encoding="utf-8")

            gpus = discover_gpus(drm)
            self.assertEqual(len(gpus), 1)
            profile = build_gpu_profile(gpus)
            self.assertEqual(profile.topology, "intel-igpu")
            self.assertEqual(profile.waydroid_gpu_mode, "hardware")
            self.assertEqual(profile.waydroid_render_node, "/dev/dri/renderD128")
            self.assertTrue(profile.recommend_fsr)
            self.assertTrue(profile.intel_driver_switchable)
            self.assertEqual(profile.env["LIBVA_DRIVER_NAME"], "iHD")

            cmd_xe = intel_driver_kargs_command("xe", profile.intel_pci_device_id or "")
            self.assertIn("--append-if-missing=i915.force_probe=!46a8", cmd_xe)
            self.assertIn("--append-if-missing=xe.force_probe=46a8", cmd_xe)

            json_p, env_p = write_gpu_profile(profile, out_dir=Path(tmp) / "out")
            self.assertTrue(json_p.is_file())
            self.assertIn("VORTEX_GAMESCOPE_FILTER=fsr", env_p.read_text(encoding="utf-8"))

    def test_hybrid_intel_nvidia_routes_waydroid_to_igpu(self) -> None:
        intel = GpuDevice("card0", "0x8086", "0x9a49", "intel", "i915", "Intel Iris Xe 80 EU", "/dev/dri/renderD128", True, True)
        nvidia = GpuDevice("card1", "0x10de", "0x25a0", "nvidia", "nvidia", "NVIDIA RTX 3050", "/dev/dri/renderD129", False, False)
        profile = build_gpu_profile([intel, nvidia])

        self.assertEqual(profile.topology, "hybrid-intel-nvidia")
        self.assertEqual(profile.primary_gpu.vendor, "nvidia")
        self.assertEqual(profile.waydroid_gpu_mode, "hardware-igpu")
        self.assertEqual(profile.waydroid_render_node, "/dev/dri/renderD128")
        self.assertEqual(profile.env["__NV_PRIME_RENDER_OFFLOAD"], "1")

    def test_nvidia_only_enables_safe_waydroid_fallback(self) -> None:
        nvidia = GpuDevice("card0", "0x10de", "0x2684", "nvidia", "nvidia", "NVIDIA RTX 4090", "/dev/dri/renderD128")
        profile = build_gpu_profile([nvidia])
        self.assertEqual(profile.topology, "nvidia-single")
        self.assertEqual(profile.waydroid_gpu_mode, "software-fallback")

    def test_amd_single_enables_radv_and_hardware_waydroid(self) -> None:
        amd = GpuDevice("card0", "0x1002", "0x744c", "amd", "amdgpu", "AMD Radeon RX", "/dev/dri/renderD128")
        profile = build_gpu_profile([amd])
        self.assertEqual(profile.topology, "amd-single")
        self.assertEqual(profile.waydroid_gpu_mode, "hardware")
        self.assertEqual(profile.env["LIBVA_DRIVER_NAME"], "radeonsi")


class TestTriPlatformRunnersAndLibrary(unittest.TestCase):
    def test_windows_runner_uses_umu_ntsync_and_gamescope_fsr(self) -> None:
        spec = build_windows_launch(
            "/games/Hades2/Hades2.exe",
            game_name="Hades II",
            use_gamescope=True,
            fsr=True,
            fps_limit=60,
            mangohud=True,
            which=lambda _: "/usr/bin/mock",
        )
        self.assertEqual(spec.env["PROTON_USE_NTSYNC"], "1")
        self.assertTrue(spec.env["WINEPREFIX"].endswith("hades-ii"))
        self.assertIn("gamescope", spec.command)
        self.assertIn("--scaler", spec.command)
        self.assertIn("fsr", spec.command)
        self.assertIn("umu-run", spec.command)

    def test_linux_and_android_runners(self) -> None:
        lnx = build_linux_launch("/games/celeste", which=lambda _: "/usr/bin/mock")
        self.assertEqual(lnx.command, ["gamemoderun", "/games/celeste"])

        and_spec = build_android_launch("com.miHoYo.GenshinImpact", render_node="/dev/dri/renderD128")
        self.assertEqual(and_spec.command, ["waydroid", "app", "launch", "com.miHoYo.GenshinImpact"])
        self.assertEqual(and_spec.env["VORTEX_WAYDROID_RENDER_NODE"], "/dev/dri/renderD128")

    def test_uefi_windows_bootnum_parser(self) -> None:
        sample = """BootCurrent: 0003
BootOrder: 0003,0001,0002
Boot0001* Windows Boot Manager HD(1,GPT,abc)/File(\\EFI\\Microsoft\\Boot\\bootmgfw.efi)
Boot0003* VortexOS HD(1,GPT,abc)/File(\\EFI\\fedora\\shimx64.efi)
"""
        self.assertEqual(parse_windows_efi_bootnum(sample), "0001")

    def test_multi_os_switch_efi_parser_and_bridge(self) -> None:
        from vortex_core.runners import parse_efi_boot_entries, reboot_to_os
        from vortex_launcher.system_bridge import SystemBridge

        sample = """BootCurrent: 0003
BootOrder: 0003,0001,0002,0004,0009
Boot0001* Windows Boot Manager\tHD(1,GPT,abc)/File(\\EFI\\Microsoft\\Boot\\bootmgfw.efi)
Boot0002* ubuntu\tHD(2,GPT,def)/File(\\EFI\\ubuntu\\shimx64.efi)
Boot0003* VortexOS\tHD(3,GPT,ghi)/File(\\EFI\\fedora\\shimx64.efi)
Boot0004* OpenCore macOS\tHD(4,GPT,jkl)/File(\\EFI\\OC\\OpenCore.efi)
Boot0009* UEFI: PXE IPv4 Network\tPciRoot(0x0)
"""
        entries = parse_efi_boot_entries(sample)
        self.assertEqual([e.bootnum for e in entries], ["0001", "0002", "0004"])
        self.assertEqual([e.os_family for e in entries], ["windows", "linux", "macos"])
        self.assertEqual([e.label for e in entries], ["Windows Boot Manager", "ubuntu", "OpenCore macOS"])

        rc, msg = reboot_to_os("0002", label="Ubuntu 24.04", dry_run=True)
        self.assertEqual(rc, 0)
        self.assertIn("Ubuntu 24.04", msg)

        rc_fw, msg_fw = reboot_to_os("firmware", dry_run=True)
        self.assertEqual(rc_fw, 0)
        self.assertIn("--firmware-setup", msg_fw)

        bridge = SystemBridge(preview_mode=True)
        self.assertTrue(bridge.has_other_os)
        families = [e["os_family"] for e in bridge.boot_entries]
        self.assertEqual(families, ["windows", "linux", "macos", "firmware"])
        self.assertIn("Ubuntu", bridge.trigger_switch_os("0002", "Ubuntu 24.04 LTS"))

        # Single-boot PC (only VortexOS + PXE noise): auto-detection returns empty list -> hides Switch OS
        single_boot_efi = """BootCurrent: 0003
BootOrder: 0003,0009
Boot0003* VortexOS\tHD(1,GPT,ghi)/File(\\EFI\\fedora\\shimx64.efi)
Boot0009* UEFI: PXE IPv4 Network\tPciRoot(0x0)
"""
        self.assertEqual(parse_efi_boot_entries(single_boot_efi), [])
        self.assertEqual(bridge._probe_other_os_entries(single_boot_efi), [])

    def test_smart_grub_boot_menu_auto_show_dualboot_and_autohide_singleboot(self) -> None:
        from vortex_core.runners import BootEntry, configure_boot_menu

        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "user.cfg"
            ran: list[list[str]] = []

            def fake_runner(cmd: list[str]) -> tuple[int, str]:
                ran.append(cmd)
                return 0, "ok"

            # 1. Dual-boot + policy='auto' -> shows 5s menu + writes chainloader entries
            dual_entries = [
                BootEntry("0001", "Windows Boot Manager", "windows", False, "/EFI/Microsoft/Boot/bootmgfw.efi"),
                BootEntry("0002", "ubuntu", "linux", False, "/EFI/ubuntu/shimx64.efi"),
            ]
            rc, _, shown = configure_boot_menu(
                "auto", entries=dual_entries, user_cfg_path=cfg, runner=fake_runner, which=lambda _: "/usr/bin/mock"
            )
            self.assertEqual(rc, 0)
            self.assertTrue(shown)
            self.assertIn(["grub2-editenv", "-", "set", "menu_auto_hide=0", "timeout=5"], ran)
            content = cfg.read_text(encoding="utf-8")
            self.assertIn("set timeout=5", content)
            self.assertIn("chainloader /EFI/Microsoft/Boot/bootmgfw.efi", content)
            self.assertIn("chainloader /EFI/ubuntu/shimx64.efi", content)

            # 2. Single-boot + policy='auto' -> auto-hides menu (0s timeout, fast boot)
            ran.clear()
            rc2, _, shown2 = configure_boot_menu(
                "auto", entries=[], user_cfg_path=cfg, runner=fake_runner, which=lambda _: "/usr/bin/mock"
            )
            self.assertEqual(rc2, 0)
            self.assertFalse(shown2)
            self.assertIn(["grub2-editenv", "-", "set", "menu_auto_hide=1", "timeout=0"], ran)
            self.assertIn("set timeout_style=hidden", cfg.read_text(encoding="utf-8"))

            # 3. Dual-boot + policy='hide' -> user prefers instant console boot
            ran.clear()
            rc3, _, shown3 = configure_boot_menu(
                "hide", entries=dual_entries, user_cfg_path=cfg, runner=fake_runner, which=lambda _: "/usr/bin/mock"
            )
            self.assertEqual(rc3, 0)
            self.assertFalse(shown3)

            # 4. Single-boot + policy='show' -> user explicitly wants recovery/rollback menu
            ran.clear()
            rc4, _, shown4 = configure_boot_menu(
                "show", entries=[], user_cfg_path=cfg, runner=fake_runner, which=lambda _: "/usr/bin/mock"
            )
            self.assertEqual(rc4, 0)
            self.assertTrue(shown4)

    def test_library_discovery_and_custom_persistence(self) -> None:
        acf = '"AppState" { "appid" "1245620" "name" "ELDEN RING" }'
        self.assertEqual(parse_steam_acf(acf), ("1245620", "ELDEN RING"))

        wd_out = "Name: Dead Cells\npackageName: com.playdigious.deadcells.mobile\nName: Settings\npackageName: com.android.settings\n"
        wd_games = parse_waydroid_app_list(wd_out)
        self.assertEqual(len(wd_games), 1)
        self.assertEqual(wd_games[0].title, "Dead Cells")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            # Steam discovery test
            steam_dir = tmp_path / "steamapps"
            (steam_dir / "compatdata" / "1245620").mkdir(parents=True)
            (steam_dir / "appmanifest_1245620.acf").write_text(acf, encoding="utf-8")
            steam_games = discover_steam_games([steam_dir])
            self.assertEqual(len(steam_games), 1)
            self.assertEqual(steam_games[0].platform, "windows")

            # Heroic discovery test
            heroic_file = tmp_path / "installed.json"
            heroic_file.write_text(json.dumps({"gtav": {"title": "GTA V"}}), encoding="utf-8")
            heroic_games = discover_heroic_games(heroic_file)
            self.assertEqual(heroic_games[0].title, "GTA V")

            # Custom library add & reload
            store = tmp_path / "library.json"
            lib = GameLibrary(store_path=store, preview_mode=True)
            added = lib.add_game("Hollow Knight Custom", "linux", "/opt/hk")
            self.assertIn(added.art_motif, ("ring", "peak", "wing", "wave", "grid", "mono", "node"))
            reloaded = GameLibrary(store_path=store, preview_mode=True)
            self.assertTrue(any(g.title == "Hollow Knight Custom" for g in reloaded.all_games()))

    def test_system_bridge_mode_accents_and_intel_driver_queue(self) -> None:
        from vortex_launcher.system_bridge import SystemBridge

        bridge = SystemBridge(preview_mode=True)
        self.assertEqual(bridge.accent_color, "#7B6CFF")
        bridge.set_mode("normal")
        self.assertEqual(bridge.accent_color, "#4FA8FF")
        bridge.set_mode("energysave")
        self.assertEqual(bridge.accent_color, "#3FCFA0")
        self.assertFalse(bridge.waydroid_running)
        self.assertEqual(bridge.power_label, "Battery 64%")
        bridge.set_intel_driver("xe")
        self.assertIn("xe after reboot", bridge.gpu_summary)

    def test_downloaded_real_assets_and_manifest_resolution(self) -> None:
        from vortex_launcher.library import PREVIEW_GAMES, asset_uri, load_asset_manifest

        manifest = load_asset_manifest()
        self.assertGreaterEqual(len(manifest["icons"]["apps"]), 10)
        self.assertGreaterEqual(len(manifest["icons"]["ui"]), 20)
        self.assertGreaterEqual(len(manifest["wallpapers"]), 3)
        self.assertTrue(asset_uri("icons/apps/files.svg").startswith("file:///"))
        self.assertTrue(asset_uri("wallpapers/nexus-dark.png").startswith("file:///"))

        cp = PREVIEW_GAMES[0].to_dict()
        self.assertTrue(cp["hero_uri"].startswith("file:///"))
        self.assertTrue(cp["capsule_uri"].startswith("file:///"))
        self.assertTrue(cp["logo_uri"].startswith("file:///"))

        # Ensure Qt6 launcher monochrome Lucide SVGs are tinted warm alabaster (#F5F6FA), never black currentColor
        qt_ui_dir = REPO_ROOT / "launcher" / "vortex_launcher" / "assets" / "icons" / "ui"
        svgs = list(qt_ui_dir.glob("*.svg"))
        self.assertGreaterEqual(len(svgs), 20)
        for svg in svgs:
            text = svg.read_text(encoding="utf-8")
            self.assertNotIn('stroke="currentColor"', text, f"{svg.name} would render black in Qt6 QML")
            self.assertIn('stroke="#F5F6FA"', text, f"{svg.name} missing warm alabaster stroke")

    def test_scxctl_switch_falls_back_to_start_when_inactive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ran: list[list[str]] = []

            def fake_runner(cmd: list[str]) -> tuple[int, str]:
                ran.append(cmd)
                if cmd[:2] == ["scxctl", "switch"]:
                    return 1, "no active scheduler"
                return 0, "ok"

            ctrl = ModeController(
                state_path=tmp_path / "mode.json",
                sddm_state_path=tmp_path / "sddm.conf",
                power_root=tmp_path / "no-sysfs",
                runner=fake_runner,
                which=lambda _: "/usr/bin/mock",
            )
            ctrl.apply_mode("gaming")
            self.assertIn(["scxctl", "switch", "-s", "lavd", "-m", "gaming"], ran)
            self.assertIn(["scxctl", "start", "-s", "lavd", "-m", "gaming"], ran)

    def test_ntfs_proton_prefix_guardrail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            mounts = Path(tmp) / "mounts"
            mounts.write_text(
                "/dev/nvme0n1p2 / btrfs rw 0 0\n"
                "/dev/nvme0n1p3 /mnt/windows ntfs3 rw 0 0\n",
                encoding="utf-8",
            )
            spec = build_windows_launch(
                "/mnt/windows/Games/Hades2/Hades2.exe",
                game_name="Hades II",
                prefix_root=Path("/mnt/windows/BadPrefixes"),
                which=lambda _: "/usr/bin/mock",
                mounts_path=mounts,
            )
            self.assertNotIn("/mnt/windows/BadPrefixes", spec.env["WINEPREFIX"])
            self.assertTrue(any("Safety override" in n for n in spec.notes))
            self.assertTrue(any("Fast Startup" in n for n in spec.notes))

    def test_live_ram_battery_and_gamepad_decoding(self) -> None:
        from vortex_launcher.gamepad import ABS_HAT0X, BTN_MODE, BTN_SOUTH, EV_ABS, EV_KEY, decode_evdev_event
        from vortex_launcher.system_bridge import read_battery_runtime, read_memory_summary

        self.assertEqual(decode_evdev_event(EV_KEY, BTN_SOUTH, 1), "confirm")
        self.assertEqual(decode_evdev_event(EV_KEY, BTN_MODE, 1), "toggle_hud")
        self.assertEqual(decode_evdev_event(EV_ABS, ABS_HAT0X, -1), "left")
        self.assertEqual(decode_evdev_event(EV_ABS, ABS_HAT0X, 1), "right")
        self.assertIsNone(decode_evdev_event(EV_KEY, BTN_SOUTH, 0))

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            mem = tmp_path / "meminfo"
            mem.write_text("MemTotal:       16777216 kB\nMemAvailable:   10485760 kB\n", encoding="utf-8")
            label, ratio = read_memory_summary(mem)
            self.assertEqual(label, "6.0 / 16.0 GB")
            self.assertAlmostEqual(ratio, 0.375, places=2)

            ps = tmp_path / "ps"
            bat = ps / "BAT0"
            bat.mkdir(parents=True)
            (bat / "type").write_text("Battery\n", encoding="utf-8")
            (bat / "power_now").write_text("8000000\n", encoding="utf-8")
            (bat / "energy_now").write_text("40000000\n", encoding="utf-8")
            watts, eta = read_battery_runtime(ps)
            self.assertEqual(watts, "8.0 W")
            self.assertEqual(eta, "5h 00m remaining")

    def test_p0_bootc_hardware_configs_present(self) -> None:
        build_sh = (REPO_ROOT / "build_files" / "build.sh").read_text(encoding="utf-8")
        self.assertIn("dracut", build_sh)
        self.assertIn("thermald", build_sh)
        self.assertIn("vortex-firstboot.service", build_sh)
        self.assertIn("bootc-fetch-apply-updates.timer", build_sh)
        self.assertNotIn("systemctl enable vortex-mode-watcher.service", build_sh)

        polkit = (REPO_ROOT / "system_files/etc/polkit-1/rules.d/50-vortexos.rules").read_text(encoding="utf-8")
        self.assertIn("org.scx.Loader", polkit)
        self.assertTrue((REPO_ROOT / "system_files/etc/sysctl.d/99-waydroid-forwarding.conf").is_file())
        self.assertTrue((REPO_ROOT / "system_files/etc/modules-load.d/waydroid.conf").is_file())
        self.assertTrue((REPO_ROOT / "system_files/usr/share/sddm/themes/vortexos/Main.qml").is_file())

    def test_pass2_audit_fixes_sddm_order_toml_split_waydroid_ini_and_plymouth(self) -> None:
        import tomllib
        from vortex_core.gpu import apply_waydroid_gpu_props

        # 1. Deterministic SDDM drop-in override ordering (10 < 20 < 30) and no stale 99-vortexos.conf
        sddm_dir = REPO_ROOT / "system_files/etc/sddm.conf.d"
        self.assertTrue((sddm_dir / "10-vortexos-base.conf").is_file())
        self.assertFalse((sddm_dir / "99-vortexos.conf").exists())
        self.assertTrue("10-vortexos-base.conf" < "20-vortexos-autologin.conf" < "30-vortexos-session.conf")

        # 2. Separate schema-valid TOMLs for anaconda-iso vs qcow2 (no zerombr wipe, no mutual exclusion)
        iso_cfg = tomllib.loads((REPO_ROOT / "iso-config.toml").read_text(encoding="utf-8"))
        qcow_cfg = tomllib.loads((REPO_ROOT / "qcow2-config.toml").read_text(encoding="utf-8"))
        self.assertIn("installer", iso_cfg["customizations"])
        self.assertNotIn("user", iso_cfg["customizations"])
        self.assertNotIn("zerombr", iso_cfg["customizations"]["installer"]["kickstart"]["contents"])
        self.assertIn("user", qcow_cfg["customizations"])
        self.assertNotIn("installer", qcow_cfg["customizations"])

        # 3. plymouth-plugin-script, bootc kargs.d, tmpfiles.d, and Gamescope D-Bus/Qt fallback
        build_sh = (REPO_ROOT / "build_files/build.sh").read_text(encoding="utf-8")
        self.assertIn("plymouth-plugin-script", build_sh)
        self.assertTrue((REPO_ROOT / "system_files/usr/lib/bootc/kargs.d/10-vortexos.toml").is_file())
        self.assertTrue((REPO_ROOT / "system_files/usr/lib/tmpfiles.d/vortexos.conf").is_file())
        session_sh = (REPO_ROOT / "system_files/usr/bin/vortex-session-gaming").read_text(encoding="utf-8")
        self.assertIn("dbus-update-activation-environment", session_sh)
        self.assertIn('QT_QPA_PLATFORM="wayland;xcb"', session_sh)

        # 4. Safe INI patching for waydroid.cfg even when [properties] is NOT the last section
        with tempfile.TemporaryDirectory() as tmp:
            wcfg = Path(tmp) / "waydroid.cfg"
            wcfg.write_text("[properties]\nfoo=bar\n\n[waydroid]\narch=x86_64\n", encoding="utf-8")
            nvidia = GpuDevice("card0", "0x10de", "0x2684", "nvidia", "nvidia", "NVIDIA RTX", "/dev/dri/renderD128")
            prof = build_gpu_profile([nvidia])
            self.assertTrue(apply_waydroid_gpu_props(prof, cfg_path=wcfg))
            updated = wcfg.read_text(encoding="utf-8")
            prop_block = updated.split("[waydroid]")[0]
            self.assertIn("ro.hardware.egl=swiftshader", prop_block)
            self.assertIn("ro.hardware.gralloc=default", prop_block)

        # 5. Android runner uses auto-wake wrapper when installed
        spec = build_android_launch("com.test.game", which=lambda n: f"/usr/bin/{n}")
        self.assertEqual(spec.command, ["vortex-android-setup", "launch", "com.test.game"])

    def test_per_game_profiles_and_gpu_agnostic_upscalers(self) -> None:
        from vortex_core.profiles import GameProfileStore

        with tempfile.TemporaryDirectory() as tmp:
            store = GameProfileStore(Path(tmp) / "profiles.json")
            self.assertFalse(store.has_custom("win-hades2"))
            prof = store.update("win-hades2", fps_limit=40, upscaler="nis", mangohud_level="fps", tdp_bias="eco")
            self.assertTrue(store.has_custom("win-hades2"))
            self.assertEqual(prof.upscaler, "nis")

            reloaded = GameProfileStore(Path(tmp) / "profiles.json")
            self.assertEqual(reloaded.get("win-hades2").fps_limit, 40)
            self.assertEqual(reloaded.get("win-hades2").upscaler, "nis")

            # Universal Vulkan scalers (NIS & Integer Pixel) work on Intel/AMD/NVIDIA
            spec_nis = build_windows_launch(
                "/games/Hades2.exe",
                use_gamescope=True,
                upscaler="nis",
                fps_limit=40,
                mangohud_level="fps",
                which=lambda _: "/usr/bin/mock",
            )
            self.assertIn("nis", spec_nis.command)
            self.assertEqual(spec_nis.env["MANGOHUD_CONFIG"], "fps_only")

            spec_msi = build_windows_launch("/apps/PhotoshopSetup.msi", which=lambda _: "/usr/bin/mock")
            self.assertIn("msiexec", spec_msi.command)
            self.assertIn("/i", spec_msi.command)

            spec_pix = build_linux_launch(
                "/games/Celeste", use_gamescope=True, upscaler="integer", which=lambda _: "/usr/bin/mock"
            )
            self.assertIn("integer", spec_pix.command)

    def test_dropin_file_discovery_exe_msi_appimage_apk(self) -> None:
        from vortex_launcher.library import discover_dropin_files

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            games = root / "Games"
            apps = root / "Apps"
            (games / "Hades2").mkdir(parents=True)
            apps.mkdir(parents=True)
            (games / "Hades2" / "Hades2.exe").write_bytes(b"MZ")
            (games / "Hades2" / "unins000.exe").write_bytes(b"MZ")  # must be skipped
            (games / "HollowKnight.AppImage").write_bytes(b"ELF")
            (games / "DeadCells.xapk").write_bytes(b"PK")
            (apps / "ToolSetup.msi").write_bytes(b"MSI")

            found = discover_dropin_files([games, apps])
            titles = {e.title for e in found}
            plats = {e.title: e.platform for e in found}
            self.assertIn("Hades2", titles)
            self.assertIn("HollowKnight", titles)
            self.assertIn("DeadCells", titles)
            self.assertIn("ToolSetup", titles)
            self.assertNotIn("unins000", titles)
            self.assertEqual(plats["Hades2"], "windows")
            self.assertEqual(plats["HollowKnight"], "linux")
            self.assertEqual(plats["DeadCells"], "android")
            self.assertEqual(plats["ToolSetup"], "windows")

    def test_pipewire_audio_and_bluetooth_parsers(self) -> None:
        from vortex_core.peripherals import parse_bluetooth_devices, parse_wpctl_sinks
        from vortex_launcher.system_bridge import SystemBridge

        wpctl_sample = """Audio
 ├─ Devices:
 │      40. Built-in Audio
 ├─ Sinks:
 │  *   42. Built-in Audio Analog Stereo           [vol: 0.76]
 │      58. Galaxy Buds Pro                        [vol: 0.68]
 │      64. Intel HDMI / DisplayPort Output        [vol: 0.80]
 ├─ Sources:
"""
        sinks = parse_wpctl_sinks(wpctl_sample)
        self.assertEqual(len(sinks), 3)
        self.assertTrue(sinks[0].is_default)
        self.assertEqual(sinks[1].kind, "bluetooth")
        self.assertEqual(sinks[2].kind, "hdmi")

        bt_all = "Device A4:5E:60:11:22:33 DualSense Wireless Controller\nDevice 88:C9:D0:44:55:66 Galaxy Buds Pro\n"
        bt_conn = "Device A4:5E:60:11:22:33 DualSense Wireless Controller\n"
        devs = parse_bluetooth_devices(bt_all, bt_conn)
        self.assertEqual(len(devs), 2)
        self.assertTrue(devs[0].connected)
        self.assertEqual(devs[0].kind, "controller")
        self.assertFalse(devs[1].connected)

        bridge = SystemBridge(preview_mode=True)
        self.assertIn("Galaxy Buds", bridge.select_audio_sink("58"))
        self.assertIn("Disconnected", bridge.toggle_bluetooth("A4:5E:60:11:22:33"))

    def test_bootc_rollback_deployment_parser_and_mime_handlers(self) -> None:
        from vortex_core.updates import parse_bootc_deployments

        sample_json = json.dumps(
            {
                "status": {
                    "booted": {
                        "image": {"image": {"image": "ghcr.io/vortexos/vortexos-open:latest"}, "imageDigest": "a8f31c9e4b12abcd", "timestamp": "2026-12-23T09:10:00Z"},
                        "pinned": False,
                    },
                    "rollback": {
                        "image": {"image": {"image": "ghcr.io/vortexos/vortexos-open:latest"}, "imageDigest": "7d19be40c802efgh", "timestamp": "2026-12-20T18:45:00Z"},
                        "pinned": True,
                    },
                }
            }
        )
        deps = parse_bootc_deployments(sample_json)
        self.assertEqual(len(deps), 2)
        self.assertTrue(deps[0].is_booted)
        self.assertTrue(deps[1].is_pinned)
        self.assertEqual(deps[0].digest, "a8f31c9e4b12")

        # Verify zero-store double-click MIME handlers for .exe/.msi and .apk exist
        win_mime = (REPO_ROOT / "system_files/usr/share/applications/vortex-windows-run.desktop").read_text(encoding="utf-8")
        apk_mime = (REPO_ROOT / "system_files/usr/share/applications/vortex-android-apk.desktop").read_text(encoding="utf-8")
        mimeapps = (REPO_ROOT / "system_files/etc/skel/.config/mimeapps.list").read_text(encoding="utf-8")
        self.assertIn("application/x-ms-dos-executable", win_mime)
        self.assertIn("application/vnd.android.package-archive", apk_mime)
        self.assertIn("vortex-windows-run.desktop", mimeapps)
        self.assertIn("vortex-android-apk.desktop", mimeapps)

    def test_axis_forgiving_wake_word_and_zero_prompt_confusion(self) -> None:
        from vortex_core.axis import AxisBrain, AxisResponse, parse_wake_utterance
        from vortex_launcher.system_bridge import SystemBridge

        # 1. Forgiving phonetic wake variants ("Axis", "Hey access", "Okay axes", "Yo ax is")
        r1 = parse_wake_utterance("Hey access, where do I change resolution scaling?")
        self.assertTrue(r1.triggered)
        self.assertEqual(r1.wake_phrase, "Hey access")
        self.assertEqual(r1.prompt, "where do I change resolution scaling?")

        r2 = parse_wake_utterance("Okay axes, how do I run an exe?")
        self.assertTrue(r2.triggered)
        self.assertEqual(r2.prompt, "how do I run an exe?")

        r3 = parse_wake_utterance("Yo ax is, show audio")
        self.assertTrue(r3.triggered)
        self.assertEqual(r3.prompt, "show audio")

        # 2. ZERO confusion between wake "axis" and prompt "axis"
        r4 = parse_wake_utterance("Hey access, invert my Y axis on controller")
        self.assertTrue(r4.triggered)
        self.assertEqual(r4.wake_phrase, "Hey access")
        self.assertEqual(r4.prompt, "invert my Y axis on controller")

        # 3. 2-stage bare wake -> awake prompt capture preserves all mentions of "axis"/"access"
        wake_only = parse_wake_utterance("Hey Axis")
        self.assertTrue(wake_only.triggered)
        self.assertEqual(wake_only.next_state, "awake_listening")
        self.assertEqual(wake_only.prompt, "")

        followup = parse_wake_utterance("explain X axis and Y axis plus root access", currently_awake=True)
        self.assertTrue(followup.triggered)
        self.assertEqual(followup.prompt, "explain X axis and Y axis plus root access")

        # 4. Mid-sentence conversational mentions while SLEEPING must NEVER false-trigger
        for noise in (
            "Bro invert your Y axis",
            "I need root access to this folder",
            "access denied on that server",
            "the axis of rotation is tilted",
            "Hey Alexis play music",
        ):
            res = parse_wake_utterance(noise, currently_awake=False)
            self.assertFalse(res.triggered, f"Should NOT wake on: {noise}")

        # 5. Pluggable Brain Adapter works cleanly when user attaches custom brain later
        brain = AxisBrain()
        self.assertFalse(brain.has_custom_brain)
        default_resp = brain.handle_prompt("where is upscaler?")
        self.assertEqual(default_resp.guide_target, "display_upscaler")

        brain.set_provider(lambda p, ctx: AxisResponse(reply=f"CustomLLM: {p}", callout="Custom"))
        self.assertTrue(brain.has_custom_brain)
        self.assertEqual(brain.handle_prompt("test").reply, "CustomLLM: test")

        # 6. SystemBridge Desktop-Mode-Only background gating & summon-on-demand
        bridge = SystemBridge(preview_mode=True)
        # Starts in Gaming Mode: Axis background daemon must stay paused & hidden
        st_gaming = bridge.ingest_axis_speech("Hey access, invert my Y axis")
        self.assertFalse(st_gaming["bg_running"])
        self.assertFalse(st_gaming["summoned"])
        self.assertFalse(st_gaming["guiding"])

        # Switch to Desktop Mode ("normal"): runs in background, hidden by default until needed
        bridge.set_mode("normal")
        self.assertTrue(bridge.axis_state["bg_running"])
        self.assertFalse(bridge.axis_state["summoned"])

        # Non-wake speech is ignored silently in background (stays hidden)
        st_ign = bridge.ingest_axis_speech("I need root access")
        self.assertFalse(st_ign["guiding"])
        self.assertFalse(st_ign["summoned"])

        # Wake speech summons Axis cleanly on screen
        st_ok = bridge.ingest_axis_speech("Hey access, invert my Y axis")
        self.assertTrue(st_ok["summoned"])
        self.assertTrue(st_ok["guiding"])
        self.assertEqual(st_ok["heard"], "invert my Y axis")

        # Voice dismiss sends Axis back to background while keeping Desktop bg listener active
        st_bye = bridge.ingest_axis_speech("Axis, dismiss")
        self.assertFalse(st_bye["summoned"])
        self.assertTrue(st_bye["bg_running"])

        # Leaving Desktop Mode (Gaming or Energy Save) suspends background daemon & hides Axis
        bridge.summon_axis()
        self.assertTrue(bridge.axis_state["summoned"])
        bridge.set_mode("energysave")
        self.assertFalse(bridge.axis_state["summoned"])
        self.assertFalse(bridge.axis_state["bg_running"])

    def test_axis_oobe_gemini_biometrics_and_lock_screen_security(self) -> None:
        from vortex_launcher.system_bridge import SystemBridge
        from vortex_core.axis import (
            AxisBrain,
            AxisConfigStore,
            SecuritySentinel,
            enroll_voice_samples,
            is_prompt_allowed_while_locked,
            verify_face_template,
            verify_voiceprint,
        )

        # 1. Config persistence (0600 private file, never leaks raw key in public_dict)
        with tempfile.TemporaryDirectory() as tmp:
            store = AxisConfigStore(Path(tmp) / "axis-config.json")
            store.config.api_key = "AIzaTestKeyNeverExposed"
            store.config.model = "gemini-2.5-flash-lite"
            store.config.voice_profile = enroll_voice_samples([
                [0.4, 0.7, 0.9, 0.5],
                [0.42, 0.68, 0.91, 0.52],
                [0.39, 0.71, 0.89, 0.49],
            ])
            store.config.face_template = [0.8, 0.6, 0.3, 0.1]
            store.config.auth_mode = "voice_or_face"
            store.config.set_passcode("vortex99")
            store.save()

            reloaded = AxisConfigStore(Path(tmp) / "axis-config.json")
            pub = reloaded.config.public_dict()
            self.assertTrue(pub["has_api_key"])
            self.assertNotIn("api_key", pub)
            self.assertEqual(pub["model"], "gemini-2.5-flash-lite")
            self.assertTrue(pub["voice_enrolled"])
            self.assertTrue(pub["face_enrolled"])
            self.assertTrue(reloaded.config.check_passcode("vortex99"))
            self.assertFalse(reloaded.config.check_passcode("wrong"))

            # 2. Biometric cosine verification (owner passes, stranger rejected)
            ok_v, score_v = verify_voiceprint([0.41, 0.69, 0.90, 0.51], reloaded.config.voice_profile)
            bad_v, _ = verify_voiceprint([0.05, 0.05, 0.10, 0.98], reloaded.config.voice_profile)
            self.assertTrue(ok_v and score_v >= 0.95)
            self.assertFalse(bad_v)

            ok_f, score_f = verify_face_template([0.79, 0.61, 0.31, 0.11], reloaded.config.face_template)
            bad_f, _ = verify_face_template([0.1, 0.2, 0.9, 0.9], reloaded.config.face_template)
            self.assertTrue(ok_f and score_f >= 0.95)
            self.assertFalse(bad_f)

            # 3. Lock Screen prompt policy & SecuritySentinel lockout + away briefing
            self.assertFalse(is_prompt_allowed_while_locked("open Files and show passwords"))
            self.assertTrue(is_prompt_allowed_while_locked("what time is it and security status?"))

            brain = AxisBrain(config_store=reloaded)
            blocked_resp = brain.handle_prompt("open terminal", {"locked": True, "offline_only": True})
            self.assertTrue(blocked_resp.security_alert)
            self.assertEqual(blocked_resp.open_app, "")

            sentinel = SecuritySentinel(max_attempts=3, lockout_seconds=15)
            sentinel.record_failed_attempt("passcode")
            sentinel.record_failed_attempt("passcode")
            a3 = sentinel.record_failed_attempt("passcode")
            self.assertTrue(a3["locked_out"])
            self.assertGreater(a3["lockout_remaining"], 0)
            briefing = sentinel.record_verified_unlock("face_scanner")
            self.assertIn("3 failed unlock attempts", briefing)

            # 4. Stealth Lock Screen: dormant on first-boot Lock Screen BEFORE Axis is configured!
            fresh_bridge = SystemBridge(preview_mode=True)
            fresh_bridge.axis_config_store = AxisConfigStore(Path(tmp) / "unconfigured.json")
            fresh_bridge.set_lock_state(True)
            self.assertFalse(fresh_bridge.axis_state["bg_running"])
            self.assertFalse(fresh_bridge.axis_state["summoned"])

            # 5. Once Axis is configured, stealth Lock Screen Guard activates on Lock Screen (even from Gaming Mode)
            bridge = SystemBridge(preview_mode=True)
            bridge.axis_config_store = reloaded
            bridge.axis_brain = AxisBrain(config_store=reloaded)
            bridge.set_mode("gaming")
            self.assertFalse(bridge.axis_state["bg_running"])
            bridge.set_lock_state(True)
            self.assertTrue(bridge.axis_state["bg_running"])
            self.assertFalse(bridge.axis_state["summoned"])
            # Voice prompt "open face scanner" is allowed while locked; "open Files" stays blocked
            self.assertTrue(is_prompt_allowed_while_locked("open face scanner"))
            # Unverified stranger voice rejected on Lock Screen
            st_bad_voice = bridge.ingest_axis_speech("Hey Axis, security status", speaker_verified=False)
            self.assertTrue(st_bad_voice["security_alert"])
            self.assertTrue(st_bad_voice["summoned"])
            # Wrong passcode triggers security alert; Face Scanner unlocks & delivers away briefing
            ok_pw, _ = bridge.attempt_passcode_unlock("wrong")
            self.assertFalse(ok_pw)
            self.assertTrue(bridge.axis_state["security_alert"])
            ok_face, msg_face = bridge.verify_biometric_unlock("face", is_owner=True)
            self.assertTrue(ok_face)
            self.assertIn("failed unlock attempts", msg_face)

    def test_desktop_icon_scanner_and_clean_workspace(self) -> None:
        from vortex_launcher.app import scan_desktop_items

        with tempfile.TemporaryDirectory() as tmp:
            desk = Path(tmp)
            (desk / "Hello").mkdir()
            (desk / ".hidden").write_text("secret\n", encoding="utf-8")
            (desk / "DemoGame.exe").write_bytes(b"MZ")
            (desk / "Mobile.apk").write_bytes(b"PK")
            (desk / "Tool.AppImage").write_bytes(b"ELF")
            (desk / "README.txt").write_text("hi\n", encoding="utf-8")

            items = scan_desktop_items(desktop_dir=desk, preview=False)
            names = [it["name"] for it in items]
            self.assertNotIn(".hidden", names)
            self.assertEqual(names[0], "Hello")
            by_name = {it["name"]: it for it in items}
            self.assertEqual((by_name["Hello"]["kind"], by_name["Hello"]["icon"]), ("dir", "folder"))
            self.assertEqual((by_name["DemoGame.exe"]["kind"], by_name["DemoGame.exe"]["icon"]), ("run", "steam"))
            self.assertEqual((by_name["Mobile.apk"]["kind"], by_name["Mobile.apk"]["icon"]), ("run", "android"))
            self.assertEqual((by_name["Tool.AppImage"]["kind"], by_name["Tool.AppImage"]["icon"]), ("run", "games"))
            self.assertEqual((by_name["README.txt"]["kind"], by_name["README.txt"]["icon"]), ("file", "files"))

        # Verify both browser preview and Qt6 QML permanently removed the 2 floating desktop widgets
        qml_txt = (REPO_ROOT / "launcher/vortex_launcher/qml/DesktopWorkspace.qml").read_text(encoding="utf-8")
        self.assertNotIn("cartridgeRack", qml_txt)
        self.assertNotIn("gpuGaugeWidget", qml_txt)
        self.assertIn("desktopIconGrid", qml_txt)

        html_txt = (REPO_ROOT / "design/vortexos-os-preview.html").read_text(encoding="utf-8")
        self.assertNotIn("deskCartridges", html_txt)
        self.assertNotIn("gpuGaugeCard", html_txt)
        self.assertIn("desktopIcons", html_txt)

    def test_blender_boot_animation_assets_and_wiring(self) -> None:
        from vortex_launcher.library import asset_uri

        # Verify Blender source + rendered poster, H.264+AAC MP4 & ElevenLabs MP3 exist in design/ and launcher/
        blend_src = REPO_ROOT / "design/assets/boot/vortexos_boot.blend"
        design_poster = REPO_ROOT / "design/assets/boot/vortexos-boot-poster.png"
        design_mp4 = REPO_ROOT / "design/assets/boot/vortexos-boot.mp4"
        design_mp3 = REPO_ROOT / "design/assets/boot/vortexos-boot.mp3"
        launcher_poster = REPO_ROOT / "launcher/vortex_launcher/assets/boot/vortexos-boot-poster.png"
        launcher_mp4 = REPO_ROOT / "launcher/vortex_launcher/assets/boot/vortexos-boot.mp4"
        launcher_mp3 = REPO_ROOT / "launcher/vortex_launcher/assets/boot/vortexos-boot.mp3"

        for asset in (blend_src, design_poster, design_mp4, design_mp3, launcher_poster, launcher_mp4, launcher_mp3):
            self.assertTrue(asset.is_file(), f"Missing boot asset: {asset}")
            self.assertGreater(asset.stat().st_size, 10_000, f"Boot asset unexpectedly small: {asset}")

        mp4_bytes = design_mp4.read_bytes()
        self.assertIn(b"avc1", mp4_bytes, "Boot MP4 missing H.264 video stream")
        self.assertIn(b"mp4a", mp4_bytes, "Boot MP4 missing muxed AAC audio stream")

        self.assertTrue(asset_uri("boot/vortexos-boot-poster.png").startswith("file:///"))
        self.assertTrue(asset_uri("boot/vortexos-boot.mp4").startswith("file:///"))
        self.assertTrue(asset_uri("boot/vortexos-boot.mp3").startswith("file:///"))

        html_txt = (REPO_ROOT / "design/vortexos-os-preview.html").read_text(encoding="utf-8")
        self.assertIn('id="bootVideo"', html_txt)
        self.assertNotIn('id="bootSoundBtn"', html_txt)
        self.assertNotIn('id="bootSkip"', html_txt)
        self.assertIn('id="lnActions"', html_txt)
        self.assertIn('id="lnClose"', html_txt)
        self.assertIn("assets/boot/vortexos-boot.mp4", html_txt)

        qml_txt = (REPO_ROOT / "launcher/vortex_launcher/qml/BootSplash.qml").read_text(encoding="utf-8")
        self.assertIn("vortex.bootPosterUri", qml_txt)
        self.assertIn("vortex.playBootAudio()", qml_txt)
        self.assertNotIn("Skip Boot", qml_txt)
        self.assertNotIn("import QtMultimedia", qml_txt)

    def test_oobe_account_provisioning_and_post_oobe_init_flow(self) -> None:
        from vortex_core.axis import AxisConfigStore, sanitize_username
        from vortex_launcher.system_bridge import SystemBridge

        self.assertEqual(sanitize_username("  Alex Carter!! "), "alexcarter")
        self.assertEqual(sanitize_username("123_Nova-9"), "nova-9")

        with tempfile.TemporaryDirectory() as tmp:
            store = AxisConfigStore(Path(tmp) / "axis-config.json")
            bridge = SystemBridge(preview_mode=True)
            bridge.axis_config_store = store

            ok_empty, _ = bridge.configure_user_account("", "alex", "secret123")
            self.assertFalse(ok_empty)
            ok_short_pw, _ = bridge.configure_user_account("Alex Carter", "alex", "12")
            self.assertFalse(ok_short_pw)

            ok_valid, msg = bridge.configure_user_account("Alex Carter", "Alex_99", "vortex2026")
            self.assertTrue(ok_valid)
            self.assertIn("@alex_99", msg)

            reloaded = AxisConfigStore(Path(tmp) / "axis-config.json").config
            self.assertEqual(reloaded.full_name, "Alex Carter")
            self.assertEqual(reloaded.username, "alex_99")
            self.assertEqual(reloaded.avatar_initials, "AC")
            self.assertTrue(reloaded.oobe_completed)
            self.assertFalse(reloaded.check_passcode("wrongpw"))
            self.assertTrue(reloaded.check_passcode("vortex2026"))

            bridge.set_lock_state(True)
            ok_wrong, _ = bridge.attempt_passcode_unlock("wrongpw")
            self.assertFalse(ok_wrong)
            ok_right, _ = bridge.attempt_passcode_unlock("vortex2026")
            self.assertTrue(ok_right)

        html_txt = (REPO_ROOT / "design/vortexos-os-preview.html").read_text(encoding="utf-8")
        self.assertIn('id="screen-init"', html_txt)
        self.assertIn("VortexOS is being Initialized, Please be patient", html_txt)

        js_txt = (REPO_ROOT / "design/vortexos-os.js").read_text(encoding="utf-8")
        for needle in ("oobeFullName", "oobeUsername", "oobePassword", "oobePasswordConfirm", "runPostOobeInit"):
            self.assertIn(needle, js_txt)

        init_qml = (REPO_ROOT / "launcher/vortex_launcher/qml/InitSplash.qml").read_text(encoding="utf-8")
        self.assertIn("VortexOS is being Initialized, Please be patient", init_qml)
        oobe_qml = (REPO_ROOT / "launcher/vortex_launcher/qml/OobeWizard.qml").read_text(encoding="utf-8")
        self.assertIn("configureOobeAccount", oobe_qml)
        lock_qml = (REPO_ROOT / "launcher/vortex_launcher/qml/LockScreen.qml").read_text(encoding="utf-8")
        self.assertIn("vortex.userInitials", lock_qml)

    def test_axis_vision_hands_and_sheldon_voice_cloning(self) -> None:
        from vortex_core.axis import AxisConfigStore, AxisHandsController, parse_axis_action_plan

        # 1. Verify bundled Sheldon reference WAV, transcript, and audio clips exist across OS, design, and launcher
        for base in (
            REPO_ROOT / "system_files/usr/share/vortexos/voices",
            REPO_ROOT / "design/assets/voices",
            REPO_ROOT / "launcher/vortex_launcher/assets/voices",
        ):
            self.assertTrue((base / "axis-sheldon-ref.wav").is_file(), f"Missing ref WAV in {base}")
            self.assertGreater((base / "axis-sheldon-ref.wav").stat().st_size, 100_000)
            self.assertTrue((base / "axis-sheldon-ref.txt").is_file())
            self.assertTrue((base / "axis-sheldon-hello.mp3").is_file())

        # 2. Verify OS build & systemd/udev packaging for Pocket TTS, ydotool, and grim
        build_sh = (REPO_ROOT / "build_files/build.sh").read_text(encoding="utf-8")
        for pkg in ("ydotool", "grim", "pocket-tts", "vortex-ydotoold.service", "vortex-axis-voice.service"):
            self.assertIn(pkg, build_sh)
        self.assertTrue((REPO_ROOT / "system_files/usr/bin/vortex-axis-voice").is_file())
        self.assertTrue((REPO_ROOT / "system_files/usr/lib/systemd/system/vortex-ydotoold.service").is_file())
        self.assertTrue((REPO_ROOT / "system_files/usr/lib/systemd/system/vortex-axis-voice.service").is_file())
        self.assertTrue((REPO_ROOT / "system_files/usr/lib/udev/rules.d/80-vortex-uinput.rules").is_file())

        # 3. Verify structured Gemini Vision + Hands action-plan parser
        clean, actions = parse_axis_action_plan(
            'Opening Konsole now! [ACTIONS: [{"type":"move","x":300,"y":200},{"type":"click","button":"left"},{"type":"type","text":"neofetch","submit":true}]]'
        )
        self.assertEqual(clean, "Opening Konsole now!")
        self.assertEqual(len(actions), 3)

        # 4. Verify AxisHandsController Wayland ydotool translation + Lock/Mode/Destructive safety guardrails
        ran: list[list[str]] = []
        hands = AxisHandsController(runner=lambda cmd: (ran.append(cmd), (0, "ok"))[1], which=lambda _: "/usr/bin/ydotool")

        ok_lock, _ = hands.execute_action({"type": "click", "button": "left"}, mode="normal", locked=True)
        self.assertFalse(ok_lock)
        ok_game, _ = hands.execute_action({"type": "click", "button": "left"}, mode="gaming", locked=False)
        self.assertFalse(ok_game)
        ok_rm, _ = hands.execute_action({"type": "type", "text": "rm -rf /"}, mode="normal", locked=False)
        self.assertFalse(ok_rm)

        results = hands.execute_plan(actions, mode="normal", locked=False, hands_enabled=True)
        self.assertTrue(all(ok for ok, _ in results))
        self.assertIn(["ydotool", "mousemove", "--absolute", "-x", "300", "-y", "200"], ran)
        self.assertIn(["ydotool", "click", "0xC0"], ran)
        self.assertIn(["ydotool", "type", "--key-delay", "12", "--", "neofetch"], ran)

        ok_key, _ = hands.execute_action({"type": "key", "combo": "Ctrl+K"}, mode="normal", locked=False)
        self.assertTrue(ok_key)
        self.assertIn(["ydotool", "key", "29:1", "37:1", "37:0", "29:0"], ran)

        # 5. Verify AxisConfig persistence of Vision, Hands & Sheldon Voice fields
        with tempfile.TemporaryDirectory() as tmp:
            store = AxisConfigStore(Path(tmp) / "axis-config.json")
            store.config.vision_enabled = False
            store.config.hands_enabled = True
            store.config.voice_cloning_enabled = True
            store.save()
            reloaded = AxisConfigStore(Path(tmp) / "axis-config.json").config
            self.assertFalse(reloaded.vision_enabled)
            self.assertTrue(reloaded.hands_enabled)
            self.assertTrue(reloaded.voice_cloning_enabled)
            self.assertIn("Sheldon", reloaded.voice_sample_name)

    def test_az_audit_kernel_bootc_virtualbox_and_iso_hardening(self) -> None:
        from vortex_core.gpu import GpuDevice, build_gpu_profile
        from vortex_core.mode import ModeController, PowerState, choose_boot_mode

        # 1. VirtualBox / VM GPU must auto-boot to 'normal' (KDE Plasma), never bare-metal DRM gamescope
        vbox = GpuDevice("card0", "0x80ee", "0xbeef", "virtualbox", "vboxvideo", "Virtual GPU (virtualbox)")
        vm_prof = build_gpu_profile([vbox])
        self.assertEqual(vm_prof.topology, "vm-virtual")
        self.assertEqual(vm_prof.env.get("VORTEX_IS_VM"), "1")
        self.assertEqual(vm_prof.env.get("VORTEX_GAMESCOPE_FILTER"), "none")
        self.assertEqual(choose_boot_mode(PowerState(on_ac=True, has_battery=False), gpu_topology="vm-virtual"), "normal")

        # 2. Energy Save brightnessctl must set absolute %, NEVER subtract ('%-') to 0% black screen
        with tempfile.TemporaryDirectory() as tmp:
            ran: list[list[str]] = []
            ctl = ModeController(
                state_path=Path(tmp) / "mode.json",
                sddm_state_path=Path(tmp) / "30-session.conf",
                runner=lambda cmd: (ran.append(cmd), (0, "ok"))[1],
                which=lambda _: "/usr/bin/mock",
            )
            ctl.apply_mode("energysave")
            self.assertIn(["brightnessctl", "--min-value=20", "set", "55%"], ran)
            self.assertNotIn(["brightnessctl", "set", "55%-"], ran)
            self.assertIn(["systemctl", "stop", "--no-block", "vortex-axis-voice.service"], ran)

            ran.clear()
            ctl.apply_mode("normal")
            self.assertIn(["systemctl", "start", "--no-block", "vortex-axis-voice.service"], ran)

        # 3. bootc immutability & Bazzite/Fedora 45 dnf5 safety
        build_sh = (REPO_ROOT / "build_files/build.sh").read_text(encoding="utf-8")
        self.assertNotIn("/opt/vortexos", build_sh)
        self.assertIn("/usr/lib/vortexos/axis-voice-venv", build_sh)
        self.assertIn("/usr/lib/vortexos/site-packages", build_sh)
        self.assertIn("virtualbox-guest-additions", build_sh)
        self.assertIn("--skip-broken", build_sh)
        self.assertIn("install_weak_deps=False", build_sh)
        self.assertIn("terra-*", build_sh)
        self.assertIn("rsms-inter-fonts", build_sh)
        self.assertIn("ID=fedora", build_sh)
        self.assertNotIn("ID=vortexos", build_sh)
        self.assertNotIn("\n    gamescope\n", build_sh)
        self.assertNotIn("\n    mangohud\n", build_sh)

        # 4. SDDM Qt6 theme uses native Qt6 imports (no Qt 2.15 mismatch)
        sddm_qml = (REPO_ROOT / "system_files/usr/share/sddm/themes/vortexos/Main.qml").read_text(encoding="utf-8")
        self.assertNotIn("import QtQuick 2.15", sddm_qml)
        self.assertIn("import QtQuick\n", sddm_qml)

        # 5. Systemd firstboot uses persistent marker (not ConditionFirstBoot), kernel modules + env + tuned safe
        fb_svc = (REPO_ROOT / "system_files/etc/systemd/system/vortex-firstboot.service").read_text(encoding="utf-8")
        self.assertIn("ConditionPathExists=!/var/lib/vortexos/.firstboot-done", fb_svc)
        self.assertNotIn("\nConditionFirstBoot=yes", fb_svc)

        eco_tuned_active = "\n".join(
            ln for ln in (REPO_ROOT / "system_files/etc/tuned/profiles/vortex-energysave/tuned.conf").read_text(encoding="utf-8").splitlines()
            if not ln.strip().startswith("#")
        )
        self.assertNotIn("powersupersave", eco_tuned_active)
        self.assertNotIn("intel_pstate/no_turbo", eco_tuned_active)
        self.assertIn("policy=powersave", eco_tuned_active)

        kmod = (REPO_ROOT / "system_files/etc/modules-load.d/vortexos-kernel.conf").read_text(encoding="utf-8")
        self.assertIn("ntsync", kmod)
        self.assertIn("uinput", kmod)

        env_d = (REPO_ROOT / "system_files/etc/environment.d/90-vortexos.conf").read_text(encoding="utf-8")
        self.assertIn("YDOTOOL_SOCKET=/run/ydotoold/socket", env_d)

        # 6. Bootable ISO workflow & local builder present
        iso_yml = (REPO_ROOT / ".github/workflows/build-iso.yml").read_text(encoding="utf-8")
        self.assertIn("bootc-image-builder", iso_yml)
        self.assertIn("apparmor=unconfined", iso_yml)
        self.assertIn("SHA256SUMS.txt", iso_yml)
        self.assertTrue((REPO_ROOT / "scripts/build-iso-local.sh").is_file())

    def test_real_vm_boot_fixes_plasmalogin_kwin_vm_nonblocking_firstboot_and_voice_cache(self) -> None:
        from vortex_core.gpu import GpuDevice, apply_vm_display_env, build_gpu_profile
        from vortex_core.mode import ModeController

        # 1. VirtualBox VMSVGA (0x15ad) injects VM-safe KWin/Wayland env & plasmalogin/sddm drop-ins; bare metal removes them
        vmsvga = GpuDevice("card0", "0x15ad", "0x0405", "vmware", "vmwgfx", "Virtual GPU (vmware)")
        vm_prof = build_gpu_profile([vmsvga])
        self.assertEqual(vm_prof.env.get("KWIN_DRM_NO_AMS"), "1")
        self.assertEqual(vm_prof.env.get("KWIN_DRM_USE_MODIFIERS"), "0")
        self.assertEqual(vm_prof.env.get("GALLIUM_DRIVER"), "llvmpipe")

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            env_file = tmp_path / "95-vortexos-vm.conf"
            run_sd = tmp_path / "systemd"
            self.assertTrue(apply_vm_display_env(vm_prof, env_d_path=env_file, systemd_run_dir=run_sd, reload_systemd=False))
            self.assertIn("KWIN_DRM_NO_AMS=1", env_file.read_text(encoding="utf-8"))
            self.assertTrue((run_sd / "plasmalogin.service.d" / "10-vortex-vm.conf").is_file())
            self.assertTrue((run_sd / "sddm.service.d" / "10-vortex-vm.conf").is_file())

            # Bare metal Intel Iris Xe must cleanly remove stale VM env workarounds
            intel = GpuDevice("card0", "0x8086", "0x9a49", "intel", "i915", "Intel Iris Xe", "/dev/dri/renderD128", True, True)
            self.assertFalse(apply_vm_display_env(build_gpu_profile([intel]), env_d_path=env_file, systemd_run_dir=run_sd, reload_systemd=False))
            self.assertFalse(env_file.exists())

        # 2. Fedora 44/45 Plasma Login Manager + SDDM dual session sync
        self.assertTrue((REPO_ROOT / "system_files/etc/plasmalogin.conf.d/10-vortexos-base.conf").is_file())
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            sddm_p = tmp_path / "sddm.conf"
            plm_p = tmp_path / "plasmalogin.conf"
            ctl = ModeController(
                state_path=tmp_path / "mode.json",
                sddm_state_path=sddm_p,
                plasmalogin_state_path=plm_p,
                runner=lambda cmd: (0, "ok"),
                which=lambda _: "/usr/bin/mock",
            )
            ctl.apply_mode("normal")
            self.assertIn("Session=plasma.desktop", sddm_p.read_text(encoding="utf-8"))
            self.assertIn("Session=plasma.desktop", plm_p.read_text(encoding="utf-8"))

        # 3. Fast non-blocking firstboot (<1s) + background Flatpak preinstaller service
        fb_svc = (REPO_ROOT / "system_files/etc/systemd/system/vortex-firstboot.service").read_text(encoding="utf-8")
        fb_sh = (REPO_ROOT / "system_files/usr/bin/vortex-firstboot").read_text(encoding="utf-8")
        fp_svc = (REPO_ROOT / "system_files/etc/systemd/system/vortex-flatpak-preinstall.service").read_text(encoding="utf-8")
        self.assertIn("Before=display-manager.service", fb_svc)
        self.assertNotIn("flatpak install", fb_sh)
        self.assertIn("plasmalogin.conf.d", fb_sh)
        self.assertIn("After=graphical.target", fp_svc)
        self.assertTrue((REPO_ROOT / "system_files/usr/bin/vortex-flatpak-preinstall").is_file())
        self.assertTrue((REPO_ROOT / "system_files/etc/xdg/autostart/vortex-launcher-firstboot.desktop").is_file())

        # 4. Axis voice daemon honors VORTEX_AXIS_VOICE_CACHE & sets writable HOME/HF_HOME in systemd
        voice_svc = (REPO_ROOT / "system_files/usr/lib/systemd/system/vortex-axis-voice.service").read_text(encoding="utf-8")
        voice_py = (REPO_ROOT / "system_files/usr/bin/vortex-axis-voice").read_text(encoding="utf-8")
        self.assertIn("Environment=HOME=/var/lib/vortexos/axis-voice", voice_svc)
        self.assertIn("Environment=HF_HOME=/var/cache/vortexos/axis-voice/hf", voice_svc)
        self.assertIn("VORTEX_AXIS_VOICE_CACHE", voice_py)

        # 5. Plymouth ASCII separator (no missing Unicode middle-dot box), xcb-util-cursor, MOTD, masked fedora flatpak repo
        ply = (REPO_ROOT / "system_files/usr/share/vortexos/plymouth/vortexos/vortexos.script").read_text(encoding="utf-8")
        self.assertNotIn("\u00b7", ply)
        build_sh = (REPO_ROOT / "build_files/build.sh").read_text(encoding="utf-8")
        self.assertIn("xcb-util-cursor", build_sh)
        self.assertIn("flatpak-add-fedora-repos.service", build_sh)
        self.assertIn("vortex-flatpak-preinstall.service", build_sh)
        self.assertIn("bazzite-announcement.desktop", build_sh)
        self.assertIn("bazzite-portal.desktop", build_sh)
        self.assertTrue((REPO_ROOT / "system_files/etc/profile.d/90-vortexos-motd.sh").is_file())
        self.assertTrue((REPO_ROOT / "system_files/usr/share/icons/hicolor/scalable/apps/vortexos.svg").is_file())

        # 6. No unguarded bluetoothctl hang or shallow-path parents[3] crash on real Linux /usr/bin
        periph_src = (REPO_ROOT / "system_files/usr/lib/vortexos/vortex_core/peripherals.py").read_text(encoding="utf-8")
        self.assertIn("stdin=subprocess.DEVNULL", periph_src)
        self.assertIn("timeout=2", periph_src)
        self.assertNotIn("DEFAULT_REF_CANDIDATES =", voice_py)
        self.assertIn("len(parents) > 3", voice_py)

    def test_aether_qml_shell_3d_plymouth_fastboot_and_voice_venv(self) -> None:
        import re

        # 1. Zero fractional strict-int QML assignments & zero illegal '}; Object' semicolons
        qml_dir = REPO_ROOT / "launcher" / "vortex_launcher" / "qml"
        strict_pat = re.compile(r"\b(font\.pixelSize|border\.width)\s*:\s*[^;\n]*\b[0-9]+\.[0-9]+\b")
        semi_obj_pat = re.compile(r"\};\s*[A-Z]")
        for qml_file in sorted(qml_dir.glob("*.qml")):
            text = qml_file.read_text(encoding="utf-8")
            self.assertIsNone(strict_pat.search(text), f"Strict Qt6 int float found in {qml_file.name}")
            self.assertIsNone(semi_obj_pat.search(text), f"Illegal '}}; Object' semicolon in {qml_file.name}")

        # 2. Aether Tactile Desktop Workspace + 3D Perspective Cover-Flow Gaming Console
        desk_qml = (qml_dir / "DesktopWorkspace.qml").read_text(encoding="utf-8")
        gm_qml = (qml_dir / "GamingConsole.qml").read_text(encoding="utf-8")
        app_py = (REPO_ROOT / "launcher/vortex_launcher/app.py").read_text(encoding="utf-8")
        autostart = (REPO_ROOT / "system_files/etc/xdg/autostart/vortex-launcher-firstboot.desktop").read_text(encoding="utf-8")
        self.assertIn("id: radialWheel", desk_qml)
        self.assertIn("Qt.RightButton", desk_qml)
        self.assertIn("Math.exp(-(dist * dist) / (2.0 * 72.0 * 72.0))", desk_qml)
        self.assertIn("id: dockHover", desk_qml)
        self.assertIn("id: gmHeroImg", gm_qml)
        self.assertIn("axis { x: 0; y: 1; z: 0 }", gm_qml)
        self.assertIn("GAMESCOPE · scx_lavd · /dev/ntsync", gm_qml)
        self.assertIn("--desktop-shell", app_py)
        self.assertIn("def runShellCommand", app_py)
        self.assertIn("def launchNativeApp", app_py)
        self.assertIn("--desktop-shell", autostart)

        # 2b. Linux desktop game scanner skips VortexOS/Steam/system utilities & NoDisplay=true
        from vortex_launcher.library import discover_linux_desktop_games
        with tempfile.TemporaryDirectory() as tmp:
            app_dir = Path(tmp)
            (app_dir / "vortex-launcher.desktop").write_text("[Desktop Entry]\nName=VortexOS\nExec=vortex-launcher\nCategories=Game;\n", encoding="utf-8")
            (app_dir / "steam-big-picture.desktop").write_text("[Desktop Entry]\nName=Steam Big Picture Mode\nExec=steam\nCategories=Game;\n", encoding="utf-8")
            (app_dir / "hidden-tool.desktop").write_text("[Desktop Entry]\nName=Hidden\nExec=foo\nNoDisplay=true\nCategories=Game;\n", encoding="utf-8")
            (app_dir / "supertuxkart.desktop").write_text("[Desktop Entry]\nName=SuperTuxKart\nExec=supertuxkart\nCategories=Game;\n", encoding="utf-8")
            found_lnx = discover_linux_desktop_games([app_dir])
            self.assertEqual([g.title for g in found_lnx], ["SuperTuxKart"])

        # 3. Blender 3D Plymouth animation (68 PNG frames + fullscreen cover scaling + early-boot ALSA WAV + dracut --include)
        ply_dir = REPO_ROOT / "system_files/usr/share/vortexos/plymouth/vortexos"
        frames = sorted(ply_dir.glob("frame-*.png"))
        self.assertEqual(len(frames), 68)
        self.assertTrue(frames[0].read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
        ply_script = (ply_dir / "vortexos.script").read_text(encoding="utf-8")
        self.assertIn("FRAME_COUNT = 68", ply_script)
        self.assertIn(".Scale(target_w, target_h)", ply_script)

        boot_wav_sys = REPO_ROOT / "system_files/usr/share/vortexos/boot/vortexos-boot.wav"
        boot_wav_ui = REPO_ROOT / "launcher/vortex_launcher/assets/boot/vortexos-boot.wav"
        self.assertTrue(boot_wav_sys.is_file() and boot_wav_sys.read_bytes().startswith(b"RIFF"))
        self.assertTrue(boot_wav_ui.is_file() and boot_wav_ui.read_bytes().startswith(b"RIFF"))
        boot_snd_sh = (REPO_ROOT / "system_files/usr/bin/vortex-boot-sound").read_text(encoding="utf-8")
        boot_snd_svc = (REPO_ROOT / "system_files/etc/systemd/system/vortex-boot-sound.service").read_text(encoding="utf-8")
        self.assertIn("aplay", boot_snd_sh)
        self.assertIn("Type=simple", boot_snd_svc)
        self.assertIn("vortexos-boot.wav", app_py)

        # 4. Fast-boot masks, greenboot instant-pass drop-in, power-boot timeout, --no-block, and venv abspath fix
        build_sh = (REPO_ROOT / "build_files/build.sh").read_text(encoding="utf-8")
        for svc in (
            "bazzite-hardware-setup.service",
            "input-remapper.service",
            "fedora-atomic-desktop-mandb-update.service",
            "NetworkManager-wait-online.service",
        ):
            self.assertIn(f"systemctl mask {svc}", build_sh)
        self.assertIn("--include /usr/share/plymouth/themes/vortexos", build_sh)

        gb_dropin = (REPO_ROOT / "system_files/etc/systemd/system/greenboot-healthcheck.service.d/10-vortex-fast.conf").read_text(encoding="utf-8")
        self.assertIn("ExecStart=/usr/bin/true", gb_dropin)
        self.assertIn("TimeoutStartSec=15s", (REPO_ROOT / "system_files/etc/systemd/system/vortex-power-boot.service").read_text(encoding="utf-8"))
        mode_py = (REPO_ROOT / "system_files/usr/lib/vortexos/vortex_core/mode.py").read_text(encoding="utf-8")
        self.assertIn("--no-block", mode_py)
        self.assertIn("timeout=8", mode_py)
        voice_py = (REPO_ROOT / "system_files/usr/bin/vortex-axis-voice").read_text(encoding="utf-8")
        self.assertIn("os.path.abspath(sys.executable) != str(_VENV_PY)", voice_py)


if __name__ == "__main__":
    unittest.main()
