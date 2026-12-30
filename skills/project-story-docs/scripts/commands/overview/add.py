"""Add numbered requirements, constraints or acceptance criteria to a v1 overview."""
from __future__ import annotations

import argparse
from pathlib import Path
import re

from common.cli import existing_story
from common.document_contract import mask_code, overview_entries
from common.json_input import add_input, read_object
from common.overview import OVERVIEW, SECTIONS, checked_section, prefix, run


def read_input(path: str | Path) -> dict[str, list[str]]:
    data = read_object(path)
    if not data:
        raise ValueError("Expected a JSON object with at least one category")
    extra = data.keys() - SECTIONS.keys()
    if extra:
        raise ValueError(f"Unexpected input fields: {', '.join(sorted(extra))}")
    for category, values in data.items():
        if not isinstance(values, list) or not values:
            raise ValueError(f"Expected a non-empty list for {category}")
        for i, value in enumerate(values):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"Expected non-empty text in {category}")
            lines = [line.strip() for line in value.strip().splitlines()]
            if any(not line or re.match(r"(?:[-*+] +)?\*\*(?:R|C|AC)\d|`{3,}|~{3,}", line)
                   or "<!--" in line for line in lines):
                raise ValueError(f"Expected plain entry text without codes, blank lines or markers in {category}")
            if lines[0].split()[0] == OVERVIEW["retired"]:
                raise ValueError(f"Reserved retirement prefix in {category}")
            values[i] = "\n  ".join(lines)
    return data


def insert(text: str, found: re.Match, block: str) -> str:
    # section() ends at the next heading, whose marker must stay adjacent to it.
    body = found.group("body")
    boundary = re.search(r"(?m)^<!-- jumpyspec:section ", mask_code(body))
    if boundary:
        body = body[:boundary.start()]
    newline = "\r\n" if text.startswith("<!--\r\n") else "\n"
    block = block.replace("\n", newline)
    point = found.start("body")
    placeholder = "- To be defined"
    if body.strip() == placeholder:
        start = point + body.index(placeholder)
        return text[:start] + block + text[start + len(placeholder):]
    content = body.rstrip("\r\n")
    end = point + len(content)
    before = newline if content else ""
    after = newline if not body else ""
    return text[:end] + before + block + after + text[end:]


def add(text: str, data: dict[str, list[str]]) -> tuple[str, str]:
    assigned = []
    for category, values in data.items():
        key = SECTIONS[category]
        found, items = checked_section(text, key)
        series = prefix(key)
        highest = max((int(item.code[len(series):]) for item in items), default=0)
        codes = [f"{series}{highest + i:02d}" for i in range(1, len(values) + 1)]
        block = "\n".join(f"- **{code}** {value}" for code, value in zip(codes, values))
        text = insert(text, found, block)
        result = overview_entries(text, key)
        if ([item.code for item in result] != [item.code for item in items] + codes
                or [item.text for item in result[len(items):]] != values):
            raise ValueError(f"Could not verify the new entries in {key}")
        assigned.extend(codes)
    return text, "Added " + ", ".join(assigned)


def configure(parser: argparse.ArgumentParser) -> None:
    existing_story(parser)
    add_input(parser, "lists of entry texts")


def execute(args: argparse.Namespace) -> int:
    data = read_input(args.input)
    return run(args, lambda text, args, path: add(text, data))
