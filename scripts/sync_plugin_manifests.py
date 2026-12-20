#!/usr/bin/env python3
"""Generate provider manifests and catalogs from pyproject.toml and the skill tree."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import tomllib

ROOT = Path(__file__).resolve().parent.parent
OUTPUTS = (
    "plugin.json",
    ".claude-plugin/plugin.json",
    ".kimi-plugin/plugin.json",
    ".antigravity-plugin/plugin.json",
    ".agents/plugins/marketplace.json",
    ".claude-plugin/marketplace.json",
    ".grok-plugin/marketplace.json",
    "skills/index.json",
)


def metadata(project_root: Path) -> tuple[dict, dict]:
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
    if repository != f"https://github.com/{publisher}/{name}":
        raise ValueError("Repository must match the HTTPS GitHub publisher/name identity")
    for value in (project["description"], settings["display-name"], project["license"]):
        if not isinstance(value, str) or not value.strip() or "\n" in value or "\r" in value:
            raise ValueError("Plugin metadata must contain non-empty single-line strings")
    return {
        "name": name, "version": version, "description": project["description"],
        "author": {"name": publisher, "url": f"https://github.com/{publisher}"},
        "homepage": project["urls"]["Homepage"], "repository": repository,
        "license": project["license"],
    }, settings


def openai_interface(settings: dict, repository: str) -> dict:
    """Apply final directory limits, which are stricter than ZIP upload limits."""
    listing = settings["listing"]
    display = settings["display-name"]
    short = listing["tagline"]
    long = listing["long-description"]
    category = listing["category"]
    for field, value, limit in (("displayName", display, 30), ("shortDescription", short, 30),
                                ("longDescription", long, 4000)):
        if not isinstance(value, str) or not value.strip() or len(value) > limit:
            raise ValueError(f"{field} must contain 1 to {limit} characters")
        if field != "longDescription" and value.splitlines() != [value]:
            raise ValueError(f"{field} must fit on one line")
    if not isinstance(category, str) or not category.strip() or category.splitlines() != [category]:
        raise ValueError("category must be a non-empty single-line string")

    prompts = listing["default-prompts"]
    if not isinstance(prompts, list) or not 1 <= len(prompts) <= 3:
        raise ValueError("Provide one to three default prompts")
    for prompt in prompts:
        if (not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 128
                or prompt.splitlines() != [prompt] or "@" in prompt):
            raise ValueError("Each default prompt must fit on one line of 1 to 128 characters without mentions")
    if len({prompt.strip() for prompt in prompts}) != len(prompts):
        raise ValueError("Default prompts must be unique")

    icon = listing["icon"]
    if not re.fullmatch(r"\./assets/[A-Za-z0-9_-]+\.svg", icon):
        raise ValueError("Use a relative SVG path under ./assets/ for the JumpySpec icon")
    return {
        "displayName": display, "shortDescription": short, "longDescription": long,
        "category": category, "defaultPrompt": prompts,
        "logo": icon, "composerIcon": icon,
        "supportURL": f"{repository}/issues",
        "privacyPolicyURL": f"{repository}/blob/main/PRIVACY.md",
    }


def listing_description(listing: dict) -> str:
    """Combine the shared copy for directories with a single description field."""
    summary = listing["summary"]
    if not isinstance(summary, str) or not summary.strip() or summary.splitlines() != [summary]:
        raise ValueError("Listing summary must be a non-empty single-line string")
    tagline = listing["tagline"]
    # A complete summary may already include the tagline as its closing phrase.
    if re.search(rf"(?<!\w){re.escape(tagline)}(?!\w)", summary, re.IGNORECASE):
        return summary
    separator = " " if tagline.endswith((".", "!", "?")) else ". "
    return tagline + separator + summary


def opencode_catalog(project_root: Path, version: str) -> dict:
    """List the relative files OpenCode downloads for each skill."""
    root = project_root / "skills"
    entries = []
    if root.is_symlink() or root.is_junction():
        raise ValueError(f"Linked skill root: {root}")
    for skill in sorted(root.glob("project-*")):
        if not skill.is_dir():
            continue
        if skill.is_symlink() or skill.is_junction() or not re.fullmatch(r"project-[a-z0-9]+(?:-[a-z0-9]+)*", skill.name):
            raise ValueError(f"Invalid skill directory: {skill}")
        entry = skill / "SKILL.md"
        if not entry.is_file() or entry.is_symlink():
            raise ValueError(f"Missing or linked skill entry: {entry}")
        files = []
        for folder, suffix in (("assets", ".json"), ("references", ".md"), ("scripts", ".py")):
            source = skill / folder
            if source.is_symlink() or source.is_junction():
                raise ValueError(f"Linked skill resource directory: {source}")
            for path in source.rglob(f"*{suffix}"):
                relative = path.relative_to(skill).as_posix()
                if not re.fullmatch(r"(?:[A-Za-z0-9_-]+/)+[A-Za-z0-9_-]+" + re.escape(suffix), relative):
                    continue
                if not path.is_file() or path.resolve() != path:
                    raise ValueError(f"Invalid skill resource: {path}")
                files.append(relative)
        entries.append({"name": skill.name, "version": version, "files": ["SKILL.md", *sorted(files)]})
    if not entries:
        raise ValueError("No project skills found")
    return {"skills": entries}


def documents(project_root: Path) -> dict[str, dict]:
    common, settings = metadata(project_root)
    display_name = settings["display-name"]
    interface = openai_interface(settings, common["repository"])
    listing = settings["listing"]
    description = listing_description(listing)
    portable = {
        "$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
        **common,
        "description": description,
        # Kiro uses these keywords for activation. Avoid broad search terms like "markdown".
        "keywords": [common["name"]],
        "extensions": {"com.openai": {"interface": interface}},
    }
    claude = {**common, "description": description}
    # Keep this serializer within Kimi's documented metadata fields/types.
    kimi = {
        **{key: common[key] for key in ("name", "version", "homepage", "license")},
        "description": description,
        "skills": "./skills/",
        "interface": {
            "displayName": display_name,
            "shortDescription": listing["tagline"],
            "longDescription": listing["long-description"],
            "developerName": common["author"]["name"],
            "websiteURL": common["homepage"],
        },
    }
    keywords = listing.get("keywords", [])
    if not isinstance(keywords, list) or not all(
        isinstance(word, str) and word.strip() and word == word.lower() for word in keywords
    ):
        raise ValueError("Listing keywords must be a list of non-empty lowercase search terms")
    antigravity = {
        "$schema": "https://antigravity.google/schemas/v1/plugin.json",
        **common, "displayName": display_name, "description": description,
        "logo": listing["icon"], "suggestedPrompts": listing["default-prompts"],
    }
    if keywords:
        antigravity["keywords"] = keywords
    codex_marketplace = {
        "name": common["name"], "interface": {"displayName": display_name},
        "plugins": [{
            "name": common["name"], "source": {"source": "local", "path": "./"},
            "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
            "category": interface["category"],
        }],
    }
    claude_marketplace = {
        "name": common["name"], "description": description,
        "owner": common["author"],
        "plugins": [{"name": common["name"], "source": "./", "description": description}],
    }
    # Grok's terminal skips local catalogue entries pointing to the repository root.
    grok_entry = {
        "name": common["name"], "version": common["version"], "description": description,
        "source": {"source": "url", "url": common["repository"] + ".git"},
        "category": listing["category"].lower(),
    }
    if keywords:
        grok_entry["keywords"] = keywords
    grok_marketplace = {
        "name": common["name"], "description": description,
        "owner": common["author"], "plugins": [grok_entry],
    }
    outputs = (portable, claude, kimi, antigravity, codex_marketplace, claude_marketplace, grok_marketplace,
               opencode_catalog(project_root, common["version"]))
    return dict(zip(OUTPUTS, outputs, strict=True))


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
