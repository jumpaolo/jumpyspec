#!/usr/bin/env python3
"""Print a patch adding options table markers to existing v1 TD details."""
from __future__ import annotations

import argparse
from difflib import diff_bytes, unified_diff
from pathlib import Path
import re
import sys

from document_contract import debt_options, marker, mask_code, require_schema, section


TABLE_ID = "debt.options"
DETAIL_NAME = re.compile(r"TD-[0-9]{4}\.md")
TABLE_MARKER = re.compile(r"(?m)^<!-- jumpyspec:table debt\.options(?=[ \t>]|$)")


def add_marker(text: str) -> str:
    require_schema(text)
    if TABLE_MARKER.search(mask_code(text)):
        return text

    options = section(text, TABLE_ID)
    if options is None:
        raise ValueError(f"Missing marked {TABLE_ID} section")
    body = options.group("body")
    lines = body.splitlines(keepends=True)
    masked = mask_code(body)
    visible = re.sub(r"<!--.*?(?:-->|\Z)", lambda match: re.sub(r"[^\r\n]", " ", match[0]),
                     masked, flags=re.S).splitlines()
    candidates = [
        index for index, line in enumerate(visible)
        if line.lstrip().startswith("|") and (index == 0 or "|" not in visible[index - 1])
    ]
    if len(candidates) != 1:
        raise ValueError(f"Expected one options table in {TABLE_ID}, found {len(candidates)}")

    index = candidates[0]
    preceding = masked.splitlines()[:index]
    preceding = next((line for line in reversed(preceding) if line.strip()), "")
    if preceding.startswith("<!-- jumpyspec:table "):
        raise ValueError("Options table already has a different table marker")
    offset = options.start("body") + sum(map(len, lines[:index]))
    newline = "\r\n" if lines[index].endswith("\r\n") else "\n"
    return text[:offset] + marker("table", TABLE_ID) + newline + text[offset:]


def emit_patch(path: Path, original: bytes, updated: bytes) -> None:
    name = path.as_posix().encode("utf-8")
    patch = diff_bytes(unified_diff, original.splitlines(keepends=True), updated.splitlines(keepends=True),
                       fromfile=b"a/" + name, tofile=b"b/" + name)
    for line in patch:
        sys.stdout.buffer.write(line)
        if not line.endswith(b"\n"):
            sys.stdout.buffer.write(b"\n\\ No newline at end of file\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_docs", type=Path, help="Project documentation directory relative to the repository root")
    args = parser.parse_args()
    root = Path.cwd().resolve()
    docs = args.project_docs.resolve()
    if not docs.is_dir() or not docs.is_relative_to(root):
        parser.error("project_docs must be a directory inside the current working directory")

    paths = sorted(path for directory in (docs / "_tech_debt", docs / "_archive/tech_debt")
                   for path in directory.glob("TD-*.md") if DETAIL_NAME.fullmatch(path.name))
    if not paths:
        print("No TD detail files found.", file=sys.stderr)
        return 1

    planned = skipped = unchanged = 0
    for path in paths:
        relative = path.relative_to(root)
        try:
            original = path.read_bytes()
            candidate = add_marker(original.decode("utf-8"))
            _, warnings = debt_options(candidate)
            if warnings:
                raise ValueError(", ".join(warnings))
            updated = candidate.encode("utf-8")
        except (OSError, ValueError) as error:
            print(f"Skipped {relative}: {error}", file=sys.stderr)
            skipped += 1
            continue
        if original != updated:
            emit_patch(relative, original, updated)
            planned += 1
        else:
            unchanged += 1

    print(f"TD details: {planned} proposed, {unchanged} already marked, {skipped} skipped.", file=sys.stderr)
    return int(bool(skipped))


if __name__ == "__main__":
    raise SystemExit(main())
