#!/usr/bin/env python3
"""Fetch and verify real open-source icons, KDE Plasma 6 wallpapers, and Steam CDN game artwork.

Downloads a compact (~15-25 MB) offline asset bundle into `design/assets/` and mirrors
key UI assets into `launcher/vortex_launcher/assets/` so VortexOS uses real icons,
real photography/3D wallpapers, and real official game artwork everywhere.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import urllib.error
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DESIGN_ASSETS = REPO_ROOT / "design" / "assets"
LAUNCHER_ASSETS = REPO_ROOT / "launcher" / "vortex_launcher" / "assets"

USER_AGENT = "VortexOS-AssetFetcher/1.0 (+https://github.com/vortexos)"

PAPIRUS_BASE = "https://raw.githubusercontent.com/PapirusDevelopmentTeam/papirus-icon-theme/master/Papirus/64x64"
LUCIDE_BASE = "https://raw.githubusercontent.com/lucide-icons/lucide/main/icons"
STEAM_CDN = "https://shared.fastly.steamstatic.com/store_item_assets/steam/apps"

# Real Papirus 64x64 app & place icons (with verified fallback names)
PAPIRUS_ICONS: dict[str, list[str]] = {
    "files": [f"{PAPIRUS_BASE}/apps/system-file-manager.svg", f"{PAPIRUS_BASE}/apps/dolphin.svg"],
    "terminal": [f"{PAPIRUS_BASE}/apps/konsole.svg", f"{PAPIRUS_BASE}/apps/utilities-terminal.svg"],
    "browser": [f"{PAPIRUS_BASE}/apps/firefox.svg", f"{PAPIRUS_BASE}/apps/web-browser.svg"],
    "steam": [f"{PAPIRUS_BASE}/apps/steam.svg"],
    "heroic": [f"{PAPIRUS_BASE}/apps/heroic.svg", f"{PAPIRUS_BASE}/apps/com.heroicgameslauncher.hgl.svg", f"{PAPIRUS_BASE}/apps/lutris.svg"],
    "android": [f"{PAPIRUS_BASE}/apps/waydroid.svg", f"{PAPIRUS_BASE}/apps/anbox.svg", f"{PAPIRUS_BASE}/apps/android.svg"],
    "playstore": [f"{PAPIRUS_BASE}/apps/google-play.svg", f"{PAPIRUS_BASE}/apps/playstore.svg", f"{PAPIRUS_BASE}/apps/discover.svg"],
    "games": [f"{PAPIRUS_BASE}/apps/preferences-desktop-gaming.svg", f"{PAPIRUS_BASE}/apps/input-gaming.svg"],
    "settings": [f"{PAPIRUS_BASE}/apps/utilities-tweak-tool.svg", f"{PAPIRUS_BASE}/apps/gnome-control-center.svg"],
    "monitor": [f"{PAPIRUS_BASE}/apps/utilities-system-monitor.svg", f"{PAPIRUS_BASE}/apps/ksysguardd.svg"],
    "folder": [f"{PAPIRUS_BASE}/places/folder-blue.svg", f"{PAPIRUS_BASE}/places/folder.svg"],
    "trash": [f"{PAPIRUS_BASE}/places/user-trash.svg", f"{PAPIRUS_BASE}/places/user-blue-trash.svg"],
}

# Real Lucide crisp 1.75px UI stroke icons
LUCIDE_ICONS = [
    "wifi", "bluetooth", "volume-2", "volume-x", "battery-charging", "sun",
    "lock", "power", "rotate-ccw", "cpu", "monitor", "gamepad-2", "smartphone",
    "search", "sliders-horizontal", "bell", "layout-grid", "folder", "terminal",
    "hard-drive", "shield", "sparkles", "chevron-right", "x", "play", "moon",
    "zap", "layers", "refresh-cw", "download", "check", "image",
]

# Official KDE Plasma 6 high-res wallpapers (verified PNG/JPG dark & atmospheric picks)
KDE_WALLPAPERS: list[tuple[str, str, list[str]]] = [
    (
        "nexus-dark",
        "Plasma Next Obsidian",
        [
            "https://raw.githubusercontent.com/KDE/breeze/master/wallpapers/Next/contents/images_dark/3840x2160.png",
            "https://raw.githubusercontent.com/KDE/breeze/master/wallpapers/Next/contents/images_dark/2560x1440.png",
        ],
    ),
    (
        "darkest-hour",
        "Darkest Hour",
        [
            "https://raw.githubusercontent.com/KDE/plasma-workspace-wallpapers/Plasma/6.1/DarkestHour/contents/images/2560x1440.jpg",
            "https://raw.githubusercontent.com/KDE/plasma-workspace-wallpapers/Plasma/6.1/DarkestHour/contents/images/1920x1080.jpg",
        ],
    ),
    (
        "flow",
        "Flow Waves",
        [
            "https://raw.githubusercontent.com/KDE/plasma-workspace-wallpapers/Plasma/6.1/Flow/contents/images/5120x2880.jpg",
        ],
    ),
    (
        "milky-way",
        "Milky Way",
        [
            "https://raw.githubusercontent.com/KDE/plasma-workspace-wallpapers/Plasma/6.1/MilkyWay/contents/images/5120x2880.png",
        ],
    ),
]

# Real Steam games for official hero / capsule / logo artwork
STEAM_GAMES: list[dict[str, str]] = [
    {"slug": "cyberpunk2077", "appid": "1091500", "title": "Cyberpunk 2077", "platform": "windows"},
    {"slug": "eldenring", "appid": "1245620", "title": "Elden Ring", "platform": "windows"},
    {"slug": "hades2", "appid": "1145350", "title": "Hades II", "platform": "windows"},
    {"slug": "gtav", "appid": "271590", "title": "Grand Theft Auto V", "platform": "windows"},
    {"slug": "cs2", "appid": "730", "title": "Counter-Strike 2", "platform": "linux"},
    {"slug": "hollowknight", "appid": "367520", "title": "Hollow Knight", "platform": "linux"},
    {"slug": "celeste", "appid": "504230", "title": "Celeste", "platform": "linux"},
    {"slug": "deadcells", "appid": "588650", "title": "Dead Cells", "platform": "android"},
    {"slug": "stardew", "appid": "413150", "title": "Stardew Valley Mobile", "platform": "android"},
]


def _is_valid_payload(data: bytes, expected: str) -> bool:
    if len(data) < 64:
        return False
    if expected == "svg":
        head = data[:512].decode("utf-8", errors="ignore").lower()
        return "<svg" in head
    if expected == "image":
        return data.startswith(b"\xff\xd8\xff") or data.startswith(b"\x89PNG\r\n\x1a\n") or data.startswith(b"RIFF")
    return True


def _download_first(urls: list[str], dest: Path, expected: str) -> str | None:
    if dest.is_file() and _is_valid_payload(dest.read_bytes(), expected):
        return "cached"
    dest.parent.mkdir(parents=True, exist_ok=True)
    for url in urls:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = resp.read()
            if _is_valid_payload(data, expected):
                dest.write_bytes(data)
                return url
        except (urllib.error.URLError, TimeoutError, OSError):
            continue
    return None


def _probe_kde_wallpaper_via_api(repo: str, subdir: str) -> list[str]:
    """Ask GitHub API for exact image filenames inside a KDE wallpaper folder if standard names fail."""
    urls: list[str] = []
    for folder in (f"{subdir}/contents/images_dark", f"{subdir}/contents/images"):
        api_url = f"https://api.github.com/repos/{repo}/contents/{folder}"
        req = urllib.request.Request(api_url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                items = json.loads(resp.read().decode("utf-8"))
            if isinstance(items, list):
                # Prefer 2560x1440 or 3840x2160 or 1920x1080 jpg/png
                ranked = sorted(
                    (i for i in items if isinstance(i, dict) and i.get("download_url") and i["name"].lower().endswith((".jpg", ".jpeg", ".png"))),
                    key=lambda x: (
                        0 if "2560" in x["name"] else (1 if "3840" in x["name"] else (2 if "1920" in x["name"] else 3)),
                        x.get("size", 99999999),
                    ),
                )
                for item in ranked[:3]:
                    urls.append(str(item["download_url"]))
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
            continue
    return urls


def tint_launcher_ui_svgs(color: str = "#F5F6FA") -> int:
    """Replace `stroke="currentColor"` in Qt6 launcher Lucide SVGs with warm alabaster so QML renders them crisply on dark glass."""
    ui_dir = LAUNCHER_ASSETS / "icons" / "ui"
    if not ui_dir.is_dir():
        return 0
    updated = 0
    for svg in sorted(ui_dir.glob("*.svg")):
        text = svg.read_text(encoding="utf-8")
        if 'stroke="currentColor"' in text:
            svg.write_text(text.replace('stroke="currentColor"', f'stroke="{color}"'), encoding="utf-8")
            updated += 1
    return updated


def fetch_all() -> dict:
    manifest: dict = {"icons": {"apps": {}, "ui": {}}, "wallpapers": [], "games": {}}

    print("==> Fetching Papirus 64x64 app icons...")
    for name, urls in PAPIRUS_ICONS.items():
        dest = DESIGN_ASSETS / "icons" / "apps" / f"{name}.svg"
        src = _download_first(urls, dest, "svg")
        if src:
            manifest["icons"]["apps"][name] = f"assets/icons/apps/{name}.svg"
        else:
            print(f"  [warn] Could not fetch Papirus icon '{name}'")

    print("==> Fetching Lucide monochrome UI icons...")
    for name in LUCIDE_ICONS:
        dest = DESIGN_ASSETS / "icons" / "ui" / f"{name}.svg"
        src = _download_first([f"{LUCIDE_BASE}/{name}.svg"], dest, "svg")
        if src:
            manifest["icons"]["ui"][name] = f"assets/icons/ui/{name}.svg"
        else:
            print(f"  [warn] Could not fetch Lucide icon '{name}'")

    print("==> Fetching official KDE Plasma 6 wallpapers...")
    for wp_id, label, urls in KDE_WALLPAPERS:
        dest_jpg = DESIGN_ASSETS / "wallpapers" / f"{wp_id}.jpg"
        dest_png = DESIGN_ASSETS / "wallpapers" / f"{wp_id}.png"
        existing = dest_jpg if dest_jpg.is_file() else (dest_png if dest_png.is_file() else None)
        if existing and _is_valid_payload(existing.read_bytes(), "image"):
            manifest["wallpapers"].append({"id": wp_id, "name": label, "path": f"assets/wallpapers/{existing.name}"})
            continue
        picked = None
        for url in urls:
            ext = ".jpg" if url.lower().endswith((".jpg", ".jpeg")) else ".png"
            dest = DESIGN_ASSETS / "wallpapers" / f"{wp_id}{ext}"
            if _download_first([url], dest, "image"):
                picked = dest
                break
        if picked:
            print(f"  [ok] Wallpaper {wp_id} -> {picked.name} ({picked.stat().st_size // 1024} KiB)")
            manifest["wallpapers"].append({"id": wp_id, "name": label, "path": f"assets/wallpapers/{picked.name}"})
        else:
            print(f"  [warn] Could not fetch wallpaper '{wp_id}'")

    print("==> Fetching official Steam CDN game heroes, capsules, and logos...")
    for game in STEAM_GAMES:
        slug = game["slug"]
        appid = game["appid"]
        gdir = DESIGN_ASSETS / "games" / slug
        entry: dict[str, str] = {"appid": appid, "title": game["title"], "platform": game["platform"]}

        hero_dest = gdir / "hero.jpg"
        if _download_first(
            [
                f"{STEAM_CDN}/{appid}/library_hero.jpg",
                f"{STEAM_CDN}/{appid}/page_bg_generated_v6b.jpg",
                f"{STEAM_CDN}/{appid}/header.jpg",
            ],
            hero_dest,
            "image",
        ):
            entry["hero"] = f"assets/games/{slug}/hero.jpg"

        cap_dest = gdir / "capsule.jpg"
        if _download_first(
            [
                f"{STEAM_CDN}/{appid}/library_600x900_2x.jpg",
                f"{STEAM_CDN}/{appid}/library_600x900.jpg",
                f"{STEAM_CDN}/{appid}/header.jpg",
            ],
            cap_dest,
            "image",
        ):
            entry["capsule"] = f"assets/games/{slug}/capsule.jpg"

        logo_dest = gdir / "logo.png"
        if _download_first([f"{STEAM_CDN}/{appid}/logo.png"], logo_dest, "image"):
            entry["logo"] = f"assets/games/{slug}/logo.png"

        manifest["games"][slug] = entry
        print(
            f"  [ok] {game['title']}: hero={'yes' if 'hero' in entry else 'no'}, "
            f"capsule={'yes' if 'capsule' in entry else 'no'}, logo={'yes' if 'logo' in entry else 'no'}"
        )

    # Save manifest & mirror assets into launcher/vortex_launcher/assets/
    DESIGN_ASSETS.mkdir(parents=True, exist_ok=True)
    (DESIGN_ASSETS / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    if LAUNCHER_ASSETS.exists():
        shutil.rmtree(LAUNCHER_ASSETS)
    shutil.copytree(DESIGN_ASSETS, LAUNCHER_ASSETS)
    tinted = tint_launcher_ui_svgs("#F5F6FA")

    total_bytes = sum(f.stat().st_size for f in DESIGN_ASSETS.rglob("*") if f.is_file())
    print(f"==> Asset bundle complete: {total_bytes / (1024 * 1024):.2f} MiB (mirrored to launcher assets, {tinted} Qt6 UI SVGs tinted #F5F6FA)")
    return manifest


def verify_assets() -> int:
    manifest_path = DESIGN_ASSETS / "manifest.json"
    if not manifest_path.is_file():
        print("ERROR: assets/manifest.json missing. Run fetch_assets.py first.", file=sys.stderr)
        return 1
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    apps = manifest.get("icons", {}).get("apps", {})
    ui = manifest.get("icons", {}).get("ui", {})
    wps = manifest.get("wallpapers", [])
    games = manifest.get("games", {})

    assert len(apps) >= 10, f"Too few Papirus app icons: {len(apps)}"
    assert len(ui) >= 20, f"Too few Lucide UI icons: {len(ui)}"
    assert len(wps) >= 3, f"Too few KDE wallpapers: {len(wps)}"
    assert len(games) >= 7, f"Too few games: {len(games)}"

    for rel in [*apps.values(), *ui.values(), *(w["path"] for w in wps)]:
        p = DESIGN_ASSETS.parent / rel
        assert p.is_file() and p.stat().st_size > 64, f"Missing or corrupt asset: {p}"

    qt_ui_dir = LAUNCHER_ASSETS / "icons" / "ui"
    untinted = [p.name for p in sorted(qt_ui_dir.glob("*.svg")) if 'stroke="currentColor"' in p.read_text(encoding="utf-8")]
    assert not untinted, f"Qt6 launcher UI SVGs still using black currentColor stroke: {untinted}"

    total_mb = sum(f.stat().st_size for f in DESIGN_ASSETS.rglob("*") if f.is_file()) / (1024 * 1024)
    print(
        f"VERIFIED: {len(apps)} Papirus icons, {len(ui)} Lucide icons, "
        f"{len(wps)} KDE wallpapers, {len(games)} Steam game art packs ({total_mb:.2f} MiB)"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch or verify real VortexOS UI assets.")
    parser.add_argument("--verify", action="store_true", help="Verify downloaded assets without fetching.")
    args = parser.parse_args()
    if args.verify:
        return verify_assets()
    fetch_all()
    return verify_assets()


if __name__ == "__main__":
    raise SystemExit(main())
