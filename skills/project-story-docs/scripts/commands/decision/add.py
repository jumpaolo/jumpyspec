"""Append one decision to an existing v1 story log."""
from __future__ import annotations

import argparse
from datetime import datetime
import os
from pathlib import Path
import re

from common.cli import document_path, existing_story
from common.document_contract import contract, marker, records, stable_value
from common.json_input import add_input, read_object
from common.story_document import check_header, visible_markdown


DECISION = contract()["records"]["decision"]
INPUT_FIELDS = ("title", "decided_by", *DECISION["sections"])


def read_input(path: str | Path) -> dict[str, str]:
    data = read_object(path)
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
        check_header(text, story, DECISION["document"])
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


def configure(parser: argparse.ArgumentParser) -> None:
    existing_story(parser)
    add_input(parser, ", ".join(INPUT_FIELDS))


def execute(args: argparse.Namespace) -> int:
    path = document_path(args, DECISION["document"])
    code = append_decision(path, args.story_code, read_input(args.input))
    print(f"Added {code} to {args.story_code}/{DECISION['document']}")
    return 0
