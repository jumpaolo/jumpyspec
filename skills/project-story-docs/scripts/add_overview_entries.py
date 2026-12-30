#!/usr/bin/env python3
"""Compatibility entry point for story_docs.py overview add."""
from commands.overview import add as _command
from commands.overview.add import *  # noqa: F403
from common.cli import standalone


def main() -> int:
    return standalone(_command)


if __name__ == "__main__":
    raise SystemExit(main())
