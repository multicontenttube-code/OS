"""Unified 3-Platform Game Library (Windows, Linux, Android) for VortexOS.

Discovers games across Steam (.acf), Heroic (Epic/GOG/Amazon), native Linux .desktop
entries, Waydroid Android packages, and user-added standalone .exe / binary / .apk titles.
Automatically resolves local real Steam CDN artwork (hero.jpg, capsule.jpg, logo.png)
from `vortex_launcher/assets/` when present, with deterministic procedural fallback.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path

ASSETS_DIR = Path(__file__).resolve().parent / "assets"

PLATFORM_META: dict[str, tuple[str, str, str]] = {
    "windows": ("Windows", "Proton + ntsync", "#60A5FA"),
    "linux": ("Linux", "Native Vulkan", "#FBBF24"),
    "android": ("Android", "Waydroid 3D", "#34D399"),
}

ART_MOTIFS = ("ring", "peak", "wing", "wave", "grid", "mono", "node")

ART_PALETTE_BY_PLATFORM: dict[str, tuple[str, ...]] = {
    "windows": ("#4633B8", "#9A3B55", "#1E6E9C", "#5B248C"),
    "linux": ("#12646B", "#7A5520", "#5B248C", "#2A5E7A"),
    "android": ("#197052", "#A14B32", "#2D4C9E", "#6E3580"),
}


def asset_uri(rel_path: str) -> str:
    """Resolve a path relative to `vortex_launcher/assets` into a file:/// URI if present."""
    clean = rel_path.removeprefix("assets/")
    candidate = ASSETS_DIR / clean
    if candidate.is_file():
        return candidate.resolve().as_uri()
    return ""


def load_asset_manifest() -> dict:
    manifest_file = ASSETS_DIR / "manifest.json"
    if manifest_file.is_file():
        try:
            return json.loads(manifest_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            pass
    return {"icons": {"apps": {}, "ui": {}}, "wallpapers": [], "games": {}}


def fetch_cover_art_for_title(title: str, slug: str, timeout: int = 8) -> bool:
    """Query Steam's public StoreSearch API to auto-fetch hero/capsule/logo art for custom games."""
    import urllib.error
    import urllib.parse
    import urllib.request

    if not title.strip():
        return False
    query = urllib.parse.quote(title.strip())
    search_url = f"https://store.steampowered.com/api/storesearch/?term={query}&l=english&cc=US"
    req = urllib.request.Request(search_url, headers={"User-Agent": "VortexOS/0.1"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        items = payload.get("items") or []
        if not items:
            return False
        appid = str(items[0].get("id") or "")
        if not appid:
            return False
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError):
        return False

    cdn = f"https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/{appid}"
    out_dir = ASSETS_DIR / "games" / slug
    out_dir.mkdir(parents=True, exist_ok=True)
    fetched_any = False
    for fname, candidates in (
        ("hero.jpg", [f"{cdn}/library_hero.jpg", f"{cdn}/header.jpg"]),
        ("capsule.jpg", [f"{cdn}/library_600x900_2x.jpg", f"{cdn}/library_600x900.jpg", f"{cdn}/header.jpg"]),
        ("logo.png", [f"{cdn}/logo.png"]),
    ):
        for url in candidates:
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "VortexOS/0.1"}), timeout=timeout) as r:
                    blob = r.read()
                if len(blob) > 512:
                    (out_dir / fname).write_bytes(blob)
                    fetched_any = True
                    break
            except (urllib.error.URLError, TimeoutError, OSError):
                continue
    return fetched_any


def pick_art_style(seed: str, platform: str) -> tuple[str, str]:
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    motif = ART_MOTIFS[digest[0] % len(ART_MOTIFS)]
    palette = ART_PALETTE_BY_PLATFORM.get(platform, ART_PALETTE_BY_PLATFORM["windows"])
    color = palette[digest[1] % len(palette)]
    return motif, color


@dataclass
class GameEntry:
    id: str
    title: str
    platform: str
    source: str
    runtime_badge: str
    target: str
    accent: str = "#60A5FA"
    subtitle: str = ""
    art_motif: str = "grid"
    art_color: str = "#4633B8"
    asset_slug: str = ""

    def to_dict(self) -> dict:
        data = asdict(self)
        label, _, dot_color = PLATFORM_META.get(self.platform, ("Game", self.runtime_badge, "#6E7BF2"))
        data["platform_label"] = label
        data["platform_color"] = dot_color
        slug = self.asset_slug
        data["hero_uri"] = asset_uri(f"games/{slug}/hero.jpg") if slug else ""
        data["capsule_uri"] = asset_uri(f"games/{slug}/capsule.jpg") if slug else ""
        data["logo_uri"] = asset_uri(f"games/{slug}/logo.png") if slug else ""
        return data


PREVIEW_GAMES: list[GameEntry] = [
    GameEntry("win-cyberpunk", "Cyberpunk 2077", "windows", "steam", "Proton + ntsync", "steam://rungameid/1091500", "#60A5FA", "Steam · DX12 -> VKD3D", "ring", "#4633B8", "cyberpunk2077"),
    GameEntry("win-eldenring", "Elden Ring", "windows", "steam", "Proton + ntsync", "steam://rungameid/1245620", "#60A5FA", "Steam · DX12 -> VKD3D", "peak", "#7A5520", "eldenring"),
    GameEntry("win-hades2", "Hades II", "windows", "standalone", "umu + GE-Proton", "/home/gamer/Games/Hades2/Hades2.exe", "#60A5FA", "Standalone .exe · Isolated Prefix", "wing", "#9A3B55", "hades2"),
    GameEntry("win-gtav", "Grand Theft Auto V", "windows", "heroic", "Heroic · DXVK", "heroic://launch/gtav", "#60A5FA", "Heroic / Epic · DX11", "wave", "#1E6E9C", "gtav"),
    GameEntry("lnx-cs2", "Counter-Strike 2", "linux", "steam", "Native Vulkan", "steam://rungameid/730", "#FBBF24", "Native Linux ELF", "grid", "#12646B", "cs2"),
    GameEntry("lnx-hollow", "Hollow Knight", "linux", "native", "Native OpenGL", "/home/gamer/Games/HollowKnight/hollow_knight.x86_64", "#FBBF24", "Native Linux · 100% Offline", "mono", "#7A5520", "hollowknight"),
    GameEntry("lnx-celeste", "Celeste", "linux", "native", "Native Linux", "/home/gamer/Games/Celeste/Celeste", "#FBBF24", "Native Linux · 5 W Eco", "peak", "#5B248C", "celeste"),
    GameEntry("and-deadcells", "Dead Cells", "android", "waydroid", "Waydroid 3D · Gamepad", "com.playdigious.deadcells.mobile", "#34D399", "Waydroid GAPPS · Iris Xe 3D", "node", "#A14B32", "deadcells"),
    GameEntry("and-stardew", "Stardew Valley Mobile", "android", "waydroid", "Waydroid 3D · Touch", "com.chucklefish.stardewvalley", "#34D399", "Play Store APK · xtmapper", "wave", "#197052", "stardew"),
]


def parse_steam_acf(content: str) -> tuple[str, str] | None:
    app_match = re.search(r'"appid"\s+"(\d+)"', content)
    name_match = re.search(r'"name"\s+"([^"]+)"', content)
    if not app_match or not name_match:
        return None
    name = name_match.group(1)
    if any(skip in name.lower() for skip in ("proton", "steam linux runtime", "steamworks common")):
        return None
    return app_match.group(1), name


def discover_steam_games(steamapps_dirs: list[Path] | None = None) -> list[GameEntry]:
    dirs = steamapps_dirs or [
        Path.home() / ".local" / "share" / "Steam" / "steamapps",
        Path.home() / ".steam" / "root" / "steamapps",
    ]
    found: dict[str, GameEntry] = {}
    for sdir in dirs:
        if not sdir.is_dir():
            continue
        for acf in sorted(sdir.glob("appmanifest_*.acf")):
            parsed = parse_steam_acf(acf.read_text(encoding="utf-8", errors="ignore"))
            if not parsed:
                continue
            appid, title = parsed
            is_windows = (sdir / "compatdata" / appid).exists()
            platform = "windows" if is_windows else "linux"
            motif, color = pick_art_style(f"steam-{appid}-{title}", platform)
            found[appid] = GameEntry(
                id=f"steam-{appid}",
                title=title,
                platform=platform,
                source="steam",
                runtime_badge="Proton + ntsync" if is_windows else "Native Vulkan",
                target=f"steam://rungameid/{appid}",
                accent=PLATFORM_META[platform][2],
                subtitle=f"Steam AppID {appid}",
                art_motif=motif,
                art_color=color,
            )
    return list(found.values())


def discover_heroic_games(installed_json: Path | None = None) -> list[GameEntry]:
    candidates = (
        [installed_json]
        if installed_json
        else [
            Path.home() / ".config" / "heroic" / "legendaryConfig" / "legendary" / "installed.json",
            Path.home() / ".var" / "app" / "com.heroicgameslauncher.hgl" / "config" / "heroic" / "legendaryConfig" / "legendary" / "installed.json",
        ]
    )
    entries: list[GameEntry] = []
    for path in candidates:
        if not path or not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(data, dict):
            continue
        for app_name, meta in data.items():
            if not isinstance(meta, dict):
                continue
            title = str(meta.get("title") or app_name)
            motif, color = pick_art_style(f"heroic-{app_name}", "windows")
            entries.append(
                GameEntry(
                    id=f"heroic-{app_name}",
                    title=title,
                    platform="windows",
                    source="heroic",
                    runtime_badge="Proton + ntsync",
                    target=f"heroic://launch/{app_name}",
                    accent=PLATFORM_META["windows"][2],
                    subtitle="Epic / Heroic Library",
                    art_motif=motif,
                    art_color=color,
                )
            )
    return entries


def parse_waydroid_app_list(output: str) -> list[GameEntry]:
    entries: list[GameEntry] = []
    name: str | None = None
    package: str | None = None
    skip_prefixes = ("com.android.", "com.google.android.gms", "org.lineageos.", "android")

    def flush() -> None:
        nonlocal name, package
        if name and package and not package.startswith(skip_prefixes):
            motif, color = pick_art_style(package, "android")
            entries.append(
                GameEntry(
                    id=f"android-{package}",
                    title=name,
                    platform="android",
                    source="waydroid",
                    runtime_badge="Waydroid 3D",
                    target=package,
                    accent=PLATFORM_META["android"][2],
                    subtitle=package,
                    art_motif=motif,
                    art_color=color,
                )
            )
        name = None
        package = None

    for raw in output.splitlines():
        line = raw.strip()
        if line.startswith("Name:"):
            if name and package:
                flush()
            name = line.split(":", 1)[1].strip()
        elif line.startswith("packageName:"):
            package = line.split(":", 1)[1].strip()
            flush()
    flush()
    return entries


def discover_waydroid_apps() -> list[GameEntry]:
    if not shutil.which("waydroid"):
        return []
    try:
        proc = subprocess.run(
            ["waydroid", "app", "list"],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=3,
            check=False,
        )
        if proc.returncode != 0:
            return []
        return parse_waydroid_app_list(proc.stdout)
    except (OSError, subprocess.TimeoutExpired):
        return []


_SYSTEM_DESKTOP_EXCLUDE_PREFIXES = (
    "vortex-",
    "bazzite-",
    "steam",
    "com.valvesoftware.steam",
    "com.heroicgameslauncher.",
    "net.lutris.",
    "waydroid",
    "com.github.matoking.protontricks",
    "net.davidotek.pupgui2",
    "com.moonlight_stream.",
    "gamescope",
    "mangohud",
    "goverlay",
    "wine",
    "winetricks",
)

_SYSTEM_DESKTOP_EXCLUDE_TITLES = {
    "steam",
    "steam big picture mode",
    "steam (runtime)",
    "heroic games launcher",
    "lutris",
    "protontricks",
    "protonup-qt",
    "moonlight",
    "waydroid",
}


def discover_linux_desktop_games(apps_dirs: list[Path] | None = None) -> list[GameEntry]:
    dirs = apps_dirs or [
        Path.home() / ".local" / "share" / "applications",
        Path("/usr/share/applications"),
    ]
    entries: list[GameEntry] = []
    seen: set[str] = set()
    for app_dir in dirs:
        if not app_dir.is_dir():
            continue
        for desktop in sorted(app_dir.glob("*.desktop")):
            stem_low = desktop.stem.lower()
            if stem_low.startswith(_SYSTEM_DESKTOP_EXCLUDE_PREFIXES):
                continue
            text = desktop.read_text(encoding="utf-8", errors="ignore")
            if "Categories=" not in text or "Game" not in text:
                continue
            if re.search(r"^(?:NoDisplay|Hidden)=true\s*$", text, re.MULTILINE | re.IGNORECASE):
                continue
            name_m = re.search(r"^Name=(.+)$", text, re.MULTILINE)
            exec_m = re.search(r"^Exec=(.+)$", text, re.MULTILINE)
            if not name_m or not exec_m:
                continue
            title = name_m.group(1).strip()
            if title in seen or title.lower() in _SYSTEM_DESKTOP_EXCLUDE_TITLES:
                continue
            seen.add(title)
            exec_cmd = re.sub(r"\s+%[fFuUdDnNickvm]", "", exec_m.group(1)).strip()
            motif, color = pick_art_style(title, "linux")
            entries.append(
                GameEntry(
                    id=f"linux-{desktop.stem}",
                    title=title,
                    platform="linux",
                    source="native",
                    runtime_badge="Native Vulkan",
                    target=exec_cmd,
                    accent=PLATFORM_META["linux"][2],
                    subtitle=desktop.name,
                    art_motif=motif,
                    art_color=color,
                )
            )
    return entries


_DROPIN_SUFFIX_MAP: dict[str, tuple[str, str, str]] = {
    ".exe": ("windows", "Drop-In .exe · Proton + ntsync", "Direct Windows Executable / Software"),
    ".msi": ("windows", "Drop-In .msi · Proton Installer", "Direct Windows Installer"),
    ".appimage": ("linux", "Drop-In AppImage · Native Linux", "Direct Linux AppImage"),
    ".apk": ("android", "Drop-In .apk · Waydroid 3D", "Direct Android APK Package"),
    ".xapk": ("android", "Drop-In .xapk · Waydroid Bundle", "Direct Android XAPK Bundle"),
}


def discover_dropin_files(scan_dirs: list[Path] | None = None) -> list[GameEntry]:
    """Zero-store auto-scanner: drop ANY .exe, .msi, .AppImage, .apk, or .xapk into ~/Games or ~/Apps."""
    dirs = scan_dirs or [Path.home() / "Games", Path.home() / "Apps"]
    entries: list[GameEntry] = []
    seen: set[str] = set()
    skip_dirs = {"vortexprefixes", "compatdata", "shadercache", ".git", "__pycache__"}

    for root_dir in dirs:
        if not root_dir.is_dir():
            continue
        candidates: list[Path] = []
        for child in sorted(root_dir.iterdir()):
            if child.is_file():
                candidates.append(child)
            elif child.is_dir() and child.name.lower() not in skip_dirs:
                for nested in sorted(child.iterdir()):
                    if nested.is_file():
                        candidates.append(nested)
        for fpath in candidates:
            meta = _DROPIN_SUFFIX_MAP.get(fpath.suffix.lower())
            if not meta:
                continue
            low_name = fpath.name.lower()
            if any(skip in low_name for skip in ("unins", "crashhandler", "vc_redist", "dxsetup")):
                continue
            key = str(fpath.resolve())
            if key in seen:
                continue
            seen.add(key)
            plat, badge, sub = meta
            clean_title = re.sub(r"[._-]+", " ", fpath.stem).strip() or fpath.name
            slug = re.sub(r"[^a-z0-9]+", "-", clean_title.lower()).strip("-") or "dropin"
            motif, color = pick_art_style(f"dropin-{fpath.name}", plat)
            entries.append(
                GameEntry(
                    id=f"dropin-{plat}-{slug}",
                    title=clean_title,
                    platform=plat,
                    source="dropin",
                    runtime_badge=badge,
                    target=str(fpath),
                    accent=PLATFORM_META[plat][2],
                    subtitle=f"{sub} · {fpath.parent.name}/{fpath.name}",
                    art_motif=motif,
                    art_color=color,
                )
            )
    return entries


class GameLibrary:
    """Manages merged discovered + user-added games across Windows, Linux, and Android."""

    def __init__(self, store_path: Path | None = None, preview_mode: bool = False) -> None:
        self.store_path = store_path or (Path.home() / ".config" / "vortexos" / "library.json")
        self.preview_mode = preview_mode
        self._custom_games: list[GameEntry] = []
        self._load_custom()

    def _load_custom(self) -> None:
        if not self.store_path.is_file():
            self._custom_games = []
            return
        try:
            raw = json.loads(self.store_path.read_text(encoding="utf-8"))
            self._custom_games = []
            for item in raw:
                if isinstance(item, dict):
                    for extra in ("platform_label", "platform_color", "hero_uri", "capsule_uri", "logo_uri"):
                        item.pop(extra, None)
                    self._custom_games.append(GameEntry(**item))
        except (OSError, json.JSONDecodeError, TypeError):
            self._custom_games = []

    def _save_custom(self) -> None:
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        self.store_path.write_text(json.dumps([asdict(g) for g in self._custom_games], indent=2), encoding="utf-8")

    def add_game(self, title: str, platform: str, target: str, fetch_art: bool = False) -> GameEntry:
        platform = platform.lower()
        if platform not in PLATFORM_META:
            raise ValueError(f"Unsupported platform '{platform}'")
        _, runtime, dot_color = PLATFORM_META[platform]
        source_map = {"windows": "standalone", "linux": "native", "android": "waydroid"}
        sub_map = {
            "windows": "Standalone .exe · umu-launcher",
            "linux": "Local Linux Game",
            "android": "Android APK / Package",
        }
        clean_title = title.strip() or Path(target).stem
        slug = re.sub(r"[^a-z0-9]+", "-", clean_title.lower()).strip("-") or "custom"
        motif, color = pick_art_style(clean_title, platform)
        art_slug = slug if (fetch_art and fetch_cover_art_for_title(clean_title, slug)) else ""
        entry = GameEntry(
            id=f"custom-{platform}-{slug}",
            title=clean_title,
            platform=platform,
            source=source_map[platform],
            runtime_badge=runtime,
            target=target.strip(),
            accent=dot_color,
            subtitle=sub_map[platform],
            art_motif=motif,
            art_color=color,
            asset_slug=art_slug,
        )
        self._custom_games = [g for g in self._custom_games if g.id != entry.id]
        self._custom_games.insert(0, entry)
        self._save_custom()
        return entry

    def all_games(self) -> list[GameEntry]:
        if self.preview_mode:
            return list(self._custom_games) + [
                g for g in PREVIEW_GAMES if all(c.id != g.id for c in self._custom_games)
            ]
        discovered = (
            self._custom_games
            + discover_dropin_files()
            + discover_steam_games()
            + discover_heroic_games()
            + discover_linux_desktop_games()
            + discover_waydroid_apps()
        )
        if not discovered:
            return list(PREVIEW_GAMES)
        deduped: dict[str, GameEntry] = {}
        for item in discovered:
            deduped.setdefault(item.id, item)
        return list(deduped.values())
