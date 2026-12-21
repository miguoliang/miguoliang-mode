"""Install and run git hooks that enforce locked design docs and push checks."""

from __future__ import annotations

import stat
import sys
from pathlib import Path

from .checks import check_pre_commit, check_pre_push
from .protocol import ProtocolError, load_state

HOOK_MARKER = "# rd-gate-hook v1"

HOOK_TEMPLATE = """#!/bin/sh
{marker}
set -e
REPO_ROOT=$(git rev-parse --show-toplevel)
exec {python} {main} --repo "$REPO_ROOT" hook {kind}
"""


def main_py_path() -> Path:
    return Path(__file__).resolve().parent / "__main__.py"


def hook_path(repo: Path, kind: str) -> Path:
    return repo / ".git" / "hooks" / kind


def render_hook(kind: str) -> str:
    python = sys.executable
    main = main_py_path()
    return HOOK_TEMPLATE.format(
        marker=HOOK_MARKER,
        python=_shell_single_quote(str(python)),
        main=_shell_single_quote(str(main)),
        kind=kind,
    )


def _shell_single_quote(value: str) -> str:
    return "'" + value.replace("'", "'\\''") + "'"


def install_hooks(repo: Path) -> list[str]:
    git_dir = repo / ".git"
    if not git_dir.exists():
        raise ProtocolError("GIT_NOT_REPO")
    hooks_dir = git_dir / "hooks"
    hooks_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    for kind in ("pre-commit", "pre-push"):
        path = hook_path(repo, kind)
        if path.exists():
            existing = path.read_text(encoding="utf-8")
            if HOOK_MARKER not in existing:
                backup = path.with_name(path.name + ".rd-gate-backup")
                backup.write_text(existing, encoding="utf-8")
        path.write_text(render_hook(kind), encoding="utf-8")
        mode = path.stat().st_mode
        path.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        written.append(str(path.relative_to(repo).as_posix()))
    return written


def run_hook(repo: Path, kind: str) -> list[str]:
    if not (repo / ".rd-gate" / "state.json").is_file():
        return []
    try:
        state = load_state(repo)
    except ProtocolError as exc:
        return [str(exc)]
    if kind == "pre-commit":
        return check_pre_commit(repo, state)
    if kind == "pre-push":
        return check_pre_push(repo, state)
    return [f"UNKNOWN_HOOK:{kind}"]
