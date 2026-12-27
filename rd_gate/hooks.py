"""Install and run git hooks that enforce locked design docs and push checks.

Hook scripts live in the package at ``rd_gate/githooks/`` so they can be
committed with a repository. ``install-hooks`` copies them into the target
repo (or reuses vendored ``rd_gate/githooks``) and sets ``core.hooksPath``.
"""

from __future__ import annotations

import stat
import subprocess
from pathlib import Path

from .checks import check_pre_commit, check_pre_push
from .protocol import ProtocolError, load_state

HOOK_MARKER = "# rd-gate-hook v1"
TARGET_HOOKS_DIR = ".githooks"
VENDORED_HOOKS_DIR = "rd_gate/githooks"


def package_githooks_dir() -> Path:
    return Path(__file__).resolve().parent / "githooks"


def target_hooks_dir(repo: Path) -> Path:
    if (repo / "rd_gate" / "__main__.py").is_file():
        return repo / VENDORED_HOOKS_DIR
    return repo / TARGET_HOOKS_DIR


def configured_hooks_dir(repo: Path) -> Path | None:
    result = subprocess.run(
        ["git", "config", "--get", "core.hooksPath"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )
    rel = result.stdout.strip()
    if result.returncode != 0 or not rel:
        return None
    path = Path(rel)
    if path.is_absolute():
        return path
    return repo / path


def hook_path(repo: Path, kind: str) -> Path:
    configured = configured_hooks_dir(repo)
    if configured is not None:
        return configured / kind
    return target_hooks_dir(repo) / kind


def install_hooks(repo: Path) -> tuple[list[str], str]:
    git_dir = repo / ".git"
    if not git_dir.exists():
        raise ProtocolError("GIT_NOT_REPO")
    src = package_githooks_dir()
    dest = target_hooks_dir(repo)
    dest.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    for kind in ("pre-commit", "pre-push"):
        src_path = src / kind
        dest_path = dest / kind
        same_file = dest_path.exists() and dest_path.resolve() == src_path.resolve()
        if dest_path.exists() and not same_file:
            existing = dest_path.read_text(encoding="utf-8")
            if HOOK_MARKER not in existing:
                backup = dest_path.with_name(dest_path.name + ".rd-gate-backup")
                backup.write_text(existing, encoding="utf-8")
        if not same_file:
            dest_path.write_text(src_path.read_text(encoding="utf-8"), encoding="utf-8")
        mode = dest_path.stat().st_mode
        dest_path.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        written.append(dest_path.relative_to(repo).as_posix())
    rel = dest.relative_to(repo).as_posix()
    result = subprocess.run(
        ["git", "config", "core.hooksPath", rel],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise ProtocolError("GIT_CONFIG_HOOKS_PATH")
    return written, rel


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
