from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from rd_gate.protocol import load_state

from support import CROSS_CHECK, PRODUCT_DESIGN, SPEC, TICKET_1, TICKET_2, VERIFICATION, RepoTestCase


class StageProgressionTests(RepoTestCase):
    def test_full_happy_path(self) -> None:
        self.reach_implement()
        state = load_state(self.repo)
        self.assertEqual(state["stage"], "implement")
        self.assertEqual(state["current_ticket_id"], "T-001")
        self.assertEqual(state["tickets"][0]["status"], "in_progress")
        self.assertEqual(state["tickets"][1]["status"], "pending")
        self.assertEqual(state["tickets"][0]["spec_ids"], ["SPEC-001"])

        _, out, _ = self.gate("advance")
        self.assertIn("advanced ticket -> T-002", out)
        state = load_state(self.repo)
        self.assertEqual(state["tickets"][0]["status"], "done")
        self.assertEqual(state["current_ticket_id"], "T-002")

        _, out, _ = self.gate("advance")
        self.assertIn("implement -> verify", out)
        state = load_state(self.repo)
        self.assertEqual(state["stage"], "verify")
        self.assertIsNone(state["current_ticket_id"])
        self.assertTrue(all(ticket["status"] == "done" for ticket in state["tickets"]))

        self.write("docs/rd/verification.md", VERIFICATION)
        _, out, _ = self.gate("advance")
        self.assertIn("verify -> release", out)

        self.gate("approve", "release", "--approver", "mi")
        _, out, _ = self.gate("advance")
        self.assertIn("release -> done", out)
        self.assertEqual(load_state(self.repo)["stage"], "done")
        self.gate("advance", expect=1)
        self.gate("check", expect=1)

    def test_cannot_skip_understanding_gate(self) -> None:
        self.gate("init")
        self.write("docs/rd/understanding.md", "文档在，但没批准。\n")
        _, out, err = self.gate("advance", expect=1)
        combined = out + err
        self.assertIn("GATE_PENDING:understanding", combined)

    def test_design_requires_clean_marker_and_git_sync(self) -> None:
        self.reach_design()
        self.write("docs/rd/product-design.md", PRODUCT_DESIGN)
        self.write("docs/rd/spec.md", SPEC)
        self.write("docs/rd/tickets/T-001.md", TICKET_1)
        self.write("docs/rd/tickets/T-002.md", TICKET_2)
        self.commit_all("docs without marker")
        self.gate("approve", "design", "--approver", "mi")
        _, out, err = self.gate("check", expect=1)
        self.assertIn("MISSING_DOC:cross_check", out + err)

        self.write("docs/rd/cross-check.md", "还没干净。\n")
        self.commit_all("dirty marker")
        self.gate("approve", "design", "--approver", "mi")
        _, out, err = self.gate("check", expect=1)
        self.assertIn("CROSS_CHECK_NOT_CLEAN", out + err)

        self.write("docs/rd/cross-check.md", CROSS_CHECK)
        _, out, err = self.gate("check", expect=1)
        self.assertIn("GIT_NOT_CLEAN", out + err)

        self.commit_all("clean marker")
        self.gate("approve", "design", "--approver", "mi")
        _, out, err = self.gate("check", expect=1)
        self.assertIn("TEST_COMMAND_MISSING", out + err)

        self.configure_test_command()
        self.gate("check")
        self.gate("advance")
        self.assertEqual(load_state(self.repo)["stage"], "implement")

    def test_not_on_main_blocks_design_advance(self) -> None:
        self.reach_design()
        self.write_min_docs()
        self.commit_all("design on main")
        self.gate("approve", "design", "--approver", "mi")
        self.git("checkout", "-b", "feature")
        _, out, err = self.gate("check", expect=1)
        self.assertIn("GIT_NOT_ON_MAIN:feature", out + err)

    def test_origin_ahead_blocks_design_advance(self) -> None:
        self.reach_design()
        self.write_min_docs()
        self.commit_all("design")
        self.gate("approve", "design", "--approver", "mi")
        remote = Path(tempfile.mkdtemp(prefix="rd-gate-origin-"))
        self.addCleanup(shutil.rmtree, remote, True)
        subprocess.run(
            ["git", "init", "--bare", str(remote)],
            check=True,
            capture_output=True,
            text=True,
        )
        self.git("remote", "add", "origin", str(remote))
        self.git("push", "-u", "origin", "main")
        self.write("docs/rd/product-design.md", PRODUCT_DESIGN + "local only\n")
        self.commit_all("unpushed")
        self.gate("approve", "design", "--approver", "mi")
        _, out, err = self.gate("check", expect=1)
        self.assertIn("GIT_NOT_SYNCED_MAIN", out + err)

    def test_placeholder_test_command_blocks_implement(self) -> None:
        self.reach_design()
        self.write_min_docs()
        self.commit_all("design")
        self.gate("approve", "design", "--approver", "mi")
        self.configure_test_command(["python3", "-c", "pass"])
        _, out, err = self.gate("check", expect=1)
        self.assertIn("TEST_COMMAND_PLACEHOLDER", out + err)
        self.gate("advance", expect=1)
        self.assertEqual(load_state(self.repo)["stage"], "design")

    def test_understanding_proceeds_without_test_command(self) -> None:
        self.gate("init")
        self.write("docs/rd/understanding.md", "共同理解。\n")
        self.gate("approve", "understanding", "--approver", "mi")
        self.gate("advance")
        state = load_state(self.repo)
        self.assertEqual(state["stage"], "design")
        self.assertEqual(state["config"]["test_command"], [])

    def test_placeholder_still_blocked_during_implement(self) -> None:
        self.reach_implement()
        self.configure_test_command(["python3", "-c", "pass"])
        _, out, err = self.gate("check", expect=1)
        self.assertIn("TEST_COMMAND_PLACEHOLDER", out + err)

    def test_failing_tests_block_ticket_advance(self) -> None:
        self.reach_implement()
        state = load_state(self.repo)
        state["config"]["test_command"] = ["python3", "-c", "raise SystemExit(1)"]
        from rd_gate.protocol import save_state

        save_state(self.repo, state)
        _, out, err = self.gate("check", expect=1)
        self.assertIn("TESTS_FAILED:1", out + err)
        self.gate("advance", expect=1)
        self.assertEqual(load_state(self.repo)["current_ticket_id"], "T-001")

    def test_status_tracks_ticket_counts(self) -> None:
        self.reach_implement()
        self.gate("advance")
        _, out, _ = self.gate("status", "--json")
        payload = json.loads(out)
        self.assertEqual(payload["ticket_counts"]["done"], 1)
        self.assertEqual(payload["ticket_counts"]["in_progress"], 1)
        self.assertEqual(payload["current_ticket_id"], "T-002")


if __name__ == "__main__":
    unittest.main()
