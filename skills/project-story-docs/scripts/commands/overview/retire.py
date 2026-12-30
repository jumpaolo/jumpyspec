"""Retire one identified overview entry in place, optionally citing a story decision."""
from __future__ import annotations

import argparse
from pathlib import Path
import re

from common.cli import existing_story
from common.document_contract import contract, overview_entries, records
from common.overview import OVERVIEW, SECTIONS, checked_section, prefix, run
from common.story_document import check_header


def retire(text: str, args: argparse.Namespace, path: Path) -> tuple[str, str]:
    code = args.code
    key = next((k for k in SECTIONS.values() if re.fullmatch(rf"{prefix(k)}[0-9]{{2,}}", code)), None)
    if key is None:
        raise ValueError(f"Invalid overview code: {code}")
    _, items = checked_section(text, key)
    item = next((entry for entry in items if entry.code == code), None)
    if item is None:
        raise ValueError(f"Unknown overview code: {code}")
    if args.decision is not None:
        document = contract()["records"]["decision"]["document"]
        log = path.with_name(document).read_bytes().decode("utf-8")
        check_header(log, args.story_code, document)
        if args.decision not in records(log):
            raise ValueError(f"Unknown decision in this story: {args.decision}")
    if item.state == "retired":
        if args.decision is not None and args.decision != item.decision:
            raise ValueError(f"{code} is already retired with a different reference. Confirm the intended decision.")
        return text, f"Already retired {code}"

    marker = OVERVIEW["retired"] + " -"
    if args.decision:
        marker += f" ({args.decision})"
    if text[item.start - 1] not in " \t":
        marker = " " + marker
    if item.text:
        marker += " "
    result = text[:item.start] + marker + text[item.start:]
    after = next(entry for entry in overview_entries(result, key) if entry.code == code)
    if after.state != "retired" or after.decision != args.decision or after.text != item.text:
        raise ValueError(f"Ambiguous retirement prefix or decision reference for {code}")
    return result, f"Retired {code}"


def configure(parser: argparse.ArgumentParser) -> None:
    existing_story(parser)
    parser.add_argument("--code", required=True, help="Existing R, C or AC code, for example R03")
    parser.add_argument("--decision", help="Optional decision in the same story, for example D05")


def execute(args: argparse.Namespace) -> int:
    return run(args, retire)
