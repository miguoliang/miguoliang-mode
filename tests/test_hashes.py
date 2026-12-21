from __future__ import annotations

import json
import unittest

from rd_gate.protocol import gate_validity, load_state, snapshot_path

from support import RepoTestCase, UNDERSTANDING


class HashBindingTests(RepoTestCase):
    def test_approve_stores_content_and_git_hashes(self) -> None:
        self.gate("init")
        self.init_git()
        self.write("docs/rd/understanding.md", UNDERSTANDING)
        self.commit_all("understanding")
        self.gate("approve", "understanding", "--approver", "mi")
        state = load_state(self.repo)
        gate = state["gates"]["understanding"]
        self.assertTrue(gate["approved"])
        self.assertEqual(gate["approver"], "mi")
        snap = gate["docs"]["understanding"]
        self.assertEqual(snap["kind"], "file")
        self.assertEqual(len(snap["content_sha256"]), 64)
        self.assertTrue(snap["git_sha"])
        current = snapshot_path(self.repo, "docs/rd/understanding.md")
        self.assertEqual(snap["content_sha256"], current["content_sha256"])
        self.assertEqual(snap["git_sha"], current["git_sha"])
        status, errors = gate_validity(self.repo, state, "understanding")
        self.assertEqual(status, "valid")
        self.assertEqual(errors, [])

    def test_editing_doc_invalidates_approval(self) -> None:
        self.gate("init")
        self.init_git()
        self.write("docs/rd/understanding.md", UNDERSTANDING)
        self.gate("approve", "understanding", "--approver", "mi")
        _, out, _ = self.gate("status", "--json")
        self.assertEqual(json.loads(out)["gates"]["understanding"]["status"], "valid")
        self.write("docs/rd/understanding.md", UNDERSTANDING + "extra line\n")
        _, out, _ = self.gate("status", "--json")
        payload = json.loads(out)
        self.assertEqual(payload["gates"]["understanding"]["status"], "invalid")
        self.assertTrue(
            any(
                item.startswith("GATE_HASH_MISMATCH:understanding:understanding")
                for item in payload["gates"]["understanding"]["errors"]
            )
        )
        self.gate("check", expect=1)

    def test_reapprove_after_edit_restores_validity(self) -> None:
        self.gate("init")
        self.write("docs/rd/understanding.md", UNDERSTANDING)
        self.gate("approve", "understanding", "--approver", "mi")
        self.write("docs/rd/understanding.md", UNDERSTANDING + "changed\n")
        self.gate("approve", "understanding", "--approver", "mi")
        _, out, _ = self.gate("status", "--json")
        self.assertEqual(json.loads(out)["gates"]["understanding"]["status"], "valid")
        self.gate("check")

    def test_design_dir_hash_invalidates_when_ticket_file_changes(self) -> None:
        self.reach_implement()
        _, out, _ = self.gate("status", "--json")
        self.assertEqual(json.loads(out)["gates"]["design"]["status"], "valid")
        self.write(
            "docs/rd/tickets/T-001.md",
            "# T-001 主路径\n\n覆盖：SPEC-001\n改了一笔。\n",
        )
        _, out, _ = self.gate("status", "--json")
        payload = json.loads(out)
        self.assertEqual(payload["gates"]["design"]["status"], "invalid")
        self.assertTrue(
            any("GATE_HASH_MISMATCH:design:tickets" in item for item in payload["gates"]["design"]["errors"])
        )
        self.gate("check", expect=1)


if __name__ == "__main__":
    unittest.main()
