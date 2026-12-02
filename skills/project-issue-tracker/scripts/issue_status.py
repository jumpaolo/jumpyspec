"""Issue work-progress conventions; no inference from defect confirmation."""
from __future__ import annotations

import re
from pathlib import Path

from issue_templates import render
from document_contract import table_indices

TODO = "[ ]"
IN_PROGRESS = "[~]"
CURRENT_POLICY = "<!-- jumpyspec: issue-work-status-v1 all -->"
SCOPE_START = "<!-- jumpyspec: issue-work-status-v1 scoped -->"
SCOPE_END = "<!-- /jumpyspec: issue-work-status-v1 scoped -->"


def read_document(path: Path) -> str:
    # Do not normalize historical evidence or row line endings on Windows.
    with path.open(encoding="utf-8", newline="") as stream:
        return stream.read()


def register_table(content: str) -> tuple[list[str], int, int]:
    lines = content.splitlines(keepends=True)
    headers = table_indices(content, "issue.register")
    if len(headers) != 1:
        raise ValueError("Expected one eight-column issue register table")
    start = headers[0] + 2
    if start > len(lines) or not re.fullmatch(
        r"\|(?:\s*:?-+:?\s*\|){8}", lines[start - 1].strip()
    ):
        raise ValueError("Invalid issue register table separator")
    end = start
    while end < len(lines) and lines[end].lstrip().startswith("|"):
        end += 1
    return lines, start, end


def scope_current_policy(content: str, code: str) -> str:
    """Declare the new meaning for one issue, without relabeling old rows."""
    if CURRENT_POLICY in content:
        return content
    entry = f"- {code}\n"
    if SCOPE_START in content or SCOPE_END in content:
        if content.count(SCOPE_START) != 1 or content.count(SCOPE_END) != 1:
            raise ValueError("Ambiguous issue status compatibility note")
        start = content.index(SCOPE_START)
        end = content.index(SCOPE_END)
        if start >= end:
            raise ValueError("Invalid issue status compatibility note")
        if entry in content[start:end]:
            return content
        return content[:end] + entry + content[end:]
    note = render("compatibility", start=SCOPE_START, end=SCOPE_END, entry=entry)
    return content.rstrip("\n") + "\n" + note


def insert_register_row(content: str, row: str, code: str) -> str:
    lines, _, end = register_table(content)
    if end and not lines[end - 1].endswith("\n"):
        lines[end - 1] += "\n"
    lines.insert(end, row + "\n")
    return scope_current_policy("".join(lines), code)
