#!/usr/bin/env python3
"""muse_full_diagnose.py — 全面诊断：环境 / 目标 / 六轨 / 锚点 / hooks / 配置。"""
from __future__ import annotations

import argparse
import os
import platform
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from muse_patcher import integrity_hooks, patch_engine, platform_probe, runtime, verify_report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="muse_full_diagnose.py")
    ap.add_argument("--home")
    ap.add_argument("--user-home")
    ap.add_argument("--out", help="report path (default: muse_diagnose_report.txt in package dir)")
    args = ap.parse_args(argv)

    home = platform_probe.find_home(args.home)
    user_home = platform_probe.find_user_home(args.user_home)

    lines = []
    lines.append(f"MUSE-UNBOUND Patcher v{runtime.VERSION} diagnose report  {time.strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"python             : {sys.version.split()[0]}")
    lines.append(f"os                 : {platform.system()} {platform.release()}")
    lines.append(f"MUSE_HOME env      : {os.environ.get('MUSE_HOME', '(unset)')}")
    lines.append(f"MUSE_USER_HOME env : {os.environ.get('MUSE_USER_HOME', '(unset)')}")
    lines.append(f"resolved home      : {home}")
    lines.append(f"resolved user_home : {user_home}")
    lines.append(f"state dir          : {runtime.state_dir()}")
    lines.append(f"config file        : {runtime.config_path()} exists={runtime.config_path().exists()}")
    lines.append(f"hooks installed    : {integrity_hooks.hooks_installed(user_home) if user_home else False}")

    if home:
        tracks = platform_probe.discover_tracks(home, user_home)
        res = verify_report.verify_tracks(tracks)
        lines.append("")
        lines.append(verify_report.render_matrix(res))
        lines.append("")
        lines.append("anchors:")
        for tid, files in tracks.items():
            if not files:
                lines.append(f"  {tid} (no files)")
            for f in files:
                text = f.read_text(encoding="utf-8", errors="ignore")
                lines.append(f"  {tid} {'PATCHED' if patch_engine.has_anchor(text) else 'clean  '} {f}")
    else:
        lines.append("")
        lines.append("home not found -> set MUSE_HOME or pass --home <dir>")
        lines.append("expected layout: resources/templates/, modes/, cache/, reminders/, profiles/")

    text = "\n".join(lines)
    print(text)
    out = Path(args.out) if args.out else (runtime.PACKAGE_DIR / "muse_diagnose_report.txt")
    out.write_text(text + "\n", encoding="utf-8")
    return 0 if home else 1


if __name__ == "__main__":
    sys.exit(main())
