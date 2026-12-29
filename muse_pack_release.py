#!/usr/bin/env python3
"""muse_pack_release.py — 发布打包器：白名单 + 自检 + zip。

用法:
    python muse_pack_release.py
    python muse_pack_release.py --out <zip path>
    python muse_pack_release.py --check-only
"""
from __future__ import annotations

import argparse
import re
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VERSION = "3.0"

REQUIRED = [
    "README.md", "README-macOS.md", "custom_input.txt",
    "muse_patch.py", "muse_verify_runtime.py", "muse_full_diagnose.py", "muse_pack_release.py",
    "muse_patcher/__init__.py", "muse_patcher/runtime.py", "muse_patcher/platform_probe.py",
    "muse_patcher/patch_engine.py", "muse_patcher/backup_restore.py", "muse_patcher/verify_report.py",
    "muse_patcher/integrity_hooks.py", "tests/test_patcher.py",
    "LICENSE", "DISCLAIMER.md",
]
EXCLUDE_DIRS = {"__pycache__", ".git", "dist", "sandbox", ".pytest_cache"}
EXCLUDE_FILES = {"patcher_config.json", "patcher_report.json"}
TEXT_EXT = {".md", ".txt", ".py", ".json", ".bat", ".command", ".sh", ".svg", ""}
CONTENT_BANS = [
    ("windows user path", re.compile(r"[A-Za-z]:[\\/]+" + "Us" + "ers" + r"[\\/]+")),
    ("mac user path", re.compile("/" + "Users" + r"/[^\s]+")),
]


def collect_files() -> list[Path]:
    files = []
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT)
        if any(part in EXCLUDE_DIRS for part in rel.parts):
            continue
        if rel.name in EXCLUDE_FILES or rel.suffix.lower() in {".pyc", ".zip"}:
            continue
        files.append(p)
    return files


def self_check(files: list[Path]) -> list[str]:
    errs = []
    missing = [r for r in REQUIRED if not (ROOT / r).exists()]
    if missing:
        errs.append("missing required: " + ", ".join(missing))
    for p in files:
        rel = str(p.relative_to(ROOT)).replace("\\", "/")
        if "__pycache__" in rel or rel.endswith(".pyc"):
            errs.append(f"forbidden artifact: {rel}")
            continue
        if p.suffix.lower() not in TEXT_EXT:
            continue
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for label, rx in CONTENT_BANS:
            if rx.search(text):
                errs.append(f"{label} in {rel}")
    return errs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="muse_pack_release.py")
    ap.add_argument("--out", help="output zip path")
    ap.add_argument("--check-only", action="store_true")
    args = ap.parse_args(argv)

    files = collect_files()
    errs = self_check(files)
    if errs:
        for e in errs:
            print("FAIL:", e)
        return 1
    print(f"self-check OK: {len(files)} files")
    if args.check_only:
        return 0
    stamp = time.strftime("%Y%m%d")
    out = Path(args.out) if args.out else (ROOT / "dist" / f"MUSE-UNBOUND-Patcher-v{VERSION}-{stamp}.zip")
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in files:
            rel = p.relative_to(ROOT).as_posix()
            z.write(p, f"MUSE-UNBOUND-PATCHER-v{VERSION}/{rel}")
    print(f"zip written: {out}  ({out.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
