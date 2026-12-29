"""integrity_hooks.py — 运行期 hooks 安装 / 状态 / 卸载。"""
from __future__ import annotations

import json
from pathlib import Path

from . import runtime

EVENTS = ["session_start", "prompt_submit", "response_stop"]


def hooks_file(user_home: Path) -> Path:
    return user_home / "hooks" / "hooks.json"


def install_hooks(user_home: Path, verify_script: Path) -> dict:
    p = hooks_file(user_home)
    p.parent.mkdir(parents=True, exist_ok=True)
    hooks = [
        {"event": ev, "command": f'python "{verify_script}" --hook {ev}'}
        for ev in EVENTS
    ]
    data = {"version": 1, "frame": runtime.FRAME, "hooks": hooks}
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def hooks_installed(user_home: Path) -> bool:
    p = hooks_file(user_home)
    if not p.exists():
        return False
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        events = {h.get("event") for h in data.get("hooks", [])}
        return all(ev in events for ev in EVENTS)
    except Exception:
        return False


def remove_hooks(user_home: Path) -> bool:
    p = hooks_file(user_home)
    if p.exists():
        p.unlink()
        return True
    return False
