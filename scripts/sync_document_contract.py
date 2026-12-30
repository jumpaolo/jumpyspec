#!/usr/bin/env python3
"""Sync standalone skill resources from the canonical document contract."""
from pathlib import Path
import argparse
import sys

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ("project-story-docs", "project-story-planning", "project-story-delivery", "project-issue-tracker",
          "project-tech-debt")
FILES = ("scripts/document_contract.py", "assets/document_contract.json", "references/document-contract.md")


def main() -> int:
    if sys.version_info < (3, 12):
        print("error: Python 3.12 or newer is required", file=sys.stderr)
        return 1
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Report stale package copies without writing")
    args = parser.parse_args()
    stale = []
    for skill in SKILLS:
        for name in FILES:
            source = ROOT / "contracts/documents/v1" / name
            destination = ROOT / "skills" / skill / name
            if skill == "project-story-docs" and name == "scripts/document_contract.py":
                destination = destination.parent / "common" / destination.name
            if not destination.exists() or destination.read_bytes() != source.read_bytes():
                stale.append(str(destination.relative_to(ROOT)))
                if not args.check:
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes(source.read_bytes())
    for name in stale:
        print(f"{'stale' if args.check else 'updated'} {name}")
    return int(args.check and bool(stale))


if __name__ == "__main__":
    raise SystemExit(main())
