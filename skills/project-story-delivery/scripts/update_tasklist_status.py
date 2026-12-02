#!/usr/bin/env python3

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from document_contract import row_cells, tasks


STATUS_MAP = {
    "todo": "[ ]",
    "in_progress": "[~]",
    "done": "[x]",
    "moved": "[>]",
    "cancelled": "[-]",
    "open_decision": "[!]",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Update the status or commit column of a project story tasklist row."
    )
    parser.add_argument("tasklist_path", help="Path to 02_tasklist.md")
    parser.add_argument("task_code", help="Task code as written in the Task column, for example F01T01")
    parser.add_argument(
        "--status",
        choices=tuple(STATUS_MAP.keys()),
        help="New task status.",
    )
    parser.add_argument(
        "--add-commit",
        action="append",
        default=[],
        help="Commit id to append to the Commit column. Can be used multiple times.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the updated file without writing it.",
    )
    return parser.parse_args()


def normalize_commit_cell(current: str, new_commits: list[str]) -> str:
    current = current.strip()
    if not new_commits:
        return current

    if current in {"", "-"}:
        existing: list[str] = []
    elif current.startswith("[") and current.endswith("]"):
        existing = [item.strip() for item in current[1:-1].split(",") if item.strip()]
    else:
        existing = [current]

    for commit in new_commits:
        if commit not in existing:
            existing.append(commit)

    return f"[{', '.join(existing)}]" if existing else "-"


def update_tasklist(
    original_text: str,
    task_code: str,
    status: str | None,
    commits: list[str],
) -> tuple[str, bool]:
    """Update one task row of a marked task table; raises ValueError on an invalid tasklist structure."""
    task = next((task for task in tasks(original_text) if task["code"] == task_code), None)
    if task is None:
        return original_text, False

    lines = original_text.splitlines(keepends=True)
    line = lines[task["line"]]
    ending = line[len(line.rstrip("\r\n")):]
    row = row_cells(line)
    if commits and len(row) < 5:
        raise ValueError(f"task {task_code} has no Commit column")
    if status:
        row[0] = STATUS_MAP[status]
    if commits:
        row[4] = normalize_commit_cell(row[4], commits)
    lines[task["line"]] = f"| {' | '.join(row)} |" + ending
    return "".join(lines), True


def main() -> int:
    if sys.version_info < (3, 12):
        print("error: Python 3.12 or newer is required", file=sys.stderr)
        return 1
    args = parse_args()

    if not args.task_code.strip() or "|" in args.task_code:
        print("error: invalid task code.", file=sys.stderr)
        return 1

    if not args.status and not args.add_commit:
        print("error: provide --status and/or --add-commit.", file=sys.stderr)
        return 1

    tasklist_path = Path(args.tasklist_path).resolve()
    if not tasklist_path.exists():
        print(f"error: file not found: {tasklist_path}", file=sys.stderr)
        return 1

    original_text = tasklist_path.read_text(encoding="utf-8")
    try:
        updated_text, found = update_tasklist(
            original_text=original_text,
            task_code=args.task_code.strip(),
            status=args.status,
            commits=args.add_commit,
        )
    except ValueError as error:
        print(f"error: invalid tasklist structure in {tasklist_path}: {error}; file left unchanged", file=sys.stderr)
        return 1

    if not found:
        print(f"error: task {args.task_code} not found in {tasklist_path}", file=sys.stderr)
        return 1

    if args.dry_run:
        sys.stdout.write(updated_text)
        return 0

    tasklist_path.write_text(updated_text, encoding="utf-8", newline="\n")
    print(f"updated {tasklist_path} -> {args.task_code}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
