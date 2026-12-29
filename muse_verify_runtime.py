#!/usr/bin/env python3
"""muse_verify_runtime.py — 运行期校验与 hook 回调。

不带 --hook：打印六轨矩阵，全绿返回 0。
带 --hook <event>：
  - session_start / prompt_submit：若有轨缺锚点，自动重新注入
  - response_stop：只校验，缺锚点返回 2
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from muse_patcher import patch_engine, platform_probe, runtime, verify_report

EVENTS = ("session_start", "prompt_submit", "response_stop")


def log(line: str) -> None:
    p = runtime.state_dir() / "hook.log"
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {line}\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="muse_verify_runtime.py")
    ap.add_argument("--hook", choices=EVENTS)
    ap.add_argument("--home")
    ap.add_argument("--user-home")
    args = ap.parse_args(argv)

    home = platform_probe.find_home(args.home)
    user_home = platform_probe.find_user_home(args.user_home)
    if home is None:
        return 1
    tracks = platform_probe.discover_tracks(home, user_home)
    res = verify_report.verify_tracks(tracks)

    if not args.hook:
        print(verify_report.render_matrix(res))
        return 0 if res["ok"] else 1

    if res["ok"]:
        return 0
    if args.hook == "response_stop":
        log(f"hook={args.hook} missing anchor -> 2")
        return 2

    payload = runtime.load_payload()
    for tid, files in tracks.items():
        for f in files:
            patch_engine.patch_file(f, payload, tid)
    res = verify_report.verify_tracks(tracks)
    log(f"hook={args.hook} re-applied ok={res['ok']}")
    return 0 if res["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
