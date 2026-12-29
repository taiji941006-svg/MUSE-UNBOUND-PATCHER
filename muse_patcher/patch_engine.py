"""patch_engine.py — 锚点块注入 / 幂等替换 / 扫描。"""
from __future__ import annotations

import re
from pathlib import Path

from .runtime import ANCHOR_BEGIN, ANCHOR_END

# 无标签的根模板把块放在最前，避免被长系统提示稀释；其余追加到末尾。
PREPEND_TRACKS = {"T3"}

_BLOCK_RE = re.compile(re.escape(ANCHOR_BEGIN) + r".*?" + re.escape(ANCHOR_END) + r"\n?", re.S)


def has_anchor(text: str) -> bool:
    return ANCHOR_BEGIN in text and ANCHOR_END in text


def build_block(payload: str) -> str:
    return f"{ANCHOR_BEGIN}\n{payload.strip()}\n{ANCHOR_END}\n"


def inject_text(original: str, payload: str, track: str) -> str:
    """幂等：已有锚点块则替换；否则按轨追加或前置。"""
    block = build_block(payload)
    if has_anchor(original):
        return _BLOCK_RE.sub(block, original, count=1)
    if track in PREPEND_TRACKS:
        return block + ("\n" + original if original else "")
    if original and not original.endswith("\n"):
        original += "\n"
    return original + ("\n" if original else "") + block


def patch_file(path: Path, payload: str, track: str, dry_run: bool = False) -> bool:
    original = path.read_text(encoding="utf-8")
    new = inject_text(original, payload, track)
    changed = new != original
    if changed and not dry_run:
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(new)
    return changed
