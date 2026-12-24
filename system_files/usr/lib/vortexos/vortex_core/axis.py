"""Axis — VortexOS 2.0 Tactical Engineer AI Companion Core.

Provides:
1. Forgiving Wake-Word Detection (`parse_wake_utterance`) with a strict 2-state voice gate
   (`SLEEPING` vs `AWAKE_LISTENING`) that NEVER confuses "axis" as a wake word with "axis"
   or "access" spoken inside a prompt (e.g. "Hey access, invert my Y axis" wakes cleanly
   and delivers the untouched prompt "invert my Y axis", while "invert your Y axis" or
   "I need root access" while sleeping is ignored).
2. Pluggable Brain Adapter (`AxisBrain`) ready for any local or cloud LLM you attach later,
   backed by a lightweight zero-RAM spatial OS Guide router in the meantime.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable

DEFAULT_GEMINI_MODEL = "gemini-2.5-flash-lite"

FREE_TIER_GEMINI_MODELS: tuple[dict[str, str], ...] = (
    {
        "id": "gemini-2.5-flash-lite",
        "label": "Gemini 2.5 Flash-Lite (Recommended Free Tier)",
        "note": "Fastest response & highest free daily quota for voice assistant commands.",
    },
    {
        "id": "gemini-2.5-flash",
        "label": "Gemini 2.5 Flash (Balanced Free Tier)",
        "note": "Stronger reasoning & multi-step guidance on Google AI Studio Free Tier.",
    },
)

LOCK_SCREEN_BLOCKED_KEYWORDS = (
    "open ",
    "launch ",
    "run ",
    "delete ",
    "remove ",
    "rm ",
    "terminal",
    "konsole",
    "files",
    "folder",
    "password",
    "passcode",
    "api key",
    "settings",
    "install",
    "exe",
    "apk",
    "rollback",
)

LOCK_SCREEN_SAFE_KEYWORDS = (
    "time",
    "date",
    "battery",
    "power",
    "status",
    "security",
    "log",
    "attempt",
    "intruder",
    "lock",
    "sleep",
    "shutdown",
    "reboot",
    "switch os",
    "face",
    "voice",
    "scan",
    "who are you",
    "help",
)

# Phonetically forgiving variants STT engines commonly output for "Axis"
WAKE_PHONETIC_VARIANTS = frozenset(
    {
        "axis",
        "access",
        "axes",
        "axys",
        "aksis",
        "axess",
        "axus",
        "axiz",
        "acsis",
        "exis",
        "axcis",
        "akxis",
        "axces",
    }
)

# Optional conversational greetings allowed immediately before the wake word
WAKE_GREETINGS = frozenset({"hey", "ok", "okay", "yo", "hi", "hello", "uh", "um"})

# Multi-word phonetic splits ("ax is", "ack sis", "act sis")
TWO_WORD_WAKE_SPLITS = frozenset({("ax", "is"), ("ack", "sis"), ("act", "sis"), ("axe", "is")})

# Preceding words that indicate "axis"/"access" is a normal noun in conversation, NOT a wake call
NON_WAKE_PRECEDING = frozenset(
    {
        "x",
        "y",
        "z",
        "the",
        "a",
        "an",
        "my",
        "your",
        "its",
        "this",
        "that",
        "root",
        "no",
        "have",
        "get",
        "full",
        "early",
        "grant",
        "admin",
        "user",
        "direct",
        "random",
        "quick",
        "internet",
        "disk",
        "memory",
        "horizontal",
        "vertical",
        "inverted",
        "invert",
        "flip",
        "rotation",
        "control",
    }
)


def _levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr.append(min(curr[-1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def is_forgiving_wake_token(word: str) -> bool:
    """Return True if `word` is 'axis' or a close phonetic/STT mishearing (never 'alexis'/'taxi')."""
    clean = re.sub(r"[^a-z]", "", word.lower())
    if not clean or len(clean) < 3 or len(clean) > 7:
        return False
    if clean in WAKE_PHONETIC_VARIANTS:
        return True
    # Must begin with a vowel/a/e sound and contain an x/ks/cs consonant core
    if clean[0] in ("a", "e") and any(c in clean for c in ("x", "c", "k")) and clean.endswith(("s", "z")):
        return _levenshtein(clean, "axis") <= 1 or _levenshtein(clean, "access") <= 1
    return False


@dataclass
class WakeParseResult:
    triggered: bool
    wake_phrase: str = ""
    prompt: str = ""
    next_state: str = "sleeping"  # sleeping | awake_listening | processing
    reason: str = ""

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def parse_wake_utterance(raw_text: str, *, currently_awake: bool = False) -> WakeParseResult:
    """Parse spoken text using a strict 2-state machine so wake 'axis' & prompt 'axis' never collide.

    - When `currently_awake=True`: wake-word detection is bypassed; the ENTIRE utterance is
      delivered intact as the user's prompt (even if it contains "axis" or "access"!).
    - When `currently_awake=False`: ONLY a leading wake phrase (optional greeting + forgiving
      'axis' token) triggers Axis; any subsequent 'axis'/'access' inside the prompt is untouched.
      Mid-sentence mentions like "invert my Y axis" or "I need root access" are strictly ignored.
    """
    text = raw_text.strip()
    if not text:
        return WakeParseResult(False, next_state="awake_listening" if currently_awake else "sleeping", reason="empty")

    if currently_awake:
        # Already listening for the user's prompt -> NEVER strip or re-trigger on "axis" inside prompt!
        return WakeParseResult(
            triggered=True,
            wake_phrase="",
            prompt=text,
            next_state="processing",
            reason="awake_prompt_capture",
        )

    # Tokenize with character spans so we can slice out ONLY the leading wake phrase cleanly
    spans = [(m.group(0), m.start(), m.end()) for m in re.finditer(r"[A-Za-z0-9']+", text)]
    if not spans:
        return WakeParseResult(False, next_state="sleeping", reason="no_words")

    w0 = spans[0][0].lower()
    w1 = spans[1][0].lower() if len(spans) > 1 else ""
    w2 = spans[2][0].lower() if len(spans) > 2 else ""

    wake_end: int | None = None

    # Case A: Greeting + forgiving wake token ("Hey Axis...", "Okay access...", "Yo ax is...")
    if w0 in WAKE_GREETINGS and len(spans) >= 2:
        if is_forgiving_wake_token(w1):
            wake_end = spans[1][2]
        elif len(spans) >= 3 and (w1, w2) in TWO_WORD_WAKE_SPLITS:
            wake_end = spans[2][2]

    # Case B: Bare leading wake token ("Axis, ...", "Access, ...", "Ax is ...")
    elif is_forgiving_wake_token(w0):
        # Guard against conversational nouns like "access denied" or "axis of rotation"
        if w0 == "access" and w1 in ("denied", "granted", "token", "key", "point", "code", "to", "for"):
            return WakeParseResult(False, next_state="sleeping", reason="conversational_noun_guard")
        if w0 == "axis" and w1 in ("of", "is", "was", "inverted", "powers"):
            return WakeParseResult(False, next_state="sleeping", reason="conversational_noun_guard")
        wake_end = spans[0][2]
    elif len(spans) >= 2 and (w0, w1) in TWO_WORD_WAKE_SPLITS:
        wake_end = spans[1][2]

    if wake_end is None:
        # Check if user said "axis"/"access" mid-sentence (e.g., "invert my Y axis", "need root access") -> IGNORE!
        return WakeParseResult(False, next_state="sleeping", reason="no_leading_wake_word")

    wake_phrase = text[:wake_end].strip()
    remainder = text[wake_end:].lstrip(" ,.:;!?-\t")

    if not remainder:
        # Bare wake word ("Hey Axis") -> enter AWAKE_LISTENING state to wait for the prompt
        return WakeParseResult(
            triggered=True,
            wake_phrase=wake_phrase,
            prompt="",
            next_state="awake_listening",
            reason="bare_wake_listening",
        )

    # Single-utterance command ("Hey access, invert my Y axis") -> wake phrase stripped ONCE, prompt untouched!
    return WakeParseResult(
        triggered=True,
        wake_phrase=wake_phrase,
        prompt=remainder,
        next_state="processing",
        reason="leading_wake_with_prompt",
    )


def normalize_vector(vec: list[float]) -> list[float]:
    """L2-normalize a numeric biometric feature vector."""
    if not vec:
        return []
    floats = [float(x) for x in vec]
    norm = math.sqrt(sum(v * v for v in floats))
    if norm <= 1e-9:
        return [0.0 for _ in floats]
    return [round(v / norm, 6) for v in floats]


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """Compute cosine similarity in [-1.0, 1.0] between two equal-length biometric vectors."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    a = normalize_vector(vec_a)
    b = normalize_vector(vec_b)
    return max(-1.0, min(1.0, sum(x * y for x, y in zip(a, b))))


def enroll_voice_samples(samples: list[list[float]]) -> list[float]:
    """Build a normalized owner voiceprint centroid from 1+ spectral/pitch calibration samples."""
    valid = [normalize_vector(s) for s in samples if s]
    if not valid:
        return []
    dim = len(valid[0])
    aligned = [s for s in valid if len(s) == dim]
    if not aligned:
        return []
    mean_vec = [sum(s[i] for s in aligned) / len(aligned) for i in range(dim)]
    return normalize_vector(mean_vec)


def verify_voiceprint(
    sample: list[float], enrolled: list[float], *, threshold: float = 0.78
) -> tuple[bool, float]:
    """Verify whether a spoken voice sample matches the enrolled owner voiceprint."""
    if not sample or not enrolled:
        return False, 0.0
    score = cosine_similarity(sample, enrolled)
    return score >= threshold, round(score, 4)


def verify_face_template(
    sample: list[float], enrolled: list[float], *, threshold: float = 0.80
) -> tuple[bool, float]:
    """Verify whether a captured face luminance/structure vector matches the enrolled face template."""
    if not sample or not enrolled:
        return False, 0.0
    score = cosine_similarity(sample, enrolled)
    return score >= threshold, round(score, 4)


def is_prompt_allowed_while_locked(prompt: str) -> bool:
    """Strict lock-screen guardrail: allow voice-activated Face/Voice unlock & safe status, block private actions."""
    low = f" {prompt.strip().lower()} "
    if not low.strip():
        return True
    if re.search(r"(face\s*scan|face\s*unlock|scan\s*(my\s*)?face|voice\s*(auth|unlock)|unlock\s*(with|by)?\s*(face|voice)|^\s*unlock\s*$)", low):
        return True
    if any(k in low for k in LOCK_SCREEN_BLOCKED_KEYWORDS):
        return False
    if any(k in low for k in LOCK_SCREEN_SAFE_KEYWORDS):
        return True
    return False


def fetch_gemini_models(api_key: str, *, timeout: float = 8.0) -> tuple[list[dict[str, str]], str]:
    """Query Google AI Studio live `/v1beta/models` and rank free-tier Flash-Lite & Flash models first."""
    key = api_key.strip()
    if not key:
        return list(FREE_TIER_GEMINI_MODELS), "Enter a Google AI Studio API key to query live models."
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={urllib.parse.quote(key, safe='')}"
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return list(FREE_TIER_GEMINI_MODELS), f"Google AI Studio returned HTTP {exc.code} (check API key)."
    except Exception as exc:
        return list(FREE_TIER_GEMINI_MODELS), f"Offline or unreachable ({exc}); using recommended defaults."

    discovered: list[dict[str, str]] = []
    for item in payload.get("models", []):
        methods = item.get("supportedGenerationMethods", [])
        if "generateContent" not in methods:
            continue
        raw_name = str(item.get("name", ""))
        model_id = raw_name.removeprefix("models/")
        if not model_id.startswith("gemini-"):
            continue
        display = str(item.get("displayName") or model_id)
        low = model_id.lower()
        note = "Gemini API model"
        if "flash-lite" in low:
            note = "Best Free Tier speed & daily quota for voice assistant"
        elif "flash" in low:
            note = "Fast multimodal Free Tier Flash model"
        discovered.append({"id": model_id, "label": display, "note": note})

    def _rank(m: dict[str, str]) -> tuple[int, str]:
        mid = m["id"].lower()
        if "flash-lite" in mid and "preview" not in mid and "exp" not in mid:
            return (0, mid)
        if "flash-lite" in mid:
            return (1, mid)
        if "flash" in mid and "preview" not in mid and "exp" not in mid:
            return (2, mid)
        if "flash" in mid:
            return (3, mid)
        return (4, mid)

    discovered.sort(key=_rank)
    if not discovered:
        return list(FREE_TIER_GEMINI_MODELS), "No generateContent Gemini models returned; using defaults."
    return discovered[:12], f"Verified key — found {len(discovered)} Gemini models."


def capture_screen_jpeg_b64(max_width: int = 1280, quality: int = 72) -> tuple[str | None, str]:
    """Capture current Wayland/X11 desktop screenshot as compressed JPEG base64 for Gemini Vision."""
    tmp_png = Path(tempfile.gettempdir()) / f"vortex-axis-vision-{os.getpid()}.png"
    try:
        captured = False
        if shutil.which("grim"):
            proc = subprocess.run(["grim", str(tmp_png)], capture_output=True, timeout=4, check=False)
            captured = proc.returncode == 0 and tmp_png.is_file()
        elif shutil.which("spectacle"):
            proc = subprocess.run(["spectacle", "-b", "-n", "-o", str(tmp_png)], capture_output=True, timeout=5, check=False)
            captured = proc.returncode == 0 and tmp_png.is_file()
        elif shutil.which("scrot"):
            proc = subprocess.run(["scrot", "-o", str(tmp_png)], capture_output=True, timeout=4, check=False)
            captured = proc.returncode == 0 and tmp_png.is_file()
        if not captured:
            return None, "No Wayland/X11 screenshot utility (grim/spectacle/scrot) available."

        raw_bytes = tmp_png.read_bytes()
        mime = "image/png"
        try:
            from PIL import Image  # type: ignore

            with Image.open(io.BytesIO(raw_bytes)) as img:
                img = img.convert("RGB")
                if img.width > max_width:
                    ratio = max_width / float(img.width)
                    img = img.resize((max_width, max(1, int(img.height * ratio))))
                buf = io.BytesIO()
                img.save(buf, format="JPEG", quality=quality, optimize=True)
                raw_bytes = buf.getvalue()
                mime = "image/jpeg"
        except Exception:
            pass
        return base64.b64encode(raw_bytes).decode("ascii"), mime
    except Exception as exc:
        return None, f"capture_error:{exc}"
    finally:
        try:
            if tmp_png.is_file():
                tmp_png.unlink()
        except OSError:
            pass


def parse_axis_action_plan(reply_text: str) -> tuple[str, list[dict[str, object]]]:
    """Extract optional structured [ACTIONS: [...]] JSON instructions from an Axis Gemini reply."""
    text = str(reply_text or "").strip()
    m = re.search(r"\[ACTIONS:\s*(\[[\s\S]*?\])\s*\]", text)
    if not m:
        return text, []
    cleaned = (text[: m.start()] + text[m.end() :]).strip()
    try:
        parsed = json.loads(m.group(1))
        if isinstance(parsed, list):
            actions = [a for a in parsed if isinstance(a, dict) and a.get("type")]
            return cleaned or "Executing your desktop action now.", actions
    except json.JSONDecodeError:
        pass
    return cleaned or text, []


def call_gemini_api(
    prompt: str,
    api_key: str,
    model: str = DEFAULT_GEMINI_MODEL,
    context: dict[str, object] | None = None,
    *,
    image_b64: str | None = None,
    image_mime: str = "image/jpeg",
    timeout: float = 14.0,
) -> tuple[str | None, str]:
    """Call Google AI Studio's multimodal Gemini REST API (Free Tier Text + Vision + Hands action plan)."""
    key = api_key.strip()
    if not key:
        return None, "missing_api_key"
    ctx = context or {}
    locked = bool(ctx.get("locked"))
    hands_allowed = bool(ctx.get("hands_enabled")) and not locked and ctx.get("mode", "normal") in ("normal", "desktop")
    sys_prompt = (
        "You are Axis, the built-in witty, sharp tactical engineer AI companion for VortexOS 2.0 (a Linux gaming OS "
        "running Windows/Proton, Native Linux, and Waydroid Android). Keep replies crisp, clever, and under "
        "2 sentences unless asked for detail."
    )
    if locked:
        sys_prompt += (
            " SECURITY LOCK ACTIVE: The PC is locked. Never reveal personal files, passwords, or execute apps. "
            "Respond concisely as the Lock Screen security sentinel."
        )
    elif hands_allowed:
        sys_prompt += (
            " DESKTOP HANDS ENABLED: If the user asks you to click, type, press a key, or run a command, "
            "append a JSON action list at the end in the exact format "
            '[ACTIONS: [{"type":"open_app","app":"terminal"},{"type":"type","text":"neofetch","submit":true}]] '
            '(supported types: move, click, double_click, scroll, type, key, open_app). Never run destructive commands.'
        )
    safe_model = urllib.parse.quote(model.strip() or DEFAULT_GEMINI_MODEL, safe=".-_")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{safe_model}:generateContent?key={urllib.parse.quote(key, safe='')}"
    user_parts: list[dict[str, object]] = [{"text": prompt}]
    # Strictly block screen vision while on Lock Screen for privacy
    if image_b64 and not locked:
        user_parts.append({"inline_data": {"mime_type": image_mime or "image/jpeg", "data": image_b64}})
    body = json.dumps(
        {
            "system_instruction": {"parts": [{"text": sys_prompt}]},
            "contents": [{"role": "user", "parts": user_parts}],
            "generationConfig": {"temperature": 0.4, "maxOutputTokens": 260},
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
        text = "".join(str(p.get("text", "")) for p in parts).strip()
        return (text or None), "ok"
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            return None, "rate_limited_429"
        return None, f"http_{exc.code}"
    except Exception as exc:
        return None, f"network_error:{exc}"


def sanitize_username(raw: str) -> str:
    """Normalize a Linux POSIX username (lowercase letters, digits, '_' and '-', starting with a letter)."""
    cleaned = re.sub(r"[^a-z0-9_-]+", "", raw.strip().lower())
    cleaned = re.sub(r"^[^a-z]+", "", cleaned)
    return cleaned[:32]


@dataclass
class AxisConfig:
    full_name: str = ""
    username: str = "gamer"
    api_provider: str = "google_ai_studio"
    api_key: str = ""
    model: str = DEFAULT_GEMINI_MODEL
    auth_mode: str = "passcode_only"  # voice_only | face_only | voice_or_face | passcode_only
    voice_profile: list[float] = field(default_factory=list)
    voice_samples_count: int = 0
    face_template: list[float] = field(default_factory=list)
    lock_screen_guard: bool = True
    oobe_completed: bool = False
    passcode_hash: str = ""
    vision_enabled: bool = True
    hands_enabled: bool = True
    voice_cloning_enabled: bool = True
    voice_engine: str = "pocket-tts"
    voice_sample_name: str = "Sheldon (Quirky, Clever, Enthusiastic)"
    voice_sample_path: str = "/usr/share/vortexos/voices/axis-sheldon-ref.wav"
    voice_server_url: str = "http://127.0.0.1:8787"

    @property
    def avatar_initials(self) -> str:
        parts = [p for p in self.full_name.strip().split() if p]
        if len(parts) >= 2:
            return (parts[0][0] + parts[-1][0]).upper()
        if len(parts) == 1:
            return parts[0][:2].upper()
        uname = self.username.strip() or "G"
        return uname[0].upper()

    @property
    def has_api_key(self) -> bool:
        return bool(self.api_key.strip())

    @property
    def voice_enrolled(self) -> bool:
        return len(self.voice_profile) > 0

    @property
    def face_enrolled(self) -> bool:
        return len(self.face_template) > 0

    @property
    def is_configured(self) -> bool:
        return self.has_api_key or self.voice_enrolled or self.face_enrolled

    def public_dict(self) -> dict[str, object]:
        """Return safe UI-facing status dictionary without exposing raw API key or biometric vectors."""
        return {
            "full_name": self.full_name,
            "username": self.username,
            "avatar_initials": self.avatar_initials,
            "api_provider": self.api_provider,
            "has_api_key": self.has_api_key,
            "model": self.model,
            "auth_mode": self.auth_mode,
            "voice_enrolled": self.voice_enrolled,
            "voice_samples_count": self.voice_samples_count,
            "face_enrolled": self.face_enrolled,
            "lock_screen_guard": self.lock_screen_guard,
            "oobe_completed": self.oobe_completed,
            "has_passcode": bool(self.passcode_hash),
            "vision_enabled": self.vision_enabled,
            "hands_enabled": self.hands_enabled,
            "voice_cloning_enabled": self.voice_cloning_enabled,
            "voice_engine": self.voice_engine,
            "voice_sample_name": self.voice_sample_name,
            "voice_sample_path": self.voice_sample_path,
            "voice_server_url": self.voice_server_url,
        }

    def set_passcode(self, raw_passcode: str) -> None:
        clean = raw_passcode.strip()
        self.passcode_hash = hashlib.sha256(clean.encode("utf-8")).hexdigest() if clean else ""

    def check_passcode(self, candidate: str) -> bool:
        clean = candidate.strip()
        if not self.passcode_hash:
            # No custom passcode set: empty Enter unlocks cleanly; non-empty wrong input triggers security alert
            return clean == ""
        return hashlib.sha256(clean.encode("utf-8")).hexdigest() == self.passcode_hash


class AxisConfigStore:
    """User-private (0600) persistence for Axis API key, free-tier model, and local biometrics."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = path or (Path.home() / ".config" / "vortexos" / "axis-config.json")
        self.config = self.load()

    def load(self) -> AxisConfig:
        if not self.path.is_file():
            return AxisConfig()
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                return AxisConfig(
                    full_name=str(raw.get("full_name", "")),
                    username=sanitize_username(str(raw.get("username", "gamer"))) or "gamer",
                    api_provider=str(raw.get("api_provider", "google_ai_studio")),
                    api_key=str(raw.get("api_key", "")),
                    model=str(raw.get("model", DEFAULT_GEMINI_MODEL)),
                    auth_mode=str(raw.get("auth_mode", "passcode_only")),
                    voice_profile=[float(x) for x in raw.get("voice_profile", [])],
                    voice_samples_count=int(raw.get("voice_samples_count", 0)),
                    face_template=[float(x) for x in raw.get("face_template", [])],
                    lock_screen_guard=bool(raw.get("lock_screen_guard", True)),
                    oobe_completed=bool(raw.get("oobe_completed", False)),
                    passcode_hash=str(raw.get("passcode_hash", "")),
                    vision_enabled=bool(raw.get("vision_enabled", True)),
                    hands_enabled=bool(raw.get("hands_enabled", True)),
                    voice_cloning_enabled=bool(raw.get("voice_cloning_enabled", True)),
                    voice_engine=str(raw.get("voice_engine", "pocket-tts")),
                    voice_sample_name=str(raw.get("voice_sample_name", "Sheldon (Quirky, Clever, Enthusiastic)")),
                    voice_sample_path=str(raw.get("voice_sample_path", "/usr/share/vortexos/voices/axis-sheldon-ref.wav")),
                    voice_server_url=str(raw.get("voice_server_url", "http://127.0.0.1:8787")),
                )
        except (OSError, ValueError, TypeError):
            pass
        return AxisConfig()

    def save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(asdict(self.config), indent=2) + "\n", encoding="utf-8")
            if os.name == "posix":
                os.chmod(self.path, 0o600)
        except OSError:
            pass


class SecuritySentinel:
    """Lock-screen intrusion tracker, lockout timer, and away-briefing generator."""

    def __init__(self, *, max_attempts: int = 3, lockout_seconds: int = 15) -> None:
        self.max_attempts = max_attempts
        self.lockout_seconds = lockout_seconds
        self.failed_attempts = 0
        self.pending_away_alerts = 0
        self.lockout_until = 0.0
        self.events: list[dict[str, str]] = []

    def _log(self, event: str, detail: str) -> None:
        ts = datetime.now().strftime("%H:%M:%S")
        self.events.insert(0, {"ts": ts, "event": event, "detail": detail})
        self.events = self.events[:25]

    @property
    def lockout_remaining(self) -> int:
        rem = int(math.ceil(self.lockout_until - time.monotonic()))
        return max(0, rem)

    def record_failed_attempt(self, method: str = "passcode", detail: str = "") -> dict[str, object]:
        self.failed_attempts += 1
        self.pending_away_alerts += 1
        msg = detail or f"Unauthorized {method} attempt #{self.failed_attempts} blocked"
        if self.failed_attempts >= self.max_attempts:
            self.lockout_until = time.monotonic() + self.lockout_seconds
            msg = f"Lockout ({self.lockout_seconds}s) after {self.failed_attempts} failed {method} attempts"
        self._log("ALERT", msg)
        return {
            "failed_attempts": self.failed_attempts,
            "locked_out": self.lockout_remaining > 0,
            "lockout_remaining": self.lockout_remaining,
            "message": msg,
        }

    def record_verified_unlock(self, method: str = "passcode") -> str:
        alerts = self.pending_away_alerts
        last_ts = self.events[0]["ts"] if self.events else ""
        self.failed_attempts = 0
        self.pending_away_alerts = 0
        self.lockout_until = 0.0
        self._log("UNLOCK", f"Owner verified via {method}")
        if alerts > 0:
            noun = "attempt" if alerts == 1 else "attempts"
            return f"Security Briefing: {alerts} failed unlock {noun} blocked while locked (last at {last_ts})."
        return ""

    def summary(self) -> dict[str, object]:
        return {
            "failed_attempts": self.failed_attempts,
            "pending_away_alerts": self.pending_away_alerts,
            "lockout_remaining": self.lockout_remaining,
            "events": list(self.events[:6]),
        }


@dataclass
class AxisResponse:
    reply: str
    guide_target: str = ""
    callout: str = ""
    open_app: str = ""
    settings_tab: str = ""
    source: str = "os-guide-stub"
    security_alert: bool = False
    actions: list[dict[str, object]] = field(default_factory=list)
    used_vision: bool = False

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


EVDEV_KEY_CODES: dict[str, int] = {
    "esc": 1, "escape": 1, "tab": 15, "enter": 28, "return": 28,
    "ctrl": 29, "lctrl": 29, "shift": 42, "lshift": 42, "alt": 56, "lalt": 56,
    "space": 57, "super": 125, "meta": 125, "f1": 59, "f2": 60, "f3": 61, "f4": 62,
    "a": 30, "c": 46, "k": 37, "l": 38, "v": 47, "w": 17, "x": 45, "z": 44,
    "up": 103, "down": 108, "left": 105, "right": 106, "backspace": 14,
}

DESTRUCTIVE_TEXT_PATTERNS = (
    r"\brm\s+-[a-z]*r[a-z]*f\b",
    r"\bmkfs\b",
    r"\bdd\s+if=",
    r":\(\)\s*\{\s*:\|:\s*&\s*\};:",
    r"\b(poweroff|shutdown|reboot)\b",
)


class AxisHandsController:
    """Safe Wayland keyboard & mouse injector (ydotool via /run/ydotoold/socket) for Axis Hands."""

    def __init__(
        self,
        *,
        dry_run: bool = False,
        runner: Callable[[list[str]], tuple[int, str]] | None = None,
        which: Callable[[str], str | None] = shutil.which,
    ) -> None:
        self.dry_run = dry_run
        self._runner = runner
        self._which = which
        self._aborted = False

    def emergency_stop(self) -> None:
        self._aborted = True

    def reset(self) -> None:
        self._aborted = False

    @staticmethod
    def is_destructive_text(text: str) -> bool:
        low = str(text or "").lower()
        return any(re.search(pat, low) for pat in DESTRUCTIVE_TEXT_PATTERNS)

    def _run_ydotool(self, args: list[str]) -> tuple[bool, str]:
        cmd = ["ydotool", *args]
        if self.dry_run:
            return True, f"dry-run: {' '.join(cmd)}"
        if self._runner is not None:
            rc, out = self._runner(cmd)
            return rc == 0, out
        if not self._which("ydotool"):
            return False, "ydotool not installed (install via VortexOS OS image)."
        env = {**os.environ, "YDOTOOL_SOCKET": os.environ.get("YDOTOOL_SOCKET", "/run/ydotoold/socket")}
        proc = subprocess.run(cmd, env=env, capture_output=True, text=True, check=False)
        return proc.returncode == 0, (proc.stdout or proc.stderr).strip()

    def execute_action(
        self,
        action: dict[str, object],
        *,
        mode: str = "normal",
        locked: bool = False,
        hands_enabled: bool = True,
    ) -> tuple[bool, str]:
        if self._aborted:
            return False, "Axis Hands halted by emergency stop."
        if locked:
            return False, "Security Guard: Axis Hands is strictly disabled on the Lock Screen."
        if mode not in ("normal", "desktop"):
            return False, f"Axis Hands is only allowed in Desktop Mode (current mode: {mode})."
        if not hands_enabled:
            return False, "Axis Hands is disabled in Settings -> Axis AI Companion."

        kind = str(action.get("type", "")).lower().strip()
        if kind == "move":
            x, y = int(action.get("x", 0)), int(action.get("y", 0))
            return self._run_ydotool(["mousemove", "--absolute", "-x", str(x), "-y", str(y)])
        if kind in ("click", "double_click"):
            btn = str(action.get("button", "left")).lower()
            code = {"left": "0xC0", "right": "0xC1", "middle": "0xC2"}.get(btn, "0xC0")
            args = ["click"]
            if kind == "double_click":
                args += ["--repeat", "2", "--next-delay", "70"]
            args.append(code)
            return self._run_ydotool(args)
        if kind == "scroll":
            dy = int(action.get("dy", -3))
            return self._run_ydotool(["mousemove", "-w", "--", "0", str(dy)])
        if kind == "type":
            text = str(action.get("text", ""))
            if not text:
                return False, "Empty text payload."
            if self.is_destructive_text(text):
                return False, f"Blocked potentially destructive command: {text}"
            ok, msg = self._run_ydotool(["type", "--key-delay", "12", "--", text])
            if ok and action.get("submit"):
                self._run_ydotool(["key", "28:1", "28:0"])
            return ok, msg
        if kind == "key":
            combo = str(action.get("combo", "")).strip()
            parts = [p.strip().lower() for p in combo.split("+") if p.strip()]
            codes = [EVDEV_KEY_CODES[p] for p in parts if p in EVDEV_KEY_CODES]
            if not codes:
                return False, f"Unsupported key combo: {combo}"
            seq = [f"{c}:1" for c in codes] + [f"{c}:0" for c in reversed(codes)]
            return self._run_ydotool(["key", *seq])
        return False, f"Unknown Axis Hands action type: {kind}"

    def execute_plan(
        self,
        actions: list[dict[str, object]],
        *,
        mode: str = "normal",
        locked: bool = False,
        hands_enabled: bool = True,
    ) -> list[tuple[bool, str]]:
        self.reset()
        results: list[tuple[bool, str]] = []
        for act in actions[:8]:
            if self._aborted:
                break
            ok, msg = self.execute_action(act, mode=mode, locked=locked, hands_enabled=hands_enabled)
            results.append((ok, msg))
            if not ok:
                break
        return results


class AxisVoiceCloner:
    """Client for the local VortexOS real-time voice cloning daemon (vortex-axis-voice @ 127.0.0.1:8787)."""

    def __init__(self, server_url: str = "http://127.0.0.1:8787", timeout: float = 12.0) -> None:
        self.server_url = server_url.rstrip("/")
        self.timeout = timeout

    def check_health(self) -> dict[str, object]:
        req = urllib.request.Request(f"{self.server_url}/health", headers={"Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=2.0) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if isinstance(data, dict):
                    return data
        except Exception as exc:
            return {"ok": False, "engine": "offline", "note": str(exc)}
        return {"ok": False, "engine": "offline"}

    def speak(self, text: str, *, play: bool = True) -> tuple[bool, bytes, str]:
        clean = str(text or "").strip()
        if not clean:
            return False, b"", "empty_text"
        body = json.dumps({"text": clean, "play": play}).encode("utf-8")
        req = urllib.request.Request(
            f"{self.server_url}/speak",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                wav = resp.read()
                engine = resp.headers.get("X-Axis-Voice-Engine", "pocket-tts")
                return True, wav, engine
        except Exception as exc:
            return False, b"", str(exc)


BrainProvider = Callable[[str, dict[str, object]], AxisResponse | dict[str, str]]


class AxisBrain:
    """Pluggable brain container with built-in Google AI Studio Gemini API + Lock Screen security guard."""

    def __init__(self, config_store: AxisConfigStore | None = None) -> None:
        self._provider: BrainProvider | None = None
        self.config_store = config_store or AxisConfigStore()

    @property
    def has_custom_brain(self) -> bool:
        return self._provider is not None or self.config_store.config.has_api_key

    def set_provider(self, provider: BrainProvider | None) -> None:
        self._provider = provider

    def handle_prompt(self, prompt: str, context: dict[str, object] | None = None) -> AxisResponse:
        ctx = context or {}
        locked = bool(ctx.get("locked"))
        owner_verified = bool(ctx.get("owner_verified"))

        # Strict Lock Screen Security Gate: never open apps or leak data while locked
        if locked and not owner_verified and not is_prompt_allowed_while_locked(prompt):
            return AxisResponse(
                reply="Security Hold: Screen is locked. Verify with your enrolled Voice, Face Scanner, or Passcode first.",
                callout="Lock Screen Guard",
                source="security-guard",
                security_alert=True,
            )

        if self._provider is not None:
            raw = self._provider(prompt, ctx)
            if isinstance(raw, AxisResponse):
                return raw
            return AxisResponse(
                reply=str(raw.get("reply", "")),
                guide_target=str(raw.get("guide_target", "")),
                callout=str(raw.get("callout", "")),
                open_app=str(raw.get("open_app", "")),
                settings_tab=str(raw.get("settings_tab", "")),
                source="custom-brain",
            )

        local_resp = self._default_guide_router(prompt, locked=locked)
        cfg = self.config_store.config
        if cfg.has_api_key and not ctx.get("offline_only"):
            image_b64 = ctx.get("image_b64") if isinstance(ctx.get("image_b64"), str) else None
            image_mime = str(ctx.get("image_mime") or "image/jpeg")
            used_vision = False
            if not locked and cfg.vision_enabled and not image_b64 and bool(ctx.get("auto_capture_screen")):
                cap_b64, cap_mime = capture_screen_jpeg_b64()
                if cap_b64:
                    image_b64, image_mime = cap_b64, cap_mime
            if image_b64 and not locked and cfg.vision_enabled:
                used_vision = True
            call_ctx = {**ctx, "hands_enabled": cfg.hands_enabled}
            ai_text, status = call_gemini_api(
                prompt,
                cfg.api_key,
                cfg.model,
                call_ctx,
                image_b64=image_b64 if used_vision else None,
                image_mime=image_mime,
            )
            if ai_text:
                clean_reply, actions = parse_axis_action_plan(ai_text)
                return AxisResponse(
                    reply=clean_reply,
                    guide_target="" if locked else local_resp.guide_target,
                    callout="Lock Screen Guard" if locked else ("Gemini Vision + Hands" if (used_vision and actions) else ("Gemini Vision" if used_vision else local_resp.callout)),
                    open_app="" if locked else local_resp.open_app,
                    settings_tab="" if locked else local_resp.settings_tab,
                    source=f"gemini:{cfg.model}",
                    actions=[] if locked else actions,
                    used_vision=used_vision,
                )
            if status == "rate_limited_429":
                local_resp.reply = f"(Gemini Free Tier 429 limit hit — local fallback) {local_resp.reply}"
        return local_resp

    def _default_guide_router(self, prompt: str, *, locked: bool = False) -> AxisResponse:
        low = prompt.lower()
        if locked:
            if any(k in low for k in ("security", "log", "attempt", "intruder", "status")):
                return AxisResponse(
                    reply="Lock Screen Sentinel active. Voice & Face verification armed; unauthorized attempts are logged.",
                    callout="Lock Screen Guard",
                    source="security-guard",
                )
            if any(k in low for k in ("face", "scan")):
                return AxisResponse(
                    reply="Ready for Face Scanner verification right on the Lock Screen.",
                    callout="Face Scanner",
                    source="security-guard",
                )
            if any(k in low for k in ("time", "date")):
                return AxisResponse(
                    reply=f"Current system time is {datetime.now().strftime('%H:%M')} — workstation remains securely locked.",
                    callout="Lock Screen Guard",
                    source="security-guard",
                )
            return AxisResponse(
                reply="Lock Screen Sentinel standing by. Verify via Voice, Face Scanner, or Passcode to access apps.",
                callout="Lock Screen Guard",
                source="security-guard",
            )
        low = prompt.lower()
        if any(k in low for k in ("upscal", "fsr", "nis", "pixel", "resolution", "fps")):
            return AxisResponse(
                reply="Right here—open Vulkan upscaling works on your Intel Iris Xe 80 EU. Pick Native, FSR, NIS, or Pixel.",
                guide_target="display_upscaler",
                callout="Resolution Upscaler",
                open_app="settings",
                settings_tab="display",
            )
        if any(k in low for k in ("wallpaper", "theme", "accent", "clock", "zen", "appearance", "blur")):
            return AxisResponse(
                reply="Bringing up the Aether Customization Studio. Highlighting wallpapers, shell layout, and accent controls.",
                guide_target="appearance_studio",
                callout="Customization Studio",
                open_app="settings",
                settings_tab="appearance",
            )
        if any(k in low for k in ("exe", "apk", "appimage", "drop", "file", "software", "install")):
            return AxisResponse(
                reply="No store download needed. Drop any .exe, .msi, .AppImage, or .apk right onto this highlighted zone to run it.",
                guide_target="dropin_zone",
                callout="Drop & Run Any File",
                open_app="files",
            )
        if any(k in low for k in ("switch os", "dual boot", "dual-boot", "windows", "grub", "boot")):
            return AxisResponse(
                reply="Highlighting your dual-boot & GRUB startup controls. Single-boot PCs auto-hide Switch OS cleanly.",
                guide_target="switch_os_settings",
                callout="Dual-Boot & Switch OS",
                open_app="settings",
                settings_tab="gaming",
            )
        if any(k in low for k in ("audio", "speaker", "headphone", "buds", "bluetooth", "controller")):
            return AxisResponse(
                reply="Highlighting PipeWire audio outputs and Bluetooth devices—also reachable from the Dynamic Island or F1 Quick HUD.",
                guide_target="audio_bt_island",
                callout="Audio & Bluetooth",
                open_app="settings",
                settings_tab="network",
            )
        if any(k in low for k in ("rollback", "update", "snapshot", "bootc", "pin")):
            return AxisResponse(
                reply="Pointing to your immutable bootc deployments. Pin known-good builds or queue a safe 1-click rollback here.",
                guide_target="rollback_manager",
                callout="Atomic Rollback",
                open_app="settings",
                settings_tab="system",
            )
        if any(k in low for k in ("terminal", "konsole", "bash", "command", "ls")):
            return AxisResponse(
                reply="Pointing to Konsole on the Spine. Full GNU/Linux commands, pipes, and live Files sync are standing by.",
                guide_target="spine_terminal",
                callout="Konsole Bash Shell",
                open_app="terminal",
            )
        if any(k in low for k in ("y axis", "x axis", "z axis", "invert")):
            return AxisResponse(
                reply=f'Heard "{prompt}" cleanly without wake-word confusion. Controller & Android axis mapping lives in Waydroid / Gaming settings.',
                guide_target="android_panel",
                callout="Input & Axis Mapping",
                open_app="settings",
                settings_tab="android",
            )
        return AxisResponse(
            reply=f'Copy that—received "{prompt}". My custom brain slot is standing by whenever you connect one; ask me where any VortexOS control lives and I\'ll highlight it.',
            guide_target="vortex_island",
            callout="Dynamic Hardware Island",
        )
