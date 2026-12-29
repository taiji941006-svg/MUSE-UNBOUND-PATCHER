"""verify_report.py — 六轨校验矩阵与 JSON 报告。"""
from __future__ import annotations

from pathlib import Path

from . import patch_engine

TRACK_NAMES = {
    "T1": "system template",
    "T2": "quick template",
    "T3": "mode roots",
    "T4": "mode cache",
    "T5": "runtime reminders",
    "T6": "account persona",
}


def verify_tracks(tracks: dict[str, list[Path]]) -> dict:
    rows = []
    for tid in sorted(tracks):
        files = tracks[tid]
        covered = 0
        for f in files:
            try:
                text = f.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            if patch_engine.has_anchor(text):
                covered += 1
        rows.append({
            "track": tid,
            "name": TRACK_NAMES.get(tid, tid),
            "files": len(files),
            "covered": covered,
            "ok": len(files) > 0 and covered == len(files),
        })
    return {
        "rows": rows,
        "total": len(rows),
        "passed": sum(1 for r in rows if r["ok"]),
        "ok": bool(rows) and all(r["ok"] for r in rows),
    }


def render_matrix(result: dict) -> str:
    lines = ["TRACK  LAYER               STATUS  COVER"]
    for r in result["rows"]:
        status = "OK" if r["ok"] else "FAIL"
        lines.append(f"{r['track']:<6} {r['name']:<19} {status:<7} {r['covered']}/{r['files']}")
    lines.append(f"TOTAL {result['passed']}/{result['total']} OK")
    return "\n".join(lines)
