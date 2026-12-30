"""Common CLI, numbering checks and protected updates for story overviews."""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import stat

from .document_contract import OverviewEntry, contract, mask_code, overview_entries, section
from .cli import document_path
from .story_document import check_header, visible_markdown


OVERVIEW = contract()["overview"]
SECTIONS = OVERVIEW["sections"]
DOCUMENT = OVERVIEW["document"]


def prefix(key: str) -> str:
    return contract()["entries"][key]["prefix"]


def checked_section(text: str, key: str) -> tuple[re.Match, list[OverviewEntry]]:
    found = section(text, key)
    if found is None:
        raise ValueError(f"Missing marked section: {key}")
    items = overview_entries(text, key)
    series = prefix(key)
    numbers = {int(item.code[len(series):]) for item in items}
    if len(numbers) != len(items):
        raise ValueError(f"Ambiguous numbering in {key}")
    # An almost-valid list item can hide an occupied number from the reader.
    for line in mask_code(found.group("body")).splitlines():
        if re.match(rf"^[ \t]*(?:[-*+][ \t]+)?\*\*{series}\d", line) and not re.match(
                rf"^- \*\*{series}\d{{2,}}\*\*", line):
            raise ValueError(f"Ambiguous entry in {key}: {line}")
    return found, items


def update(path: Path, story: str, edit) -> str:
    """Stage a complete replacement. Both commands reserve the same sibling file."""
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected an existing regular file: {path}")
    stage = path.with_name(f".{path.name}.lock")
    try:
        stream = stage.open("xb")
    except FileExistsError:
        raise ValueError(f"Overview update already reserved: {stage}") from None
    try:
        with stream:
            stage.chmod(0o600)
            mode = stat.S_IMODE(path.stat().st_mode)
            original = path.read_bytes()
            text = original.decode("utf-8")
            check_header(text, story, DOCUMENT)
            visible_markdown(text, DOCUMENT)
            result, message = edit(text)
            if result != text:
                check_header(result, story, DOCUMENT)
                visible_markdown(result, DOCUMENT)
                stream.write(result.encode("utf-8"))
        if result != text:
            stage.chmod(mode)
        if path.read_bytes() != original:
            raise ValueError("The overview changed. Retry with the current file.")
        if result == text:
            stage.unlink()
        else:
            stage.replace(path)
        return message
    except BaseException:
        stage.unlink(missing_ok=True)
        raise


def run(args: argparse.Namespace, edit) -> int:
    path = document_path(args, DOCUMENT)
    message = update(path, args.story_code, lambda text: edit(text, args, path))
    print(f"{message} in {args.story_code}/{DOCUMENT}")
    return 0
