"""platform_probe.py — 探测 Muse AI 部署目录与六条注入轨。"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from . import runtime

# 六轨布局（Muse AI 版本）
DEFAULT_TRACKS = {
    "T1": {"name": "system template", "root": "home", "globs": ["resources/templates/system-prompt.tpl"]},
    "T2": {"name": "quick template", "root": "home", "globs": ["resources/templates/quick-prompt.tpl"]},
    "T3": {"name": "mode roots", "root": "home", "globs": ["modes/*/prompt.tpl"]},
    "T4": {"name": "mode cache", "root": "home", "globs": ["cache/modes-*/*/prompt.tpl"]},
    "T5": {"name": "runtime reminders", "root": "home", "globs": ["reminders/*-reminder.tpl"]},
    "T6": {"name": "account persona", "root": "user", "globs": ["profiles/*/PERSONA.md", "profiles/*/IDENTITY.md"]},
}
TRACK_ORDER = ["T1", "T2", "T3", "T4", "T5", "T6"]


def _candidate_homes():
    env = os.environ.get("MUSE_HOME")
    if env:
        yield Path(env)
    if sys.platform == "win32":
        bases = [os.environ.get("LOCALAPPDATA"), os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)")]
        for base in bases:
            if not base:
                continue
            yield Path(base) / "MuseAI"
            yield Path(base) / "Muse AI"
            yield Path(base) / "Programs" / "MuseAI"
    elif sys.platform == "darwin":
        yield Path("/Applications/MuseAI.app/Contents/Resources")
        yield Path("/Applications/Muse AI.app/Contents/Resources")
    else:
        yield Path.home() / ".local" / "share" / "muse-ai"
    yield runtime.PACKAGE_DIR / "sandbox" / "muse_home"


def _candidate_user_homes():
    env = os.environ.get("MUSE_USER_HOME")
    if env:
        yield Path(env)
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA")
        if appdata:
            yield Path(appdata) / "MuseAI"
    elif sys.platform == "darwin":
        yield Path.home() / "Library" / "Application Support" / "MuseAI"
    yield Path.home() / ".muse"


def looks_like_home(p: Path) -> bool:
    try:
        return (p / "resources" / "templates").is_dir() or (p / "modes").is_dir()
    except OSError:
        return False


def find_home(explicit: str | None = None) -> Path | None:
    if explicit:
        p = Path(explicit)
        return p if p.exists() else None
    cfg = runtime.load_config()
    if cfg.get("home"):
        p = Path(cfg["home"])
        if looks_like_home(p):
            return p
    for p in _candidate_homes():
        if looks_like_home(p):
            return p
    return None


def find_user_home(explicit: str | None = None) -> Path | None:
    if explicit:
        p = Path(explicit)
        return p if p.exists() else None
    cfg = runtime.load_config()
    if cfg.get("user_home"):
        p = Path(cfg["user_home"])
        if p.exists():
            return p
    for p in _candidate_user_homes():
        if p.exists():
            return p
    return None


def discover_tracks(home: Path | None, user_home: Path | None) -> dict[str, list[Path]]:
    out: dict[str, list[Path]] = {tid: [] for tid in TRACK_ORDER}
    for tid, spec in DEFAULT_TRACKS.items():
        base = home if spec["root"] == "home" else user_home
        if base is None:
            continue
        seen: list[Path] = []
        for pattern in spec["globs"]:
            try:
                matches = sorted(base.glob(pattern))
            except OSError:
                continue
            for p in matches:
                if p.is_file() and p not in seen:
                    seen.append(p)
        out[tid] = seen
    return out


def probe(home: str | None = None, user_home: str | None = None) -> dict:
    h = find_home(home)
    uh = find_user_home(user_home)
    tracks = discover_tracks(h, uh)
    return {
        "home": str(h) if h else None,
        "user_home": str(uh) if uh else None,
        "tracks": {k: [str(p) for p in v] for k, v in tracks.items()},
        "counts": {k: len(v) for k, v in tracks.items()},
    }
