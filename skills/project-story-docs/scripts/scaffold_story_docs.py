#!/usr/bin/env python3
"""Compatibility entry point for story_docs.py scaffold."""
from commands import scaffold as _command
from commands.scaffold import *  # noqa: F403
from common.cli import standalone


def main() -> int:
    return standalone(_command)


if __name__ == "__main__":
    raise SystemExit(main())
