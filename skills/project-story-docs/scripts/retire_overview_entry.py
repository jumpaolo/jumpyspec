#!/usr/bin/env python3
"""Compatibility entry point for story_docs.py overview retire."""
from commands.overview import retire as _command
from commands.overview.retire import *  # noqa: F403
from common.cli import standalone


def main() -> int:
    return standalone(_command)


if __name__ == "__main__":
    raise SystemExit(main())
