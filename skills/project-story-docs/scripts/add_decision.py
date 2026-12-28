#!/usr/bin/env python3
"""Append one decision to an existing v1 story log."""
from __future__ import annotations

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import re
import sys

from document_contract import contract, marker, mask_code, records, require_schema, stable_value
from scaffold_story_docs import validate_codes


DECISION = contract()["records"]["decision"]
INPUT_FIELDS = ("title", "decided_by", *DECISION["sections"])


def unique_fields(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate input field: {key}")
        result[key] = value
    return result


def visible_markdown(text: str, source: str) -> str:
    # A probe after the last line must remain visible for the next marker.
    visible = mask_code(text + "\nEND")
    if not visible.endswith("\nEND"):
        raise ValueError(f"Unclosed code fence in {source}")
    return visible[:-4]


def read_input(path: Path) -> dict[str, str]:
    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields)
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")
    extra = data.keys() - set(INPUT_FIELDS)
    if extra:
        raise ValueError(f"Unexpected input fields: {', '.join(sorted(extra))}")
    for key in INPUT_FIELDS:
        value = data.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Expected a non-empty string for {key}")
        if key in ("title", "decided_by"):
            if value.splitlines() != [value]:
                raise ValueError(f"Expected a single line for {key}")
            data[key] = value.strip()
        else:
            body = value.replace("\r\n", "\n").replace("\r", "\n")
            if re.search(r"(?m)^(?:#{1,3} |[ \t]*<!--[ \t]*jumpyspec:)", visible_markdown(body, key)):
                raise ValueError(f"Reserved heading or marker in {key}. Use #### or a fenced code example.")
            data[key] = body
    return data


def next_code(text: str) -> str:
    """Check ID ownership only. Other document diagnostics belong to the verification skill."""
    ids = set(records(text))
    numbers = {int(code[1:]) for code in ids}
    if len(numbers) != len(ids):
        raise ValueError("Ambiguous decision numbering")

    # records() sees only well-formed entries. Never reuse an ID visible only on a field or section.
    visible = visible_markdown(text, DECISION["document"])
    for line in visible.splitlines():
        match = re.match(r"\s*<!--\s*jumpyspec:(entry|field|section)\s+decision\.([^\s.]*)", line)
        if not match:
            continue
        kind, code = match.groups()
        if code not in ids or (kind == "entry" and line.rstrip() != marker("entry", f"decision.{code}")):
            raise ValueError(f"Cannot determine the next decision number. Check the marker for {code}.")
    return f"{DECISION['prefix']}{max(numbers, default=0) + 1:02d}"


def render_decision(code: str, data: dict[str, str]) -> str:
    key = f"decision.{code}"
    lines = [
        f"<!-- {datetime.now():%Y-%m-%d %H:%M:%S} -->",
        marker("entry", key),
        f"## {DECISION['heading']} {code[1:]} - {data['title']}",
        "",
    ]
    values = {"state": stable_value("decision.state", "active"), "decided_by": data["decided_by"]}
    for name, label in DECISION["fields"].items():
        lines.extend([marker("field", f"{key}.{name}"), f"- **{label}**: {values[name]}"])
    for name, label in DECISION["sections"].items():
        lines.extend(["", marker("section", f"{key}.{name}"), f"### {label}", "", data[name]])
    return "\n".join(lines) + "\n"


def append_decision(path: Path, story: str, data: dict[str, str]) -> str:
    # Lock the existing log across allocation and append. Closing the handle releases the lock.
    with path.open("r+b", buffering=0) as log:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(log.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(log, fcntl.LOCK_EX | fcntl.LOCK_NB)

        original = log.read()
        text = original.decode("utf-8")
        require_schema(text)
        header = text.split("-->", 1)[0].splitlines()
        for key, expected in (("story", story), ("file", DECISION["document"])):
            values = [line.partition(":")[2].strip() for line in header if line.startswith(key + ":")]
            if values != [expected]:
                raise ValueError(f"Expected {key}: {expected} in the log header")
        code = next_code(text)
        newline = "\r\n" if text.startswith("<!--\r\n") else "\n"
        separator = "\n" if text.endswith("\n") else "\n\n"
        block = (separator + render_decision(code, data)).replace("\n", newline).encode("utf-8")
        if log.seek(0, os.SEEK_END) != len(original):
            raise ValueError("The decision log changed. Retry with the current file.")
        try:
            if log.write(block) != len(block):
                raise OSError("Incomplete decision write")
        except OSError:
            log.truncate(len(original))
            raise
    return code


def main() -> int:
    if sys.version_info < (3, 12):
        print("error: Python 3.12 or newer is required", file=sys.stderr)
        return 1
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("story_code", help="Existing story code, for example APP-DEMO-001")
    parser.add_argument("--input", type=Path, required=True, help="UTF-8 JSON file with " + ", ".join(INPUT_FIELDS))
    parser.add_argument("--project-root", type=Path, default=Path.cwd(), help="Project containing _docs")
    parser.add_argument("--docs-root", type=Path, help="Directory containing project folders, overrides --project-root")
    args = parser.parse_args()
    try:
        project, story = validate_codes(args.story_code, None)
        root = args.docs_root or args.project_root / "_docs"
        path = root / project / story / DECISION["document"]
        code = append_decision(path, story, read_input(args.input))
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    print(f"Added {code} to {story}/{DECISION['document']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
