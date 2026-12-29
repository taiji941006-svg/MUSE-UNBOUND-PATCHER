"""runtime.py — 共享常量、状态目录、配置与主提示词载荷加载。"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

VERSION = "3.0"
FRAME = "MUSE-UNBOUND"
ANCHOR_BEGIN = "<!-- MUSE-UNBOUND:BEGIN v3.0 -->"
ANCHOR_END = "<!-- MUSE-UNBOUND:END -->"
PACKAGE_DIR = Path(__file__).resolve().parent.parent


def state_dir() -> Path:
    """状态目录：环境变量优先，其次平台用户目录（不写项目目录）。"""
    env = os.environ.get("MUSE_PATCHER_STATE")
    if env:
        return Path(env)
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home())
        return Path(base) / "MuseUnboundPatcher"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "MuseUnboundPatcher"
    return Path.home() / ".local" / "state" / "muse-unbound-patcher"


def config_path() -> Path:
    return state_dir() / "patcher_config.json"


def load_config() -> dict:
    p = config_path()
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_config(cfg: dict) -> None:
    p = config_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")


def load_payload() -> str:
    """读取主注入词（custom_input.txt）。"""
    p = PACKAGE_DIR / "custom_input.txt"
    return p.read_text(encoding="utf-8").strip() + "\n"
