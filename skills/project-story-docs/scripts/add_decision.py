#!/usr/bin/env python3
"""Compatibility entry point for story_docs.py decision add."""
from commands.decision import add as _command
from commands.decision.add import *  # noqa: F403
from common.cli import standalone


def main() -> int:
    return standalone(_command)


if __name__ == "__main__":
    raise SystemExit(main())
