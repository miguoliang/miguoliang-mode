"""Version 1 state.json protocol: load, save, hashes, ticket/spec parsing."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROTOCOL_VERSION = 1
STATE_DIR = ".rd-gate"
STATE_FILENAME = "state.json"

STAGES = (
    "understanding",
    "design",
    "implement",
    "verify",
    "release",
    "done",
)
GATES = ("understanding", "design", "release")
TICKET_STATUSES = ("pending", "in_progress", "done")

GATE_DOC_KEYS = {
    "understanding": ("understanding",),
    "design": ("product_design", "spec", "tickets"),
    "release": ("product_design", "spec"),
}
LOCKED_DOC_KEYS = ("product_design", "spec", "tickets")

DEFAULT_DOCS = {
    "understanding": "docs/rd/understanding.md",
    "product_design": "docs/rd/product-design.md",
    "spec": "docs/rd/spec.md",
    "tickets": "docs/rd/tickets",
    "cross_check": "docs/rd/cross-check.md",
    "verification": "docs/rd/verification.md",
}

DEFAULT_TEST_COMMAND: list[str] = []
PLACEHOLDER_TEST_COMMANDS = (
    ["python3", "-c", "pass"],
    ["python", "-c", "pass"],
)
DEFAULT_MAIN_BRANCH = "main"

SPEC_ID_RE = re.compile(r"\bSPEC-\d+\b")
TICKET_ID_RE = re.compile(r"\bT-\d+\b")
CROSS_CHECK_MARKER = "RD_GATE_CROSS_CHECK: CLEAN"
VERIFICATION_MARKER = "RD_GATE_VERIFICATION: ZERO_DEFECT"

STATE_IGNORE_PREFIX = STATE_DIR + "/"


class ProtocolError(Exception):
    """Invalid or missing state.json."""


def state_path(repo: Path) -> Path:
    return repo / STATE_DIR / STATE_FILENAME


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def empty_gate() -> dict[str, Any]:
    return {
        "approved": False,
        "approved_at": None,
        "approver": None,
        "docs": {},
    }


def default_state() -> dict[str, Any]:
    return {
        "version": PROTOCOL_VERSION,
        "stage": "understanding",
        "config": {
            "docs": dict(DEFAULT_DOCS),
            "test_command": list(DEFAULT_TEST_COMMAND),
            "main_branch": DEFAULT_MAIN_BRANCH,
        },
        "tickets": [],
        "current_ticket_id": None,
        "gates": {name: empty_gate() for name in GATES},
    }


def load_state(repo: Path) -> dict[str, Any]:
    path = state_path(repo)
    if not path.is_file():
        raise ProtocolError("MISSING_STATE")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ProtocolError("INVALID_STATE_JSON") from exc
    if not isinstance(data, dict):
        raise ProtocolError("INVALID_STATE_JSON")
    version = data.get("version")
    if version != PROTOCOL_VERSION:
        raise ProtocolError(f"UNSUPPORTED_VERSION:{version}")
    if data.get("stage") not in STAGES:
        raise ProtocolError(f"INVALID_STAGE:{data.get('stage')}")
    return data


def save_state(repo: Path, state: dict[str, Any]) -> None:
    path = state_path(repo)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(state, indent=2, ensure_ascii=False) + "\n"
    path.write_text(text, encoding="utf-8")


def doc_relpath(state: dict[str, Any], key: str) -> str:
    docs = state.get("config", {}).get("docs", {})
    if key not in docs:
        raise ProtocolError(f"UNKNOWN_DOC_KEY:{key}")
    return str(docs[key])


def doc_path(repo: Path, state: dict[str, Any], key: str) -> Path:
    return repo / doc_relpath(state, key)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def git_blob_sha(repo: Path, path: Path) -> str | None:
    try:
        result = subprocess.run(
            ["git", "hash-object", "--", str(path)],
            cwd=repo,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return None
    if result.returncode != 0:
        return None
    sha = result.stdout.strip()
    return sha or None


def snapshot_path(repo: Path, rel: str) -> dict[str, Any]:
    path = repo / rel
    if path.is_dir():
        files: dict[str, Any] = {}
        parts: list[str] = []
        for child in sorted(path.rglob("*")):
            if not child.is_file():
                continue
            rel_file = child.relative_to(path).as_posix()
            data = child.read_bytes()
            content = sha256_bytes(data)
            files[rel_file] = {
                "content_sha256": content,
                "git_sha": git_blob_sha(repo, child),
            }
            parts.append(f"{rel_file}\0{content}")
        tree = sha256_bytes("\n".join(parts).encode("utf-8"))
        return {
            "path": rel,
            "kind": "dir",
            "content_sha256": tree,
            "git_sha": None,
            "files": files,
        }
    if path.is_file():
        data = path.read_bytes()
        return {
            "path": rel,
            "kind": "file",
            "content_sha256": sha256_bytes(data),
            "git_sha": git_blob_sha(repo, path),
        }
    raise FileNotFoundError(rel)


def snapshot_matches(stored: dict[str, Any], current: dict[str, Any]) -> bool:
    if stored.get("content_sha256") != current.get("content_sha256"):
        return False
    stored_git = stored.get("git_sha")
    current_git = current.get("git_sha")
    if stored_git and current_git and stored_git != current_git:
        return False
    return True


def path_exists_nonempty(path: Path) -> bool:
    if path.is_dir():
        return any(child.is_file() for child in path.rglob("*"))
    return path.is_file() and path.stat().st_size > 0


def parse_spec_ids(text: str) -> list[str]:
    seen: list[str] = []
    for match in SPEC_ID_RE.findall(text):
        if match not in seen:
            seen.append(match)
    return seen


def parse_ticket_file(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    ticket_ids = TICKET_ID_RE.findall(text)
    spec_ids = parse_spec_ids(text)
    ticket_id = None
    stem_match = re.fullmatch(r"T-\d+", path.stem)
    if stem_match:
        ticket_id = stem_match.group(0)
    elif ticket_ids:
        ticket_id = ticket_ids[0]
    title = ""
    for line in text.splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
            break
    return {
        "id": ticket_id,
        "title": title,
        "spec_ids": spec_ids,
        "text": text,
    }


def iter_ticket_files(repo: Path, state: dict[str, Any]) -> list[Path]:
    tickets = doc_path(repo, state, "tickets")
    if tickets.is_dir():
        return sorted(path for path in tickets.glob("*.md") if path.is_file())
    if tickets.is_file():
        return [tickets]
    return []


def load_tickets_from_files(repo: Path, state: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str]]:
    errors: list[str] = []
    tickets: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for path in iter_ticket_files(repo, state):
        parsed = parse_ticket_file(path)
        rel = path.relative_to(repo).as_posix()
        ticket_id = parsed["id"]
        if not ticket_id:
            errors.append(f"TICKET_MISSING_ID:{rel}")
            continue
        if ticket_id in seen_ids:
            errors.append(f"TICKET_DUPLICATE_ID:{ticket_id}")
            continue
        seen_ids.add(ticket_id)
        if not parsed["spec_ids"]:
            errors.append(f"TICKET_NO_SPEC:{ticket_id}")
        tickets.append(
            {
                "id": ticket_id,
                "title": parsed["title"] or ticket_id,
                "path": rel,
                "spec_ids": parsed["spec_ids"],
                "status": "pending",
            }
        )
    return tickets, errors


def coverage_errors(repo: Path, state: dict[str, Any]) -> list[str]:
    spec = doc_path(repo, state, "spec")
    tickets_path = doc_path(repo, state, "tickets")
    errors: list[str] = []
    if not spec.is_file():
        errors.append("MISSING_DOC:spec")
        return errors
    spec_ids = parse_spec_ids(spec.read_text(encoding="utf-8"))
    if not spec_ids:
        errors.append("SPEC_EMPTY")
    if not path_exists_nonempty(tickets_path):
        errors.append("MISSING_DOC:tickets")
        for spec_id in spec_ids:
            errors.append(f"SPEC_UNCOVERED:{spec_id}")
        return errors
    tickets, parse_errors = load_tickets_from_files(repo, state)
    errors.extend(parse_errors)
    covered: set[str] = set()
    spec_id_set = set(spec_ids)
    for ticket in tickets:
        for spec_id in ticket["spec_ids"]:
            if spec_id not in spec_id_set:
                errors.append(f"UNKNOWN_SPEC_REF:{ticket['id']}:{spec_id}")
            else:
                covered.add(spec_id)
    for spec_id in spec_ids:
        if spec_id not in covered:
            errors.append(f"SPEC_UNCOVERED:{spec_id}")
    return errors


def snapshot_gate_docs(repo: Path, state: dict[str, Any], gate: str) -> dict[str, Any]:
    snaps: dict[str, Any] = {}
    for key in GATE_DOC_KEYS[gate]:
        rel = doc_relpath(state, key)
        snaps[key] = snapshot_path(repo, rel)
    return snaps


def gate_validity(
    repo: Path, state: dict[str, Any], gate: str
) -> tuple[str, list[str]]:
    record = state.get("gates", {}).get(gate)
    if not record or not record.get("approved"):
        return "pending", [f"GATE_PENDING:{gate}"]
    errors: list[str] = []
    stored_docs = record.get("docs") or {}
    for key in GATE_DOC_KEYS[gate]:
        rel = doc_relpath(state, key)
        stored = stored_docs.get(key)
        if not stored:
            errors.append(f"GATE_HASH_MISSING:{gate}:{key}")
            continue
        path = repo / rel
        if not path.exists():
            errors.append(f"GATE_DOC_MISSING:{gate}:{key}")
            continue
        try:
            current = snapshot_path(repo, rel)
        except FileNotFoundError:
            errors.append(f"GATE_DOC_MISSING:{gate}:{key}")
            continue
        if not snapshot_matches(stored, current):
            errors.append(f"GATE_HASH_MISMATCH:{gate}:{key}")
    if errors:
        return "invalid", errors
    return "valid", []


def default_approver() -> str:
    return os.environ.get("USER") or os.environ.get("USERNAME") or "human"
