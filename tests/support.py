"""Helpers for rd_gate tests that spin up temporary git repos."""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest
from io import StringIO
from pathlib import Path

from rd_gate.cli import main
from rd_gate.protocol import load_state, save_state

PACKAGE_ROOT = Path(__file__).resolve().parent.parent
REAL_TEST_COMMAND = ["python3", "-c", "print('ok')"]

UNDERSTANDING = "# 共同理解\n\n最小产品：用户能完成主路径。\n"
PRODUCT_DESIGN = "# 产品设计\n\n用户打开产品，沿主路径走完；失败时退回起点。\n"
SPEC = (
    "# 规格\n\n"
    "## SPEC-001 主路径可完成\n\n用户能走完主路径。\n\n"
    "## SPEC-002 失败可退\n\n失败时能退回起点。\n"
)
TICKET_1 = "# T-001 主路径\n\n覆盖：SPEC-001\n"
TICKET_2 = "# T-002 失败退回\n\n覆盖：SPEC-002\n"
CROSS_CHECK = "没有冲突、含糊、遗漏。\n\nRD_GATE_CROSS_CHECK: CLEAN\n"
VERIFICATION = "缺陷清零。\n\nRD_GATE_VERIFICATION: ZERO_DEFECT\n"


class RepoTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.repo = Path(tempfile.mkdtemp(prefix="rd-gate-test-"))
        self.addCleanup(shutil.rmtree, self.repo, True)

    def write(self, rel: str, text: str) -> Path:
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def read(self, rel: str) -> str:
        return (self.repo / rel).read_text(encoding="utf-8")

    def gate(self, *args: str, expect: int = 0) -> tuple[int, str, str]:
        stdout = StringIO()
        stderr = StringIO()
        code = main(["--repo", str(self.repo), *args], stdout=stdout, stderr=stderr)
        out, err = stdout.getvalue(), stderr.getvalue()
        if code != expect:
            self.fail(
                f"rd_gate {args!r} exited {code}, expected {expect}\n"
                f"stdout:\n{out}\nstderr:\n{err}"
            )
        return code, out, err

    def git(self, *args: str, expect: int = 0, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        merged = os.environ.copy()
        merged.setdefault("GIT_AUTHOR_NAME", "Test")
        merged.setdefault("GIT_AUTHOR_EMAIL", "test@example.com")
        merged.setdefault("GIT_COMMITTER_NAME", "Test")
        merged.setdefault("GIT_COMMITTER_EMAIL", "test@example.com")
        existing_pythonpath = merged.get("PYTHONPATH", "")
        merged["PYTHONPATH"] = (
            f"{PACKAGE_ROOT}{os.pathsep}{existing_pythonpath}"
            if existing_pythonpath
            else str(PACKAGE_ROOT)
        )
        if env:
            merged.update(env)
        result = subprocess.run(
            ["git", *args],
            cwd=self.repo,
            capture_output=True,
            text=True,
            env=merged,
        )
        if result.returncode != expect:
            self.fail(
                f"git {args!r} exited {result.returncode}, expected {expect}\n"
                f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}"
            )
        return result

    def init_git(self) -> None:
        self.git("init", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("config", "commit.gpgsign", "false")

    def commit_all(self, message: str) -> None:
        self.git("add", "-A")
        self.git("commit", "-m", message)

    def configure_test_command(self, command: list[str] | None = None) -> None:
        state = load_state(self.repo)
        state["config"]["test_command"] = list(command or REAL_TEST_COMMAND)
        save_state(self.repo, state)

    def write_min_docs(self) -> None:
        self.write("docs/rd/understanding.md", UNDERSTANDING)
        self.write("docs/rd/product-design.md", PRODUCT_DESIGN)
        self.write("docs/rd/spec.md", SPEC)
        self.write("docs/rd/tickets/T-001.md", TICKET_1)
        self.write("docs/rd/tickets/T-002.md", TICKET_2)
        self.write("docs/rd/cross-check.md", CROSS_CHECK)

    def reach_design(self) -> None:
        self.gate("init")
        self.init_git()
        self.write("docs/rd/understanding.md", UNDERSTANDING)
        self.commit_all("init understanding")
        self.gate("approve", "understanding", "--approver", "mi")
        self.gate("advance")

    def reach_implement(self) -> None:
        self.reach_design()
        self.write_min_docs()
        self.configure_test_command()
        self.commit_all("three-layer design")
        self.gate("approve", "design", "--approver", "mi")
        self.gate("advance")
