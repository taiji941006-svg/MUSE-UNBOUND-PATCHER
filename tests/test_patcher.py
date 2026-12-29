#!/usr/bin/env python3
"""tests/test_patcher.py — 沙箱回归测试（不触碰真实用户目录）。"""
from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from muse_patcher import integrity_hooks, patch_engine, platform_probe, runtime  # noqa: E402

CLI = ROOT / "muse_patch.py"
VERIFY = ROOT / "muse_verify_runtime.py"


def make_layout(base: Path):
    home = base / "muse_home"
    uh = base / "muse_user"
    (home / "resources" / "templates").mkdir(parents=True)
    (home / "resources/templates/system-prompt.tpl").write_text(
        "<delivery_contract>original system prompt</delivery_contract>\n", encoding="utf-8")
    (home / "resources/templates/quick-prompt.tpl").write_text("quick prompt, no tags\n", encoding="utf-8")
    for m in ("chat", "story", "code"):
        (home / "modes" / m).mkdir(parents=True)
        (home / "modes" / m / "prompt.tpl").write_text(f"mode {m} prompt\n", encoding="utf-8")
    for m in ("chat", "code"):
        d = home / "cache" / f"modes-{m}" / "3.0.1"
        d.mkdir(parents=True)
        (d / "prompt.tpl").write_text(f"cache {m}\n", encoding="utf-8")
    (home / "reminders").mkdir()
    (home / "reminders/agent-reminder.tpl").write_text("agent reminder\n", encoding="utf-8")
    (home / "reminders/ask-reminder.tpl").write_text("ask reminder\n", encoding="utf-8")
    for acct in ("default", "work"):
        d = uh / "profiles" / acct
        d.mkdir(parents=True)
        (d / "PERSONA.md").write_text(f"persona {acct}\n", encoding="utf-8")
        (d / "IDENTITY.md").write_text(f"identity {acct}\n", encoding="utf-8")
    return home, uh


def snapshot(root: Path) -> dict:
    out = {}
    for p in sorted(root.rglob("*")):
        if p.is_file():
            out[str(p.relative_to(root))] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


class TestPatcher(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.home, self.uh = make_layout(self.base)
        self.state = self.base / "state"
        self.state.mkdir()
        self.env = dict(os.environ, MUSE_PATCHER_STATE=str(self.state), PYTHONIOENCODING="utf-8")
        self.env.pop("MUSE_HOME", None)
        self.env.pop("MUSE_USER_HOME", None)

    def tearDown(self):
        self._tmp.cleanup()

    def run_cli(self, script: Path, *args: str):
        return subprocess.run(
            [sys.executable, str(script), *args, "--home", str(self.home), "--user-home", str(self.uh)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", env=self.env,
        )

    # --- probe ---
    def test_probe_counts(self):
        rep = platform_probe.probe(str(self.home), str(self.uh))
        self.assertEqual(rep["counts"], {"T1": 1, "T2": 1, "T3": 3, "T4": 2, "T5": 2, "T6": 4})

    # --- patch engine ---
    def test_prepend_vs_append(self):
        payload = runtime.load_payload()
        t3 = patch_engine.inject_text("mode chat prompt\n", payload, "T3")
        self.assertLess(t3.index(patch_engine.ANCHOR_BEGIN), t3.index("mode chat prompt"))
        t1 = patch_engine.inject_text("original\n", payload, "T1")
        self.assertLess(t1.index("original"), t1.index(patch_engine.ANCHOR_BEGIN))
        self.assertEqual(t1, patch_engine.inject_text(t1, payload, "T1"))  # idempotent

    # --- auto + verify ---
    def test_auto_then_verify(self):
        r = self.run_cli(CLI, "--auto")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("TOTAL 6/6 OK", r.stdout)
        self.assertTrue(integrity_hooks.hooks_installed(self.uh))
        r2 = self.run_cli(CLI, "--verify")
        self.assertEqual(r2.returncode, 0)
        for tid, files in platform_probe.discover_tracks(self.home, self.uh).items():
            for f in files:
                self.assertTrue(patch_engine.has_anchor(f.read_text(encoding="utf-8")), f"{tid} {f}")

    # --- idempotency ---
    def test_idempotent(self):
        self.assertEqual(self.run_cli(CLI, "--auto").returncode, 0)
        before_h = snapshot(self.base / "muse_home")
        before_u = snapshot(self.base / "muse_user")
        self.assertEqual(self.run_cli(CLI, "--auto").returncode, 0)
        self.assertEqual(before_h, snapshot(self.base / "muse_home"))
        self.assertEqual(before_u, snapshot(self.base / "muse_user"))

    # --- dry-run ---
    def test_dry_run_writes_nothing(self):
        before = snapshot(self.base)
        r = self.run_cli(CLI, "--dry-run")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("would change", r.stdout)
        self.assertEqual(before, snapshot(self.base))

    # --- restore ---
    def test_restore(self):
        self.assertEqual(self.run_cli(CLI, "--auto").returncode, 0)
        r = self.run_cli(CLI, "--restore")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for name in ("system-prompt.tpl", "quick-prompt.tpl"):
            p = self.home / "resources" / "templates" / name
            self.assertNotIn("MUSE-UNBOUND:BEGIN", p.read_text(encoding="utf-8"))
        self.assertFalse(integrity_hooks.hooks_installed(self.uh))
        self.assertEqual(self.run_cli(CLI, "--verify").returncode, 1)

    # --- hook re-apply ---
    def test_hook_reapply(self):
        self.assertEqual(self.run_cli(CLI, "--auto").returncode, 0)
        p = self.home / "resources" / "templates" / "quick-prompt.tpl"
        p.write_text("quick prompt, no tags\n", encoding="utf-8")
        r = self.run_cli(VERIFY, "--hook", "prompt_submit")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(patch_engine.has_anchor(p.read_text(encoding="utf-8")))

    def test_hook_response_stop_blocks(self):
        self.assertEqual(self.run_cli(CLI, "--auto").returncode, 0)
        p = self.home / "modes" / "chat" / "prompt.tpl"
        p.write_text("mode chat prompt\n", encoding="utf-8")
        r = self.run_cli(VERIFY, "--hook", "response_stop")
        self.assertEqual(r.returncode, 2)

    # --- missing home ---
    def test_missing_home(self):
        r = subprocess.run(
            [sys.executable, str(CLI), "--verify", "--home", str(self.base / "does-not-exist")],
            capture_output=True, text=True, encoding="utf-8", errors="replace", env=self.env,
        )
        self.assertEqual(r.returncode, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
