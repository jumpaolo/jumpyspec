"""Shared argument handling for the story command and previous script names."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
from types import ModuleType

from .story_document import validate_codes


def existing_story(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("story_code", help="Existing story code, for example APP-DEMO-001")
    parser.add_argument("--project-root", type=Path, default=Path.cwd(), help="Project containing _docs")
    parser.add_argument("--docs-root", type=Path, help="Directory containing project folders, overrides --project-root")


def document_path(args: argparse.Namespace, document: str) -> Path:
    project, story = validate_codes(args.story_code, None)
    root = args.docs_root or args.project_root / "_docs"
    return root / project / story / document


def bind(parser: argparse.ArgumentParser, command: ModuleType) -> None:
    command.configure(parser)
    parser.set_defaults(execute=command.execute)


def run(parser: argparse.ArgumentParser, argv: list[str] | None = None) -> int:
    if sys.version_info < (3, 12):
        print("error: Python 3.12 or newer is required", file=sys.stderr)
        return 1
    args = parser.parse_args(argv)
    try:
        return args.execute(args)
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


def standalone(command: ModuleType) -> int:
    parser = argparse.ArgumentParser(description=command.__doc__)
    bind(parser, command)
    return run(parser)
