#!/usr/bin/env python3
"""Generate native plugin manifests/catalogs from pyproject.toml; never install a plugin."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import tomllib
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
OUTPUTS = (
    "plugin.json",
    ".claude-plugin/plugin.json",
    ".kimi-plugin/plugin.json",
    ".antigravity-plugin/plugin.json",
    ".agents/plugins/marketplace.json",
    ".claude-plugin/marketplace.json",
)


def metadata(project_root: Path) -> dict:
    data = tomllib.loads((project_root / "pyproject.toml").read_text(encoding="utf-8"))
    project, settings = data["project"], data["tool"]["jumpyspec"]
    name, version = project["name"], project["version"]
    if len(name) > 64 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
        raise ValueError("Plugin name must be a lowercase kebab-case identifier")
    if not re.fullmatch(r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)", version):
        raise ValueError("Plugin version must be MAJOR.MINOR.PATCH")
    publisher = settings["publisher"]
    if not re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", publisher):
        raise ValueError("Publisher must identify the repository's GitHub account")
    repository = project["urls"]["Repository"]
    parsed = urlparse(repository)
    if parsed.scheme != "https" or parsed.netloc != "github.com" or parsed.path != f"/{publisher}/{name}":
        raise ValueError("Repository must match the HTTPS GitHub publisher/name identity")
    for value in (project["description"], settings["display-name"], settings["short-description"], project["license"]):
        if not isinstance(value, str) or not value.strip() or "\n" in value or "\r" in value:
            raise ValueError("Plugin metadata must contain non-empty single-line strings")
    return {
        "name": name, "version": version, "description": project["description"],
        "author": {"name": publisher, "url": f"https://github.com/{publisher}"},
        "homepage": project["urls"]["Homepage"], "repository": repository,
        "license": project["license"], "displayName": settings["display-name"],
        "shortDescription": settings["short-description"],
    }


def documents(project_root: Path) -> dict[str, dict]:
    common = metadata(project_root)
    display_name = common.pop("displayName")
    short_description = common.pop("shortDescription")
    portable = {
        "$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
        **common,
        "extensions": {"com.openai": {"interface": {
            "displayName": display_name, "shortDescription": short_description,
        }}},
    }
    claude = dict(common)
    # Keep this serializer within Kimi's documented metadata fields/types.
    kimi = {**{key: common[key] for key in ("name", "version", "description", "homepage", "license")},
            "skills": "./skills/", "interface": {
        "displayName": display_name, "shortDescription": short_description,
    }}
    antigravity = {
        "$schema": "https://antigravity.google/schemas/v1/plugin.json",
        **common, "displayName": display_name,
    }
    codex_marketplace = {
        "name": common["name"], "interface": {"displayName": display_name},
        "plugins": [{
            "name": common["name"], "source": {"source": "local", "path": "./"},
            "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
            "category": "Productivity",
        }],
    }
    claude_marketplace = {
        "name": common["name"], "description": common["description"],
        "owner": common["author"],
        "plugins": [{"name": common["name"], "source": "./", "description": common["description"]}],
    }
    return dict(zip(OUTPUTS, (portable, claude, kimi, antigravity, codex_marketplace, claude_marketplace), strict=True))


def synchronize(project_root: Path, output_root: Path, *, check: bool) -> list[str]:
    rendered = {name: json.dumps(value, indent=2, ensure_ascii=False) + "\n"
                for name, value in documents(project_root).items()}
    output_root = output_root.resolve()
    # Preflight every destination before creating any file, including generated catalogs.
    for name in rendered:
        destination = output_root / name
        for path in (destination, *destination.parents):
            if path == output_root:
                break
            if path.is_symlink():
                raise ValueError(f"Refusing a generated output through a symlink: {path}")
    stale = []
    for name, content in rendered.items():
        destination = output_root / name
        if not destination.exists() or destination.read_text(encoding="utf-8") != content:
            stale.append(name)
    if not check:
        for name in stale:
            destination = output_root / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(rendered[name], encoding="utf-8", newline="\n")
    return stale


def main() -> int:
    if sys.version_info < (3, 12):
        print("error: Python 3.12 or newer is required", file=sys.stderr)
        return 1
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", type=Path, default=ROOT, help="Read canonical pyproject.toml from this checkout")
    parser.add_argument("--output-root", type=Path, help="Stage generated files in this directory instead of the checkout")
    parser.add_argument("--check", action="store_true", help="Report drift without creating or changing files")
    args = parser.parse_args()
    try:
        stale = synchronize(args.project_root.resolve(), args.output_root or args.project_root, check=args.check)
    except (KeyError, OSError, ValueError, TypeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    for name in stale:
        print(f"{'stale' if args.check else 'updated'} {name}")
    return int(args.check and bool(stale))


if __name__ == "__main__":
    raise SystemExit(main())
