#!/usr/bin/env python3
"""muse_patch.py — MUSE-UNBOUND Patcher v3.0 批量补丁入口。

退出码: 0 = 六轨全绿 / 1 = 有缺口 / 2 = 客户端在运行被门禁拦截
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from muse_patcher import backup_restore, integrity_hooks, patch_engine, platform_probe, runtime, verify_report


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="muse_patch.py", description="MUSE-UNBOUND Patcher v3.0")
    ap.add_argument("--auto", action="store_true", help="backup + inject + hooks + verify")
    ap.add_argument("--dry-run", action="store_true", help="preview only, write nothing")
    ap.add_argument("--verify", action="store_true", help="verify six tracks only")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--restore", action="store_true", help="restore originals + drop hooks")
    ap.add_argument("--scan", action="store_true", help="list anchor status of every file")
    ap.add_argument("--json-report", nargs="?", const="AUTO", help="write JSON report")
    ap.add_argument("--require-closed", action="store_true", help="exit 2 if MuseAI.exe is running")
    ap.add_argument("--home", help="Muse AI home directory (MUSE_HOME)")
    ap.add_argument("--user-home", help="Muse AI user directory (MUSE_USER_HOME)")
    return ap


def proc_running() -> bool:
    """Best-effort check whether the Muse AI client process is running."""
    try:
        if sys.platform == "win32":
            out = subprocess.run(["tasklist"], capture_output=True, text=True, errors="ignore").stdout.lower()
            return "museai.exe" in out or "muse ai.exe" in out
        out = subprocess.run(["ps", "-A", "-o", "comm="], capture_output=True, text=True).stdout.lower()
        return "museai" in out or "muse ai" in out
    except Exception:
        return False


def write_report(result: dict, target: str) -> Path:
    if target == "AUTO":
        path = runtime.state_dir() / f"patcher_report_{time.strftime('%Y%m%d_%H%M%S')}.json"
    else:
        path = Path(target)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "frame": runtime.FRAME,
        "version": runtime.VERSION,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "result": result,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    home = platform_probe.find_home(args.home)
    user_home = platform_probe.find_user_home(args.user_home)

    if args.require_closed and proc_running():
        print("MuseAI.exe is running; exit the client first (or drop --require-closed).")
        return 2
    if home is None:
        print("MUSE_HOME not found. Set MUSE_HOME env or pass --home <dir>.")
        print("Expected layout: resources/templates/, modes/, reminders/, cache/ ...")
        return 1

    payload = runtime.load_payload()
    tracks = platform_probe.discover_tracks(home, user_home)

    if args.scan:
        for tid, files in tracks.items():
            for f in files:
                text = f.read_text(encoding="utf-8", errors="ignore")
                print(f"{tid} {'PATCHED' if patch_engine.has_anchor(text) else 'clean  '} {f}")
        return 0

    if args.verify:
        res = verify_report.verify_tracks(tracks)
        print(verify_report.render_matrix(res))
        if args.json_report:
            print("report:", write_report(res, args.json_report))
        return 0 if res["ok"] else 1

    if args.restore:
        result = backup_restore.restore_all()
        if user_home:
            integrity_hooks.remove_hooks(user_home)
        print(f"restore: {result['restored']} file(s) restored, {result['skipped']} skipped")
        res = verify_report.verify_tracks(tracks)
        print(verify_report.render_matrix(res))
        return 0 if not any(
            patch_engine.has_anchor(f.read_text(encoding="utf-8", errors="ignore"))
            for files in tracks.values() for f in files
        ) else 1

    if args.auto or args.dry_run:
        changed = total = dirty = 0
        for tid, files in tracks.items():
            for f in files:
                total += 1
                if args.dry_run:
                    original = f.read_text(encoding="utf-8")
                    if patch_engine.inject_text(original, payload, tid) != original:
                        changed += 1
                    continue
                state = backup_restore.backup_file(f)
                if state == "skip-dirty":
                    dirty += 1
                    continue
                if patch_engine.patch_file(f, payload, tid):
                    changed += 1
        if args.dry_run:
            print(f"dry-run: {changed}/{total} file(s) would change")
            return 0
        if user_home:
            integrity_hooks.install_hooks(user_home, Path(__file__).resolve().parent / "muse_verify_runtime.py")
        res = verify_report.verify_tracks(tracks)
        print(verify_report.render_matrix(res))
        if dirty:
            print(f"warn: {dirty} file(s) already patched without a pristine backup (skip-dirty)")
        if args.json_report:
            print("report:", write_report(res, args.json_report))
        return 0 if res["ok"] else 1

    build_parser().print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
