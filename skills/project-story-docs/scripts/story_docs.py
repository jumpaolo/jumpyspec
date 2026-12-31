#!/usr/bin/env python3
"""Create and maintain story documents in a project."""
from __future__ import annotations

import argparse

from commands import scaffold
from commands.analysis import pa
from commands.decision import add as add_decision, read as read_decision
from commands.overview import add as add_overview_entries, retire as retire_overview_entry
from commands.overview import read as read_overview
from common.cli import bind, run


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(required=True, metavar="COMMAND")
    bind(commands.add_parser("scaffold", help=scaffold.__doc__), scaffold)

    for name, description, operations, reader in (
        ("decision", "Manage the story decision log.", {"add": add_decision}, read_decision),
        ("overview", "Manage requirements, constraints and acceptance criteria.",
         {"add": add_overview_entries, "retire": retire_overview_entry}, read_overview),
    ):
        group = commands.add_parser(name, help=description, description=description)
        actions = group.add_subparsers(required=True, metavar="OPERATION")
        for action, module in operations.items():
            bind(actions.add_parser(action, help=module.__doc__, description=module.__doc__), module)
        reader.register(actions)

    analysis = commands.add_parser("analysis", help="Read the story analysis.")
    areas = analysis.add_subparsers(required=True, metavar="AREA")
    questions = areas.add_parser("pa", help=pa.__doc__, description=pa.__doc__)
    pa.register(questions.add_subparsers(required=True, metavar="OPERATION"))
    return run(parser, argv)


if __name__ == "__main__":
    raise SystemExit(main())
