"""Read one managed story document and emit a single UTF-8 selection."""
from __future__ import annotations

import argparse
import re
import sys

from .cli import document_path, existing_story
from .document_contract import AmbiguousIdentifier, require_schema
from .output import ReadStatus, render_read
from .story_document import check_header, visible_markdown


class NotFound(ValueError):
    """A requested item or section is absent."""


def identifier(pattern: str):
    def parse(value: str) -> str:
        if not re.fullmatch(pattern, value):
            raise argparse.ArgumentTypeError(f"Invalid identifier: {value}")
        return value
    return parse


def operations(actions, document: str, get, list_items, states):
    """Register common options, leaving domain-specific selectors to the caller."""
    parsers = []
    for name, select in (("get", get), ("list", list_items)):
        parser = actions.add_parser(name, help=select.__doc__, description=select.__doc__)
        existing_story(parser)
        parser.add_argument("--format", choices=("json", "markdown"), default="json",
                            help="Output format (default: json)")
        parser.set_defaults(execute=execute, document=document, select=select)
        parsers.append(parser)
    parsers[1].add_argument("--state", choices=states, help="Only include this state")
    return parsers


def execute(args: argparse.Namespace) -> int:
    try:
        path = document_path(args, args.document)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return ReadStatus.USAGE
    text = path.read_text(encoding="utf-8-sig")
    try:
        require_schema(text)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return ReadStatus.UNMANAGED
    check_header(text, args.story_code, args.document)
    visible_markdown(text, args.document)
    try:
        items = args.select(text, args)
    except (NotFound, AmbiguousIdentifier) as error:
        print(f"error: {error}", file=sys.stderr)
        return ReadStatus.NOT_FOUND if isinstance(error, NotFound) else ReadStatus.AMBIGUOUS
    result = render_read(args.story_code, args.document, items, output_format=args.format)
    sys.stdout.buffer.write(result.encode("utf-8"))
    return ReadStatus.OK
