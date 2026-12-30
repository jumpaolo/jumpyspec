"""Read the same UTF-8 JSON object from a file or from explicitly requested stdin."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


def add_input(parser: argparse.ArgumentParser, contents: str) -> None:
    parser.add_argument("--input", required=True, metavar="FILE|-",
                        help=f"UTF-8 JSON with {contents}. Use - to read standard input.")


def unique_fields(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate input field: {key}")
        result[key] = value
    return result


def read_object(source: str | Path) -> dict:
    raw = sys.stdin.buffer.read() if source == "-" else Path(source).read_bytes()
    try:
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_fields)
    except RecursionError as exc:
        raise ValueError("JSON nesting is too deep") from exc
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")
    return data
