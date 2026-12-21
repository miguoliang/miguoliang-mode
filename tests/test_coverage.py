from __future__ import annotations

import unittest

from support import (
    CROSS_CHECK,
    PRODUCT_DESIGN,
    SPEC,
    TICKET_1,
    RepoTestCase,
)


class SpecCoverageTests(RepoTestCase):
    def _prepare_design_stage(self) -> None:
        self.reach_design()
        self.write("docs/rd/product-design.md", PRODUCT_DESIGN)
        self.write("docs/rd/cross-check.md", CROSS_CHECK)

    def test_uncovered_spec_id_fails_check(self) -> None:
        self._prepare_design_stage()
        self.write("docs/rd/spec.md", SPEC)
        self.write("docs/rd/tickets/T-001.md", TICKET_1)
        self.commit_all("partial coverage")
        self.gate("approve", "design", "--approver", "mi")
        _, out, _ = self.gate("check", expect=1)
        self.assertIn("SPEC_UNCOVERED:SPEC-002", out)

    def test_unknown_spec_ref_fails_check(self) -> None:
        self._prepare_design_stage()
        self.write("docs/rd/spec.md", SPEC)
        self.write(
            "docs/rd/tickets/T-001.md",
            "# T-001 主路径\n\n覆盖：SPEC-001 SPEC-999\n",
        )
        self.write(
            "docs/rd/tickets/T-002.md",
            "# T-002 失败退回\n\n覆盖：SPEC-002\n",
        )
        self.commit_all("unknown spec")
        self.gate("approve", "design", "--approver", "mi")
        _, out, _ = self.gate("check", expect=1)
        self.assertIn("UNKNOWN_SPEC_REF:T-001:SPEC-999", out)

    def test_ticket_without_spec_id_fails(self) -> None:
        self._prepare_design_stage()
        self.write("docs/rd/spec.md", "# 规格\n\n## SPEC-001 主路径可完成\n")
        self.write("docs/rd/tickets/T-001.md", "# T-001 没有引用条款\n")
        self.commit_all("no spec refs")
        self.gate("approve", "design", "--approver", "mi")
        _, out, _ = self.gate("check", expect=1)
        self.assertIn("TICKET_NO_SPEC:T-001", out)
        self.assertIn("SPEC_UNCOVERED:SPEC-001", out)

    def test_empty_spec_fails(self) -> None:
        self._prepare_design_stage()
        self.write("docs/rd/spec.md", "# 规格\n\n还没有条款。\n")
        self.write("docs/rd/tickets/T-001.md", "# T-001 主路径\n\n覆盖：SPEC-001\n")
        self.commit_all("empty spec")
        self.gate("approve", "design", "--approver", "mi")
        _, out, _ = self.gate("check", expect=1)
        self.assertIn("SPEC_EMPTY", out)
        self.assertIn("UNKNOWN_SPEC_REF:T-001:SPEC-001", out)

    def test_full_coverage_passes(self) -> None:
        self.reach_implement()
        _, out, _ = self.gate("check")
        self.assertIn("OK", out)


if __name__ == "__main__":
    unittest.main()
