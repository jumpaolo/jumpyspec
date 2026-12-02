#!/usr/bin/env python3
"""Apply an explicitly assessed work state to one active issue and its register."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import re
import stat
import sys
import tempfile

from issue_status import IN_PROGRESS, TODO, read_document, register_table, scope_current_policy
from document_contract import (
    enum_labels, field_prefix, headings, historicize_correction, message, require_schema, state_fields,
)

ROW_STATE = re.compile(r"^(\|\s*`?)(\[[ ~!>x\-a]\])(`?\s*\|)")


def staged_file(path: Path, content: str) -> Path:
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="",
                                     dir=path.parent, prefix=".issue-status-",
                                     delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(content)
        os.chmod(temporary, stat.S_IMODE(path.stat().st_mode))
    except BaseException:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
        raise
    return temporary


def write_pair(changes: dict[Path, tuple[str, str]]) -> None:
    """Stage both files, detect stale reads and restore our writes on failure."""
    staged: dict[Path, Path] = {}
    written: list[Path] = []
    try:
        for path, (before, after) in changes.items():
            if read_document(path) != before:
                raise ValueError(f"File changed concurrently: {path}")
            staged[path] = staged_file(path, after)
        for path, temporary in staged.items():
            if read_document(path) != changes[path][0]:
                raise ValueError(f"File changed concurrently: {path}")
            os.replace(temporary, path)
            written.append(path)
    except Exception:
        for path in reversed(written):
            before, after = changes[path]
            if read_document(path) != after:
                raise OSError(f"Concurrent change during recovery; review both files: {path}")
            rollback = staged_file(path, before)
            try:
                os.replace(rollback, path)
            finally:
                rollback.unlink(missing_ok=True)
        raise
    finally:
        for temporary in staged.values():
            temporary.unlink(missing_ok=True)


def update_issue(detail: Path, work_state: str, context: str) -> None:
    if work_state == "unknown":
        raise ValueError("Uncertain correction progress; assess the context before changing either file")
    context = " ".join(context.split())
    if not context:
        raise ValueError("An explicit context/evidence assessment is required")
    code = detail.stem
    if not re.fullmatch(r"ISS-[0-9]{4}", code) or detail.parent.name != "_issues":
        raise ValueError("Select one active ISS-NNNN.md under _issues; archives are read-only")
    if detail.is_symlink() or "_archive" in detail.resolve().parts:
        raise ValueError("Archived or linked issue details cannot be updated")
    register = detail.parent / "00_issues.md"
    if register.is_symlink():
        raise ValueError("Linked registers cannot be updated")
    before_detail = read_document(detail)
    before_register = read_document(register)
    for path, text in ((detail, before_detail), (register, before_register)):
        try:
            require_schema(text)
        except ValueError as error:
            raise ValueError(f"{path.name}: {error}") from None
    states = state_fields(before_detail)
    if len(states) != 1 or states[0][1] not in {TODO, IN_PROGRESS}:
        raise ValueError("Only one active work state is supported")
    state = states[0]
    lines, start, end = register_table(before_register)
    selected = []
    for index in range(start, end):
        cells = re.split(r"(?<!\\)\|", lines[index].strip()[1:-1])
        if len(cells) != 8:
            raise ValueError("Invalid issue register row")
        if re.search(rf"\b{re.escape(code)}\b", cells[1]):
            selected.append(index)
    if len(selected) != 1:
        raise ValueError("Expected exactly one matching issue register row")
    index = selected[0]
    row_state = ROW_STATE.match(lines[index])
    if row_state is None or row_state[2] != state[1]:
        raise ValueError("Register/detail states disagree; resolve the context before changing either file")
    link = re.search(r"\]\(([^)]+)\)", re.split(r"(?<!\\)\|", lines[index])[2])
    if link is not None and (register.parent / link[1]).resolve() != detail.resolve():
        raise ValueError("Register points to a different or archived detail")
    if work_state not in {"not-started", "started"}:
        raise ValueError("Unsupported correction work state")
    marker = TODO if work_state == "not-started" else IN_PROGRESS
    newline = "\r\n" if "\r\n" in before_detail else "\n"
    state_label = enum_labels("issue.state")[marker]
    replacement = f"{field_prefix(state[0])} `{marker}` {state_label}" + ("\r" if state[0].endswith("\r") else "")
    after_detail = before_detail[:state.start()] + replacement + before_detail[state.end():]
    triage = headings(after_detail, "issue.triage")
    if not triage:
        raise ValueError("Missing semantic section: issue.triage")
    if len(triage) > 1:
        raise ValueError("Ambiguous triage sections")
    notes = []
    progress = message("issue.started" if work_state == "started" else "issue.not_started")
    notes.append(f"- {message('issue.correction')}: {progress}. {message('issue.context')}: {context} <!-- jumpyspec:note issue.correction -->")
    note = newline.join(notes) + newline
    offset = triage[0].end()
    if after_detail.startswith("\n", offset):
        offset += 1
    next_section = re.search(r"(?m)^## ", after_detail[offset:])
    end = offset + next_section.start() if next_section else len(after_detail)
    previous_triage = historicize_correction(after_detail[offset:end])
    prefix = after_detail[:offset]
    if not prefix.endswith("\n"):
        prefix += newline
    after_detail = prefix + newline + note + previous_triage + after_detail[end:]
    lines[index] = ROW_STATE.sub(lambda m: m[1] + marker + m[3], lines[index], count=1)
    after_register = scope_current_policy("".join(lines), code)
    write_pair({detail: (before_detail, after_detail),
                register: (before_register, after_register)})


def main() -> int:
    if sys.version_info < (3, 12):
        print("error: Python 3.12 or newer is required", file=sys.stderr)
        return 1
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("detail", type=Path, help="One active _issues/ISS-NNNN.md")
    parser.add_argument("--work-state", required=True,
                        choices=("not-started", "started", "unknown"),
                        help="Explicit assessment from context; confirmation/assignment alone is not started")
    parser.add_argument("--context", default="", help="Evidence supporting that assessment; preserved in triage")
    args = parser.parse_args()
    try:
        update_issue(args.detail, args.work_state, args.context)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"updated {args.detail} and its register")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
