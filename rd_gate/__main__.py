#!/usr/bin/env python3
"""Allow `python3 -m rd_gate` and `python3 path/to/rd_gate/__main__.py`."""

from __future__ import annotations

import sys
from pathlib import Path

_PARENT = Path(__file__).resolve().parent.parent
parent_str = str(_PARENT)
if parent_str not in sys.path:
    sys.path.insert(0, parent_str)

from rd_gate.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
