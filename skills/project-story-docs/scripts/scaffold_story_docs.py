#!/usr/bin/env python3

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import re
import sys

from document_contract import enum_labels, title_length_warning
from story_templates import add_language_argument, catalog, select_language


PROJECT_CODE_RE = re.compile(r"^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*$")
# TD-NNNN and ISS-NNNN are debt and issue codes, never story codes.
STORY_CODE_RE = re.compile(r"^(?!(?:TD|ISS)-[0-9]{4}(?![\w-]))([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*)-([0-9]{3,4})$")


@dataclass(frozen=True)
class StoryFileTemplate:
    file_name: str
    title: str
    description: str
    body: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create the standard _docs scaffold for a project story."
    )
    parser.add_argument(
        "story_code",
        nargs="?",
        help="Story code: the project code, a hyphen and 3 or 4 digits, for example APP-DEMO-001. Omit it with --next.",
    )
    parser.add_argument(
        "--next",
        action="store_true",
        help="Allocate the next free story number of --project-code (active stories, archive and planning).",
    )
    parser.add_argument(
        "--project-code",
        help="Optional project code. If omitted, it is inferred from story_code.",
    )
    parser.add_argument(
        "--project-root",
        default=".",
        help="Project root where the _docs directory will be created. Default: current directory.",
    )
    parser.add_argument("--docs-root", help="Directory containing project docs folders, including nested layouts.")
    parser.add_argument(
        "--author",
        default="JumpySpec",
        help="Author written in new document headers. Default: JumpySpec.",
    )
    parser.add_argument(
        "--title",
        help="Story title written as `title` in the overview header. Default: a placeholder to complete.",
    )
    parser.add_argument(
        "--with-design",
        action="store_true",
        help="Create the optional 04_design.md file.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite files if they already exist.",
    )
    add_language_argument(parser)
    return parser.parse_args()


def validate_codes(story_code: str, project_code: str | None) -> tuple[str, str]:
    story_match = STORY_CODE_RE.match(story_code)
    if not story_match:
        raise ValueError(
            "Invalid story code. Expected the project code, a hyphen and 3 or 4 digits, for example APP-DEMO-001."
        )

    inferred_project_code = story_match.group(1)
    final_project_code = project_code or inferred_project_code

    if not PROJECT_CODE_RE.match(final_project_code):
        raise ValueError(
            "Invalid project code. Expected uppercase letters and digits in hyphen-separated segments."
        )

    if final_project_code != inferred_project_code:
        raise ValueError(
            "Project code does not match the project prefix embedded in the story code."
        )

    return final_project_code, story_code


def next_story_code(project_docs: Path, project_code: str) -> str:
    """Next free story number: one more than any story folder, archived story or planning row."""
    pattern = re.compile(rf"(?<![\w-]){re.escape(project_code)}-([0-9]{{3,4}})(?![\w-])")
    numbers = [int(match[1]) for folder in (project_docs, project_docs / "_archive" / "stories") if folder.is_dir()
               for child in folder.iterdir() if child.is_dir() and (match := pattern.fullmatch(child.name))]
    planning = project_docs / "planning.md"
    if planning.is_file():
        numbers += [int(number) for number in pattern.findall(planning.read_text(encoding="utf-8"))]
    number = max(numbers, default=0) + 1
    if number > 9999:
        raise ValueError(f"No free story number left for {project_code}")
    return f"{project_code}-{number:03d}"


def build_header(
    file_name: str,
    story_code: str,
    author: str,
    description: str,
    title: str,
    language: str = "en",
    story_title: str | None = None,
) -> str:
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    title_line = f"title: {story_title}\n" if story_title is not None else ""
    return (
        "<!--\n"
        f"file: {file_name}\n"
        f"story: {story_code}\n"
        f"{title_line}"
        f"date: {timestamp}\n"
        f"author: {author}\n"
        f"language: {language}\n"
        "document-schema: jumpyspec.document/v1\n"
        f"description: {description}\n"
        "-->\n"
        f"# {story_code} - {title}\n\n"
    )


def write_template(
    destination: Path,
    template: StoryFileTemplate,
    story_code: str,
    author: str,
    force: bool,
    language: str,
    story_title: str | None = None,
) -> str:
    if destination.exists() and not force:
        return f"skip  {destination}"

    header = build_header(
        file_name=template.file_name,
        story_code=story_code,
        author=author,
        description=template.description,
        title=template.title,
        language=language,
        story_title=story_title,
    )
    # The tasklist legend lists the task states of the document contract.
    states = "\n".join(f"- {state} {name}" for state, name in enum_labels("task.state").items())
    body = template.body.replace("{task_states}", states)
    # A document without standard body (the decision log) ends after its title.
    destination.write_text((header + body).rstrip("\n") + "\n", encoding="utf-8", newline="\n")
    return f"write {destination}"


def main() -> int:
    if sys.version_info < (3, 12):
        print("error: Python 3.12 or newer is required", file=sys.stderr)
        return 1
    args = parse_args()

    project_root = Path(args.project_root).resolve()
    docs_root = Path(args.docs_root).resolve() if args.docs_root else project_root / "_docs"
    try:
        if args.next:
            if args.story_code or not args.project_code:
                raise ValueError("--next requires --project-code and no story code")
            if not PROJECT_CODE_RE.match(args.project_code):
                raise ValueError("Invalid project code. Expected uppercase letters and digits in hyphen-separated segments.")
            args.story_code = next_story_code(docs_root / args.project_code, args.project_code)
        elif not args.story_code:
            raise ValueError("Pass a story code, or --next with --project-code")
        project_code, story_code = validate_codes(args.story_code, args.project_code)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    docs_dir = docs_root / project_code / story_code
    if args.next:
        print(f"story {story_code}")
    try:
        texts = [path.read_text(encoding="utf-8") for path in docs_dir.glob("*.md")]
        language = select_language(args.language, texts, docs_dir.parent)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    docs_dir.mkdir(parents=True, exist_ok=True)

    print(f"docs  {docs_dir}")
    selected = catalog()
    templates = [StoryFileTemplate(**item) for item in selected["templates"]]
    story_title = (args.title or selected["story_title_placeholder"]).strip()
    if not story_title or "\n" in story_title or "\r" in story_title:
        print("error: --title must be a single non-empty line", file=sys.stderr)
        return 1
    if args.title and (too_long := title_length_warning(story_title)):
        print(f"warning: story title is {too_long}; it is the short description in cards and planning",
              file=sys.stderr)
    if args.with_design:
        templates.append(StoryFileTemplate(**selected["design"]))
    for template in templates:
        result = write_template(
            destination=docs_dir / template.file_name,
            template=template,
            story_code=story_code,
            author=args.author,
            force=args.force,
            language=language,
            story_title=story_title if template.file_name == "00_overview.md" else None,
        )
        print(result)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
