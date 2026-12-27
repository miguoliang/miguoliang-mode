"""Command-line interface for the 0-to-1 hard gate."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import TextIO

from . import __version__
from .checks import (
    check_advance,
    collect_status,
    complete_current_ticket,
    snapshot_tickets_for_implement,
)
from .hooks import install_hooks, run_hook
from .protocol import (
    GATES,
    GATE_DOC_KEYS,
    PROTOCOL_VERSION,
    ProtocolError,
    default_approver,
    default_state,
    doc_path,
    doc_relpath,
    load_state,
    path_exists_nonempty,
    save_state,
    snapshot_gate_docs,
    state_path,
    utc_now,
)

EXIT_OK = 0
EXIT_FAIL = 1
EXIT_USAGE = 2


def _repo(args: argparse.Namespace) -> Path:
    return Path(args.repo).expanduser().resolve()


def cmd_init(args: argparse.Namespace, stdout: TextIO, stderr: TextIO) -> int:
    repo = _repo(args)
    path = state_path(repo)
    if path.exists() and not args.force:
        stderr.write("INIT_EXISTS:.rd-gate/state.json\n")
        return EXIT_FAIL
    state = default_state()
    save_state(repo, state)
    docs = state["config"]["docs"]
    tickets = repo / docs["tickets"]
    tickets.mkdir(parents=True, exist_ok=True)
    (repo / docs["understanding"]).parent.mkdir(parents=True, exist_ok=True)
    stdout.write(f"initialized {path.relative_to(repo).as_posix()}\n")
    stdout.write(f"protocol {PROTOCOL_VERSION}\n")
    return EXIT_OK


def cmd_status(args: argparse.Namespace, stdout: TextIO, stderr: TextIO) -> int:
    repo = _repo(args)
    try:
        state = load_state(repo)
    except ProtocolError as exc:
        stderr.write(f"{exc}\n")
        return EXIT_FAIL
    payload = collect_status(repo, state)
    if args.json:
        stdout.write(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
        return EXIT_OK
    stdout.write(f"stage: {payload['stage']}\n")
    stdout.write(f"current_ticket: {payload['current_ticket_id'] or '-'}\n")
    counts = payload["ticket_counts"]
    stdout.write(
        "tickets: "
        f"{counts['done']} done / {counts['in_progress']} in_progress / "
        f"{counts['pending']} pending\n"
    )
    stdout.write("gates:\n")
    for name, gate in payload["gates"].items():
        extra = ""
        if gate["approved"]:
            extra = f"  approver={gate['approver']}  at={gate['approved_at']}"
        stdout.write(f"  {name}: {gate['status']}{extra}\n")
        for error in gate["errors"]:
            if gate["status"] != "pending":
                stdout.write(f"    {error}\n")
    errors = payload["check_errors"]
    if errors:
        stdout.write("check:\n")
        for error in errors:
            stdout.write(f"  {error}\n")
    else:
        stdout.write("check: ready to advance\n")
    return EXIT_OK


def cmd_approve(args: argparse.Namespace, stdout: TextIO, stderr: TextIO) -> int:
    repo = _repo(args)
    gate = args.gate
    if gate not in GATES:
        stderr.write(f"UNKNOWN_GATE:{gate}\n")
        return EXIT_USAGE
    try:
        state = load_state(repo)
    except ProtocolError as exc:
        stderr.write(f"{exc}\n")
        return EXIT_FAIL
    missing: list[str] = []
    for key in GATE_DOC_KEYS[gate]:
        if not path_exists_nonempty(doc_path(repo, state, key)):
            missing.append(f"MISSING_DOC:{key}")
    if missing:
        for item in missing:
            stderr.write(f"{item}\n")
        return EXIT_FAIL
    try:
        snaps = snapshot_gate_docs(repo, state, gate)
    except FileNotFoundError as exc:
        stderr.write(f"MISSING_DOC:{exc}\n")
        return EXIT_FAIL
    record = state.setdefault("gates", {}).setdefault(gate, {})
    record["approved"] = True
    record["approved_at"] = utc_now()
    record["approver"] = args.approver or default_approver()
    record["docs"] = snaps
    save_state(repo, state)
    stdout.write(f"approved {gate}\n")
    for key, snap in snaps.items():
        stdout.write(
            f"  {key}: {doc_relpath(state, key)}  "
            f"content={snap['content_sha256'][:12]}  "
            f"git={snap.get('git_sha') or '-'}\n"
        )
    return EXIT_OK


def cmd_check(args: argparse.Namespace, stdout: TextIO, stderr: TextIO) -> int:
    repo = _repo(args)
    try:
        state = load_state(repo)
    except ProtocolError as exc:
        stderr.write(f"{exc}\n")
        return EXIT_FAIL
    errors = check_advance(repo, state)
    if args.json:
        stdout.write(
            json.dumps({"ok": not errors, "errors": errors}, indent=2) + "\n"
        )
    else:
        if errors:
            for error in errors:
                stdout.write(f"FAIL {error}\n")
        else:
            stdout.write("OK\n")
    return EXIT_OK if not errors else EXIT_FAIL


def cmd_advance(args: argparse.Namespace, stdout: TextIO, stderr: TextIO) -> int:
    repo = _repo(args)
    try:
        state = load_state(repo)
    except ProtocolError as exc:
        stderr.write(f"{exc}\n")
        return EXIT_FAIL
    errors = check_advance(repo, state)
    if errors:
        for error in errors:
            stderr.write(f"FAIL {error}\n")
        return EXIT_FAIL
    stage = state["stage"]
    if stage == "understanding":
        state["stage"] = "design"
        save_state(repo, state)
        stdout.write("advanced understanding -> design\n")
        return EXIT_OK
    if stage == "design":
        snap_errors = snapshot_tickets_for_implement(repo, state)
        if snap_errors:
            for error in snap_errors:
                stderr.write(f"FAIL {error}\n")
            return EXIT_FAIL
        state["stage"] = "implement"
        save_state(repo, state)
        stdout.write(
            f"advanced design -> implement  current={state['current_ticket_id']}\n"
        )
        return EXIT_OK
    if stage == "implement":
        nxt = complete_current_ticket(state)
        if nxt is None:
            state["stage"] = "verify"
            save_state(repo, state)
            stdout.write("advanced implement -> verify  (all tickets done)\n")
        else:
            save_state(repo, state)
            stdout.write(f"advanced ticket -> {nxt}\n")
        return EXIT_OK
    if stage == "verify":
        state["stage"] = "release"
        save_state(repo, state)
        stdout.write("advanced verify -> release\n")
        return EXIT_OK
    if stage == "release":
        state["stage"] = "done"
        save_state(repo, state)
        stdout.write("advanced release -> done\n")
        return EXIT_OK
    stderr.write("ALREADY_DONE\n")
    return EXIT_FAIL


def cmd_install_hooks(args: argparse.Namespace, stdout: TextIO, stderr: TextIO) -> int:
    repo = _repo(args)
    try:
        written, hooks_path = install_hooks(repo)
    except ProtocolError as exc:
        stderr.write(f"{exc}\n")
        return EXIT_FAIL
    for path in written:
        stdout.write(f"installed {path}\n")
    stdout.write(f"configured core.hooksPath={hooks_path}\n")
    return EXIT_OK


def cmd_hook(args: argparse.Namespace, stdout: TextIO, stderr: TextIO) -> int:
    repo = _repo(args)
    errors = run_hook(repo, args.kind)
    if errors:
        for error in errors:
            stderr.write(f"FAIL {error}\n")
        return EXIT_FAIL
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="rd_gate",
        description="Hard gate for the 0-to-1 workflow.",
    )
    parser.add_argument("--repo", default=".", help="Target repository root")
    parser.add_argument(
        "--version",
        action="version",
        version=f"rd_gate {__version__} protocol {PROTOCOL_VERSION}",
    )
    sub = parser.add_subparsers(
        dest="command",
        required=True,
        metavar="{init,status,approve,check,advance,install-hooks}",
    )

    p_init = sub.add_parser("init", help="Create state.json and default docs dirs")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing state")
    p_init.set_defaults(func=cmd_init)

    p_status = sub.add_parser("status", help="Show stage, gates, and tickets")
    p_status.add_argument("--json", action="store_true")
    p_status.set_defaults(func=cmd_status)

    p_approve = sub.add_parser(
        "approve",
        help="Record a human gate approval (convention: a human must confirm first; the script cannot tell who ran it)",
    )
    p_approve.add_argument("gate", choices=list(GATES))
    p_approve.add_argument("--approver")
    p_approve.set_defaults(func=cmd_approve)

    p_check = sub.add_parser("check", help="Run mechanical checks for this stage")
    p_check.add_argument("--json", action="store_true")
    p_check.set_defaults(func=cmd_check)

    p_advance = sub.add_parser("advance", help="Advance stage or ticket if checks pass")
    p_advance.set_defaults(func=cmd_advance)

    p_hooks = sub.add_parser(
        "install-hooks",
        help="Install committed hook scripts and set git core.hooksPath",
    )
    p_hooks.set_defaults(func=cmd_install_hooks)

    p_hook = sub.add_parser("hook", help="Internal git-hook entry")
    p_hook.add_argument("kind", choices=["pre-commit", "pre-push"])
    p_hook.set_defaults(func=cmd_hook)

    return parser


def main(
    argv: list[str] | None = None,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
) -> int:
    stdout = stdout or sys.stdout
    stderr = stderr or sys.stderr
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        code = exc.code
        if code is None:
            return EXIT_OK
        return int(code)
    return int(args.func(args, stdout, stderr))
