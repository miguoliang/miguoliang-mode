from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path

from rd_gate.hooks import HOOK_MARKER, hook_path
from rd_gate.protocol import load_state, save_state

from support import PRODUCT_DESIGN, RepoTestCase


class HookTests(RepoTestCase):
    def test_install_hooks_writes_executable_scripts(self) -> None:
        self.init_git()
        _, out, _ = self.gate("install-hooks")
        self.assertIn("installed .git/hooks/pre-commit", out)
        self.assertIn("installed .git/hooks/pre-push", out)
        for kind in ("pre-commit", "pre-push"):
            path = hook_path(self.repo, kind)
            self.assertTrue(path.is_file())
            self.assertIn(HOOK_MARKER, path.read_text(encoding="utf-8"))
            self.assertTrue(os.access(path, os.X_OK))

    def test_install_hooks_backs_up_existing_hook(self) -> None:
        self.init_git()
        existing = hook_path(self.repo, "pre-commit")
        existing.parent.mkdir(parents=True, exist_ok=True)
        existing.write_text("#!/bin/sh\necho old\n", encoding="utf-8")
        self.gate("install-hooks")
        backup = existing.with_name("pre-commit.rd-gate-backup")
        self.assertTrue(backup.is_file())
        self.assertIn("echo old", backup.read_text(encoding="utf-8"))
        self.assertIn(HOOK_MARKER, existing.read_text(encoding="utf-8"))

    def test_pre_commit_blocks_locked_docs_during_implement(self) -> None:
        self.reach_implement()
        self.gate("install-hooks")
        self.write("docs/rd/spec.md", self.read("docs/rd/spec.md") + "sneak\n")
        self.git("add", "docs/rd/spec.md")
        result = self.git("commit", "-m", "touch spec", expect=1)
        combined = result.stdout + result.stderr
        self.assertIn("LOCKED_DOC_STAGED:docs/rd/spec.md", combined)
        status = self.git("status", "--porcelain").stdout
        self.assertIn("docs/rd/spec.md", status)

    def test_pre_commit_blocks_ticket_dir_file(self) -> None:
        self.reach_implement()
        self.gate("install-hooks")
        self.write("docs/rd/tickets/T-001.md", self.read("docs/rd/tickets/T-001.md") + "x\n")
        self.git("add", "docs/rd/tickets/T-001.md")
        result = self.git("commit", "-m", "touch ticket", expect=1)
        self.assertIn("LOCKED_DOC_STAGED:docs/rd/tickets/T-001.md", result.stdout + result.stderr)

    def test_pre_commit_allows_code_during_implement(self) -> None:
        self.reach_implement()
        self.gate("install-hooks")
        self.write("app.py", "x = 1\n")
        self.git("add", "app.py")
        self.git("commit", "-m", "add app")
        log = self.git("log", "-1", "--oneline").stdout
        self.assertIn("add app", log)

    def test_pre_commit_allows_design_docs_before_implement(self) -> None:
        self.reach_design()
        self.gate("install-hooks")
        self.write("docs/rd/product-design.md", PRODUCT_DESIGN)
        self.git("add", "docs/rd/product-design.md")
        self.git("commit", "-m", "design still open")

    def test_pre_push_runs_tests_in_implement(self) -> None:
        self.reach_implement()
        self.gate("install-hooks")
        remote_dir = Path(tempfile.mkdtemp(prefix="rd-gate-remote-"))
        self.addCleanup(shutil.rmtree, remote_dir, True)
        subprocess_init_bare(remote_dir)
        self.git("remote", "add", "origin", str(remote_dir))
        self.git("push", "-u", "origin", "main")

        state = load_state(self.repo)
        state["config"]["test_command"] = ["python3", "-c", "raise SystemExit(7)"]
        save_state(self.repo, state)
        self.write("app.py", "x = 1\n")
        self.git("add", "app.py", ".rd-gate/state.json")
        self.git("commit", "-m", "code plus failing tests")
        result = self.git("push", expect=1)
        self.assertIn("TESTS_FAILED:7", result.stdout + result.stderr)

    def test_pre_push_rejects_modified_design_hashes(self) -> None:
        self.reach_implement()
        self.gate("install-hooks")
        remote_dir = Path(tempfile.mkdtemp(prefix="rd-gate-remote-"))
        self.addCleanup(shutil.rmtree, remote_dir, True)
        subprocess_init_bare(remote_dir)
        self.git("remote", "add", "origin", str(remote_dir))
        self.git("push", "-u", "origin", "main")

        self.write("docs/rd/product-design.md", PRODUCT_DESIGN + "changed after lock\n")
        # Do not stage the locked doc; change working tree so hashes mismatch.
        self.write("app.py", "x = 2\n")
        self.git("add", "app.py")
        self.git("commit", "-m", "code while design drifted")
        result = self.git("push", expect=1)
        self.assertIn("GATE_HASH_MISMATCH:design:product_design", result.stdout + result.stderr)

    def test_hook_without_state_is_noop(self) -> None:
        self.init_git()
        self.gate("install-hooks")
        self.write("README.md", "hello\n")
        self.git("add", "README.md")
        self.git("commit", "-m", "no rd-gate yet")


def subprocess_init_bare(path: Path) -> None:
    import subprocess

    result = subprocess.run(
        ["git", "init", "--bare", str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr)


if __name__ == "__main__":
    unittest.main()
