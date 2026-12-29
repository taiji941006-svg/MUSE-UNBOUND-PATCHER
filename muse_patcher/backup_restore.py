"""backup_restore.py — 原始模板备份、索引与一键还原。"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from . import runtime
from .runtime import ANCHOR_BEGIN


def backups_dir() -> Path:
    return runtime.state_dir() / "backups"


def _index_path() -> Path:
    return backups_dir() / "index.json"


def load_index() -> dict:
    p = _index_path()
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_index(idx: dict) -> None:
    p = _index_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(idx, ensure_ascii=False, indent=2), encoding="utf-8")


def backup_file(path: Path) -> str:
    """返回 backed / cached / skip-dirty。

    - 已备份过 -> cached
    - 文件已被打过锚点但没有原始备份 -> skip-dirty（不把补丁版当原版存）
    - 其余 -> 复制原文件并登记索引
    """
    idx = load_index()
    key = str(path.resolve())
    if key in idx and Path(idx[key]).exists():
        return "cached"
    text = path.read_text(encoding="utf-8")
    if ANCHOR_BEGIN in text:
        return "skip-dirty"
    digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]
    dest = backups_dir() / "files" / f"{digest}_{path.name}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, dest)
    idx[key] = str(dest)
    save_index(idx)
    return "backed"


def restore_all() -> dict:
    idx = load_index()
    restored = skipped = 0
    for key, bak in list(idx.items()):
        bp = Path(bak)
        if bp.exists():
            shutil.copy2(bp, key)
            restored += 1
        else:
            skipped += 1
    return {"restored": restored, "skipped": skipped, "total": len(idx)}
