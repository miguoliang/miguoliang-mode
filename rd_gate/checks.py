"""Deterministic mechanical checks for each stage and git transition."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

from .protocol import (
    CROSS_CHECK_MARKER,
    LOCKED_DOC_KEYS,
    PLACEHOLDER_TEST_COMMANDS,
    STATE_IGNORE_PREFIX,
    VERIFICATION_MARKER,
    coverage_errors,
    doc_path,
    gate_validity,
    load_tickets_from_files,
    path_exists_nonempty,
)


def run_git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )


def is_git_repo(repo: Path) -> bool:
    result = run_git(repo, "rev-parse", "--is-inside-work-tree")
    return result.returncode == 0 and result.stdout.strip() == "true"


def porcelain_paths(repo: Path) -> list[str]:
    result = run_git(repo, "status", "--porcelain", "-u")
    paths: list[str] = []
    for line in result.stdout.splitlines():
        if len(line) < 4:
            continue
        raw = line[3:]
        if " -> " in raw:
            raw = raw.split(" -> ", 1)[1]
        raw = raw.strip().strip('"')
        if raw.startswith(STATE_IGNORE_PREFIX):
            continue
        paths.append(raw)
    return paths


def git_main_sync_errors(repo: Path, state: dict[str, Any]) -> list[str]:
    if not is_git_repo(repo):
        return ["GIT_NOT_REPO"]
    errors: list[str] = []
    dirty = porcelain_paths(repo)
    if dirty:
        errors.append("GIT_NOT_CLEAN")
    branch = run_git(repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    main = state.get("config", {}).get("main_branch") or "main"
    if branch != main:
        errors.append(f"GIT_NOT_ON_MAIN:{branch}")
    origin_ref = f"origin/{main}"
    origin = run_git(repo, "rev-parse", "--verify", origin_ref)
    if origin.returncode == 0:
        head = run_git(repo, "rev-parse", "HEAD").stdout.strip()
        remote = origin.stdout.strip()
        if head != remote:
            errors.append("GIT_NOT_SYNCED_MAIN")
    return errors


def test_command_config_errors(state: dict[str, Any]) -> list[str]:
    """Require a real project test command; do not run it."""
    command = state.get("config", {}).get("test_command")
    if not command:
        return ["TEST_COMMAND_MISSING"]
    if not isinstance(command, list) or not all(isinstance(part, str) for part in command):
        return ["TEST_COMMAND_INVALID"]
    if command in PLACEHOLDER_TEST_COMMANDS:
        return ["TEST_COMMAND_PLACEHOLDER"]
    return []


def test_command_errors(repo: Path, state: dict[str, Any]) -> list[str]:
    config_errors = test_command_config_errors(state)
    if config_errors:
        return config_errors
    command = state["config"]["test_command"]
    try:
        result = subprocess.run(
            command,
            cwd=repo,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return ["TESTS_FAILED:exec"]
    if result.returncode != 0:
        return [f"TESTS_FAILED:{result.returncode}"]
    return []


def marker_errors(path: Path, marker: str, missing_code: str, bad_code: str) -> list[str]:
    if not path.is_file():
        return [missing_code]
    text = path.read_text(encoding="utf-8")
    if marker not in text:
        return [bad_code]
    return []


def required_doc_errors(repo: Path, state: dict[str, Any], keys: tuple[str, ...]) -> list[str]:
    errors: list[str] = []
    for key in keys:
        if not path_exists_nonempty(doc_path(repo, state, key)):
            errors.append(f"MISSING_DOC:{key}")
    return errors


def design_gate_errors(repo: Path, state: dict[str, Any]) -> list[str]:
    status, errors = gate_validity(repo, state, "design")
    if status == "valid":
        return []
    return errors


def check_advance(repo: Path, state: dict[str, Any]) -> list[str]:
    stage = state.get("stage")
    if stage == "understanding":
        errors = required_doc_errors(repo, state, ("understanding",))
        status, gate_errors = gate_validity(repo, state, "understanding")
        if status != "valid":
            errors.extend(gate_errors)
        return errors
    if stage == "design":
        errors = required_doc_errors(
            repo, state, ("product_design", "spec", "tickets")
        )
        errors.extend(coverage_errors(repo, state))
        errors.extend(
            marker_errors(
                doc_path(repo, state, "cross_check"),
                CROSS_CHECK_MARKER,
                "MISSING_DOC:cross_check",
                "CROSS_CHECK_NOT_CLEAN",
            )
        )
        errors.extend(git_main_sync_errors(repo, state))
        errors.extend(test_command_config_errors(state))
        status, gate_errors = gate_validity(repo, state, "design")
        if status != "valid":
            errors.extend(gate_errors)
        return errors
    if stage == "implement":
        errors = design_gate_errors(repo, state)
        errors.extend(test_command_errors(repo, state))
        current = state.get("current_ticket_id")
        tickets = state.get("tickets") or []
        if current:
            match = next((ticket for ticket in tickets if ticket.get("id") == current), None)
            if match is None:
                errors.append(f"CURRENT_TICKET_MISSING:{current}")
            elif match.get("status") == "done":
                errors.append(f"CURRENT_TICKET_DONE:{current}")
        elif any(ticket.get("status") != "done" for ticket in tickets):
            errors.append("CURRENT_TICKET_MISSING")
        elif not tickets:
            errors.append("TICKETS_EMPTY")
        return errors
    if stage == "verify":
        errors = design_gate_errors(repo, state)
        errors.extend(
            marker_errors(
                doc_path(repo, state, "verification"),
                VERIFICATION_MARKER,
                "MISSING_DOC:verification",
                "VERIFICATION_NOT_ZERO_DEFECT",
            )
        )
        errors.extend(test_command_errors(repo, state))
        return errors
    if stage == "release":
        errors = design_gate_errors(repo, state)
        status, gate_errors = gate_validity(repo, state, "release")
        if status != "valid":
            errors.extend(gate_errors)
        errors.extend(test_command_errors(repo, state))
        return errors
    if stage == "done":
        return ["ALREADY_DONE"]
    return [f"INVALID_STAGE:{stage}"]


def locked_relpaths(repo: Path, state: dict[str, Any]) -> list[str]:
    rels: list[str] = []
    for key in LOCKED_DOC_KEYS:
        path = doc_path(repo, state, key)
        rel = path.relative_to(repo).as_posix() if path.exists() else (
            state.get("config", {}).get("docs", {}).get(key, "")
        )
        if not rel:
            continue
        rels.append(rel)
    return rels


def path_is_locked(rel: str, locked: list[str]) -> bool:
    for item in locked:
        if rel == item or rel.startswith(item.rstrip("/") + "/"):
            return True
    return False


def staged_paths(repo: Path) -> list[str]:
    result = run_git(repo, "diff", "--cached", "--name-only", "-z")
    if not result.stdout:
        return []
    return [part for part in result.stdout.split("\0") if part]


def check_pre_commit(repo: Path, state: dict[str, Any]) -> list[str]:
    stage = state.get("stage")
    if stage not in {"implement", "verify", "release"}:
        return []
    locked = locked_relpaths(repo, state)
    errors: list[str] = []
    for rel in staged_paths(repo):
        if path_is_locked(rel, locked):
            errors.append(f"LOCKED_DOC_STAGED:{rel}")
    return errors


def check_pre_push(repo: Path, state: dict[str, Any]) -> list[str]:
    stage = state.get("stage")
    if stage not in {"implement", "verify", "release"}:
        return []
    errors = design_gate_errors(repo, state)
    errors.extend(test_command_errors(repo, state))
    return errors


def collect_status(repo: Path, state: dict[str, Any]) -> dict[str, Any]:
    gates: dict[str, Any] = {}
    for name in ("understanding", "design", "release"):
        record = state.get("gates", {}).get(name) or {}
        status, errors = gate_validity(repo, state, name)
        gates[name] = {
            "status": status,
            "approved": bool(record.get("approved")),
            "approved_at": record.get("approved_at"),
            "approver": record.get("approver"),
            "errors": errors,
        }
    tickets = state.get("tickets") or []
    counts = {"pending": 0, "in_progress": 0, "done": 0}
    for ticket in tickets:
        status = ticket.get("status") or "pending"
        if status in counts:
            counts[status] += 1
    return {
        "stage": state.get("stage"),
        "current_ticket_id": state.get("current_ticket_id"),
        "tickets": tickets,
        "ticket_counts": counts,
        "gates": gates,
        "check_errors": check_advance(repo, state),
    }


def snapshot_tickets_for_implement(repo: Path, state: dict[str, Any]) -> list[str]:
    tickets, parse_errors = load_tickets_from_files(repo, state)
    if parse_errors:
        return parse_errors
    if not tickets:
        return ["TICKETS_EMPTY"]
    for index, ticket in enumerate(tickets):
        ticket["status"] = "in_progress" if index == 0 else "pending"
    state["tickets"] = tickets
    state["current_ticket_id"] = tickets[0]["id"]
    return []


def complete_current_ticket(state: dict[str, Any]) -> str | None:
    """Mark current ticket done. Return next ticket id, or None if all done."""
    current = state.get("current_ticket_id")
    tickets = state.get("tickets") or []
    for ticket in tickets:
        if ticket.get("id") == current:
            ticket["status"] = "done"
            break
    for ticket in tickets:
        if ticket.get("status") != "done":
            ticket["status"] = "in_progress"
            state["current_ticket_id"] = ticket["id"]
            return ticket["id"]
    state["current_ticket_id"] = None
    return None
