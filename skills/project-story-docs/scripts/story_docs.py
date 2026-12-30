#!/usr/bin/env python3
"""Create and maintain story documents in a project."""
from __future__ import annotations

import argparse

from commands import scaffold
from commands.decision import add as add_decision
from commands.overview import add as add_overview_entries, retire as retire_overview_entry
from common.cli import bind, run


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True, metavar="COMMAND")
    bind(commands.add_parser("scaffold", help=scaffold.__doc__), scaffold)

    for name, description, operations in (
        ("decision", "Manage the story decision log.", {"add": add_decision}),
        ("overview", "Manage requirements, constraints and acceptance criteria.",
         {"add": add_overview_entries, "retire": retire_overview_entry}),
    ):
        group = commands.add_parser(name, help=description, description=description)
        actions = group.add_subparsers(required=True, metavar="OPERATION")
        for action, module in operations.items():
            bind(actions.add_parser(action, help=module.__doc__, description=module.__doc__), module)
    return run(parser, argv)


if __name__ == "__main__":
    raise SystemExit(main())
