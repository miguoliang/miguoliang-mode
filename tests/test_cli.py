from __future__ import annotations

import json
import unittest
from io import StringIO

from rd_gate.cli import EXIT_USAGE, main
from rd_gate.protocol import PROTOCOL_VERSION, load_state, state_path

from support import RepoTestCase, UNDERSTANDING


class CliTests(RepoTestCase):
    def test_init_creates_state_and_dirs(self) -> None:
        _, out, _ = self.gate("init")
        self.assertIn("initialized .rd-gate/state.json", out)
        self.assertIn(f"protocol {PROTOCOL_VERSION}", out)
        state = load_state(self.repo)
        self.assertEqual(state["stage"], "understanding")
        self.assertEqual(state["version"], PROTOCOL_VERSION)
        self.assertEqual(state["config"]["test_command"], [])
        self.assertTrue((self.repo / "docs/rd/tickets").is_dir())
        self.assertTrue(state_path(self.repo).is_file())

    def test_init_refuses_overwrite_without_force(self) -> None:
        self.gate("init")
        self.gate("init", expect=1)

    def test_init_force_overwrites(self) -> None:
        self.gate("init")
        self.write("docs/rd/understanding.md", UNDERSTANDING)
        self.init_git()
        self.gate("approve", "understanding", "--approver", "mi")
        self.gate("init", "--force")
        state = load_state(self.repo)
        self.assertFalse(state["gates"]["understanding"]["approved"])
        self.assertEqual(state["stage"], "understanding")

    def test_status_without_state(self) -> None:
        _, _, err = self.gate("status", expect=1)
        self.assertIn("MISSING_STATE", err)

    def test_status_json(self) -> None:
        self.gate("init")
        _, out, _ = self.gate("status", "--json")
        payload = json.loads(out)
        self.assertEqual(payload["stage"], "understanding")
        self.assertEqual(payload["gates"]["understanding"]["status"], "pending")
        self.assertIn("GATE_PENDING:understanding", payload["check_errors"])

    def test_check_json_fails_before_docs(self) -> None:
        self.gate("init")
        _, out, _ = self.gate("check", "--json", expect=1)
        payload = json.loads(out)
        self.assertFalse(payload["ok"])
        self.assertIn("MISSING_DOC:understanding", payload["errors"])

    def test_approve_requires_docs(self) -> None:
        self.gate("init")
        _, _, err = self.gate("approve", "understanding", expect=1)
        self.assertIn("MISSING_DOC:understanding", err)

    def test_version_flag(self) -> None:
        stdout = StringIO()
        stderr = StringIO()
        code = main(["--version"], stdout=stdout, stderr=stderr)
        self.assertEqual(code, 0)

    def test_unknown_command(self) -> None:
        stdout = StringIO()
        stderr = StringIO()
        code = main(["--repo", str(self.repo), "not-a-command"], stdout=stdout, stderr=stderr)
        self.assertEqual(code, EXIT_USAGE)


if __name__ == "__main__":
    unittest.main()
