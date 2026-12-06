#!/usr/bin/env python3
"""Deterministic execution-plan maintenance; ranking and readiness remain human decisions."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime
import difflib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import unquote, urlsplit

from update_planning import (
    PROJECT_CODE_RE, STORY_CODE_PATTERN, STORY_ROW_RE, STORY_STATE_RE,
    parse_existing_story_rows, resolve_project_docs_dir, split_existing_planning,
)


from planning_templates import add_language_argument, detect_language, select_language
from document_contract import (
    SCHEMA, before_table, enum_labels, marker, message, table_header, table_indices, tasks, typed_references,
)

SEPARATOR = "| --- | --- | --- | --- | --- |"

REF = re.compile(rf"(?<![\w-])({STORY_CODE_PATTERN})(?:\.(F\d{{2}}(?:T\d{{2}})?))?(?![\w-])")
LINK = re.compile(r"(?<!!)\[[^\]\n]*\]\(([^)\n]+)\)")


@dataclass(frozen=True)
class Row:
    cells: tuple[str, ...]

    @property
    def story(self) -> str:
        matches = re.findall(STORY_CODE_PATTERN, self.cells[1])
        codes = set(matches)
        if len(codes) != 1:
            raise ValueError(f"Unrecognized story: {self.cells[1]}")
        return codes.pop()

    def render(self) -> str:
        return "|" + "|".join(self.cells) + "|"

    def with_cell(self, index: int, value: str) -> Row:
        cells = list(self.cells)
        original = cells[index]
        cells[index] = original[:len(original) - len(original.lstrip())] + value + original[len(original.rstrip()):]
        return Row(tuple(cells))


def cells(line: str, count: int) -> tuple[str, ...]:
    parts = re.split(r"(?<!\\)\|", line.strip())
    if len(parts) != count + 2 or parts[0] or parts[-1]:
        raise ValueError(f"Unrecognized table columns (escape pipes with \\| in cells): {line}")
    return tuple(parts[1:-1])


def registry(text: str, project_code: str) -> dict[str, str]:
    _, table, _ = split_existing_planning(text)
    parsed = parse_existing_story_rows(table)
    result = {}
    for code, line in parsed.items():
        cells(line, 4)
        if not code.startswith(project_code + "-") or not re.fullmatch(re.escape(project_code) + r"-\d{3,4}", code):
            raise ValueError(f"Story from another project in registry: {code}")
        result[code] = STORY_ROW_RE.match(line).group("status")
    return result


def state(cell: str) -> str:
    """The state symbol at the start of a state cell; the text after it is free."""
    marker = re.match(rf"^`?({STORY_STATE_RE})`?(?:\s|$)", cell.strip())
    if marker is None:
        raise ValueError(f"State cell must start with a story state symbol: {cell.strip()}")
    return marker[1]


def sync_state(old: str, status: str) -> str:
    """Write a new state in the cell's form: symbol alone, or symbol and its English label."""
    if state(old) == status:
        return old.strip()
    if old.strip().startswith("`") and old.strip().endswith("`"):
        return "`" + sync_state(old.strip()[1:-1], status) + "`"
    if re.match(rf"^{STORY_STATE_RE}$", old.strip()):
        return status
    symbol = f"`{status}`" if old.strip().startswith("`") else status
    return f"{symbol} {enum_labels('story.state')[status]}"


def parse_plan(text: str) -> tuple[str, list[Row], str, dict[str, str]]:
    header = re.match(r"\A<!--\n(?P<body>.*?)\n-->\n", text, re.S)
    if not header:
        raise ValueError("Unrecognized execution_plan.md header; no writes performed")
    metadata = {}
    for line in header.group("body").splitlines():
        key, separator, value = line.partition(":")
        if not separator or key in metadata or not value.strip():
            raise ValueError(f"Unrecognized or duplicate metadata: {line}")
        metadata[key] = value.strip()
    for key in ("file", "date", "author", "description"):
        if key not in metadata:
            raise ValueError(f"Missing creation metadata: {key}; do not invent it")
    if metadata.keys() - {"file", "date", "author", "updated", "updated_by", "description", "language", "document-schema"}:
        raise ValueError("Header has unrelated fields or history; retain creation and latest update only")
    if metadata["file"] != "execution_plan.md":
        raise ValueError("The file field must be execution_plan.md")
    if "updated" in metadata:
        try:
            try:
                timestamp = datetime.fromisoformat(metadata["updated"])
            except ValueError:
                timestamp = datetime.strptime(metadata["updated"], "%Y-%m-%d %H:%M:%S %z")
            if timestamp.utcoffset() is None:
                raise ValueError()
        except ValueError:
            raise ValueError("updated must be an ISO timestamp with time and UTC offset") from None
    lines = text[header.end():].splitlines(keepends=True)
    candidates = table_indices(text, "plan.order")
    offset = text[:header.end()].count("\n")
    start = candidates[0] - offset if len(candidates) == 1 else None
    if start is None or start + 1 >= len(lines):
        raise ValueError("Unrecognized execution_plan.md table; check the five columns")
    if not re.fullmatch(r"\|(?:[ \t]*:?-+:?[ \t]*\|){5}", lines[start + 1].strip()):
        raise ValueError("Invalid execution_plan.md table separator")
    prefix = "".join(lines[:start])
    title_count = 0
    for line in prefix.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("# "):
            title_count += 1
    if title_count != 1 or len(re.findall(r"\]\(planning\.md\)", prefix)) != 1:
        raise ValueError("The plan needs one title and one relative planning.md link")
    rows = []
    end = start + 2
    while end < len(lines) and lines[end].lstrip().startswith("|"):
        row = Row(cells(lines[end], 5))
        if not row.cells[0].strip().isdigit():
            raise ValueError(f"Nonnumeric priority: {row.cells[0]}")
        state(row.cells[2])
        if any(not cell.strip() for cell in row.cells):
            raise ValueError(f"Empty cell: {row.story}")
        rows.append(row)
        end += 1
    suffix = "".join(lines[end:])
    if suffix.strip():
        raise ValueError("The plan contains sections or history after the table; move them outside the plan")
    codes = [row.story for row in rows]
    if len(codes) != len(set(codes)):
        raise ValueError("Duplicate story in plan")
    priorities = [int(row.cells[0]) for row in rows]
    if priorities != list(range(1, len(rows) + 1)):
        raise ValueError("Priorities must be unique and consecutive in order 1..n; review with the PO")
    return text[:header.end()] + prefix + lines[start] + lines[start + 1], rows, suffix, metadata


def story_dir(docs: Path, code: str) -> Path:
    active = docs / code
    archived = docs / "_archive/stories" / code
    if active.is_dir() and archived.is_dir():
        raise ValueError(f"Story is both active and archived: {code}")
    if active.is_dir():
        return active
    if archived.is_dir():
        return archived
    raise ValueError(f"Reference has no active or archived directory: {code}")


def story_tasks(folder: Path) -> list[dict]:
    """Tasks of the marked task tables of a story (phase, code, state)."""
    tasklist = folder / "02_tasklist.md"
    if not tasklist.exists():
        return []
    try:
        return tasks(tasklist.read_text(encoding="utf-8"))
    except ValueError as error:
        raise ValueError(f"Invalid tasklist structure in {tasklist}: {error}") from None


def verify_reference(docs: Path, reference: str) -> tuple[str, str | None, bool]:
    match = REF.fullmatch(reference)
    if not match:
        raise ValueError(f"Unrecognized reference: {reference}")
    code, unit = match.groups()
    folder = story_dir(docs, code)
    found = story_tasks(folder)
    if unit:
        # A phase is the marked table of that phase; a task is its code in any marked table.
        selected = [task["state"] for task in found if task["code"] == unit or (len(unit) == 3 and task["phase"] == unit)]
        if not selected:
            raise ValueError(f"Phase/task not found: {reference}")
        # Moved/cancelled tasks do not prove that a requested capability was delivered.
        return code, unit, all(status == "[x]" for status in selected)
    return code, None, False


def check_links(text: str, docs: Path) -> None:
    for target in LINK.findall(text):
        parsed = urlsplit(target)
        if parsed.scheme or parsed.netloc or target.startswith("/"):
            raise ValueError(f"Use relative links in the plan: {target}")
        path = (docs / unquote(parsed.path)).resolve()
        if not path.is_relative_to(docs.resolve()) or not path.exists():
            raise ValueError(f"Invalid relative link: {target}")
        if parsed.fragment:
            if not path.is_file():
                raise ValueError(f"Anchor refers to a directory: {target}")
            content = path.read_text(encoding="utf-8")
            headings = re.findall(r"(?m)^#+\s+(.+)$", content)
            anchors = {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in headings}
            anchors.update(re.findall(r'(?:id|name)=[\'"]([^\'"]+)', content))
            if unquote(parsed.fragment) not in anchors:
                raise ValueError(f"Unverifiable anchor: {target}")


def diagnose(rows: list[Row], statuses: dict[str, str], docs: Path) -> list[str]:
    warnings = []
    graph: dict[str, set[str]] = {row.story: set() for row in rows}
    for row in rows:
        code = row.story
        folder = story_dir(docs, code)
        if statuses[code] == "[a]" or folder == docs / "_archive/stories" / code:
            raise ValueError(f"Archived story in priority order: {code}")
        for field in row.cells[3:]:
            # Link URLs are verified separately; references in prose/labels are checked here.
            prose = LINK.sub(lambda m: m.group().split("](")[0] + "]", field)
            for reference in REF.finditer(prose):
                verify_reference(docs, reference.group())
        unresolved = False
        for kind, reference in typed_references(row.cells[4]):
            dependency, unit, delivered = verify_reference(docs, reference.strip())
            if kind != "requires":
                continue
            if dependency not in statuses:
                raise ValueError(f"Prerequisite absent from registry: {reference}")
            if statuses[dependency] == "[e]" and unit is None:
                raise ValueError(f"Evergreen cannot satisfy a whole-story closure prerequisite: {reference}; specify a phase/task or verified capability")
            satisfied = delivered if unit else statuses[dependency] in {"[x]", "[a]"}
            if not satisfied:
                unresolved = True
                warnings.append(f"{code}: unmet prerequisite {reference}; check tasklist and decisions")
                # Only whole-story requirements are edges between story closures.
                # Task/phase requirements need their own dependency graph, not story projection.
                if unit is None and dependency in graph:
                    graph[code].add(dependency)
        if statuses[code] == "[s]":
            warnings.append(f"{code}: suspended; selection does not authorize resumption")
        if not unresolved:
            warnings.append(f"{code}: readiness requires tasklist, decisions, and current assignment checks; the table alone is insufficient")
    visiting, visited = set(), set()

    def visit(code: str, trail: list[str]) -> None:
        if code in visiting:
            raise ValueError("Cycle in necessary prerequisites: " + " -> ".join(trail + [code]))
        if code in visited:
            return
        visiting.add(code)
        for dependency in sorted(graph[code]):
            visit(dependency, trail + [code])
        visiting.remove(code)
        visited.add(code)

    for code in graph:
        visit(code, [])
    # Explicit delivery nodes avoid projecting task/phase coordination onto
    # whole-story closures. Only exact, declared delivery dependencies form edges.
    deliveries = {}
    for row in rows:
        nodes = [reference for _, reference in typed_references(row.cells[3], delivery=True)]
        if len(nodes) > 1:
            raise ValueError(f"Specify only one explicit next delivery: {row.story}")
        if nodes:
            reference = nodes[0].strip()
            code, unit, _ = verify_reference(docs, reference)
            if code != row.story or not unit:
                raise ValueError(f"delivery() must identify this row's phase/task: {reference}")
            deliveries[reference] = row
    graph = {node: set() for node in deliveries}
    for node, row in deliveries.items():
        for kind, reference in typed_references(row.cells[4]):
            if kind == "requires" and reference.strip() in deliveries:
                _, _, delivered = verify_reference(docs, reference.strip())
                if not delivered:
                    graph[node].add(reference.strip())
    visiting, visited = set(), set()
    for node in graph:
        visit(node, [])
    return warnings


def validate(text: str, planning: str, docs: Path, project_code: str, *, metadata_required: bool = True) -> list[str]:
    _, rows, _, metadata = parse_plan(text)
    statuses = registry(planning, project_code)
    expected = {code for code, status in statuses.items() if status not in {"[x]", "[a]"}}
    actual = {row.story for row in rows}
    if actual != expected:
        raise ValueError(f"Inconsistent plan coverage; agree placement with the PO for: {', '.join(sorted(expected - actual)) or '-'}; to remove: {', '.join(sorted(actual - expected)) or '-'}")
    for row in rows:
        if state(row.cells[2]) != statuses[row.story]:
            raise ValueError(f"State disagrees with registry: {row.story}; run sync")
    if metadata_required and not all(metadata.get(key) for key in ("updated", "updated_by")):
        raise ValueError("Missing latest-update metadata; run sync --updated-by with a real identity")
    check_links(text, docs)
    return diagnose(rows, statuses, docs)


def stamp(text: str, updated_by: str | None) -> str:
    if not updated_by or not updated_by.strip() or "\n" in updated_by or "\r" in updated_by:
        raise ValueError("Plan changes require --updated-by with the actual available identity")
    end = text.index("\n-->")
    header = text[:end]
    for key, value in (("updated", datetime.now().astimezone().isoformat(timespec="seconds")), ("updated_by", updated_by.strip())):
        if re.search(rf"(?m)^{key}:", header):
            header = re.sub(rf"(?m)^{key}:.*$", lambda _: f"{key}: {value}", header)
        else:
            header += f"\n{key}: {value}"
    return header + text[end:]


def ensure_backlink(planning: str) -> str:
    prefix, table, suffix = split_existing_planning(planning)
    pattern = r"(\[[^\]]*\]\()((?:\./)?(?:_planning/)?execution_plan\.md)(\))"
    links = list(re.finditer(pattern, planning))
    if len(links) > 1:
        raise ValueError("Duplicate plan backlink in registry; consolidate before synchronization")
    if links:
        return re.sub(pattern, lambda match: match[1] + "execution_plan.md" + match[3], planning)
    label = message("plan.link")
    return before_table(prefix, f"[{label}](execution_plan.md)\n\n", "story.register") + table + suffix


def import_plan(source: Path, docs: Path) -> str:
    """Rebase relative links when importing an existing proposal; never write its source."""
    source = source.resolve()
    if source == (docs / "execution_plan.md").resolve():
        raise ValueError("--from-plan must name a source different from the destination")
    text = source.read_text(encoding="utf-8")

    def rebase(match: re.Match) -> str:
        target = urlsplit(match[1])
        if target.scheme or target.netloc or target.path.startswith("/"):
            raise ValueError(f"Nonrelative link in source: {match[1]}")
        resolved = (source.parent / unquote(target.path)).resolve()
        if not resolved.is_relative_to(docs.resolve()):
            raise ValueError(f"Source link outside project: {match[1]}")
        # Markdown links use forward slashes on every platform, including Windows.
        relative = Path(os.path.relpath(resolved, docs)).as_posix()
        if target.fragment:
            relative += "#" + target.fragment
        return match[0].replace(match[1], relative)

    return LINK.sub(rebase, text)


def build_plan(docs: Path, project_code: str, planning: str, original: str | None,
               author: str, updated_by: str | None, proposal: list[dict] | None = None, language: str | None = None) -> tuple[str, list[str]]:
    statuses = registry(planning, project_code)
    expected = {code for code, status in statuses.items() if status not in {"[x]", "[a]"}}
    if original is not None:
        prefix, rows, suffix, metadata = parse_plan(original)
    else:
        if proposal is None:
            raise ValueError("Creation requires --proposal with order and reasons agreed with the PO")
        if not author.strip() or "\n" in author or "\r" in author:
            raise ValueError("Invalid creation author")
        language = select_language(language, [planning], docs)
        title = message("plan.title")
        table = table_header("plan.order")
        prefix = ("<!--\nfile: execution_plan.md\n"
                  f"date: {datetime.now().astimezone().isoformat(timespec='seconds')}\n"
                  f"author: {author}\nlanguage: {language}\ndocument-schema: {SCHEMA}\ndescription: {title}\n-->\n"
                  f"# {title}\n\n[Planning](planning.md)\n\n" + marker("table", "plan.order") + "\n" + table + "\n" + SEPARATOR + "\n")
        rows, suffix, metadata = [], "", {}
    unknown = {row.story for row in rows} - statuses.keys()
    if unknown:
        raise ValueError(f"Plan stories absent from registry: {', '.join(sorted(unknown))}; check the sources")
    if proposal is not None:
        existing = {row.story: row for row in rows}
        rows = []
        for i, item in enumerate(proposal, 1):
            if not isinstance(item, dict) or set(item) != {"story", "next_delivery", "conditions"}:
                raise ValueError("Each proposal entry requires exactly story, next_delivery, conditions")
            if any(not isinstance(value, str) or not value.strip() or "\n" in value or "\r" in value or re.search(r"(?<!\\)\|", value) for value in item.values()):
                raise ValueError("Empty or multiline proposal fields; escape pipes with \\| in cells")
            code = item["story"]
            if code not in expected:
                raise ValueError(f"Proposed story is not open in registry: {code}")
            if code in existing:
                row = existing[code].with_cell(3, item["next_delivery"]).with_cell(4, item["conditions"])
            else:
                row = Row(tuple(f" {value} " for value in (str(i), code, statuses[code], item["next_delivery"], item["conditions"])))
            rows.append(row)
    rows = [row for row in rows if statuses[row.story] not in {"[x]", "[a]"}]
    for index, row in enumerate(rows):
        rows[index] = row.with_cell(0, str(index + 1)).with_cell(2, sync_state(row.cells[2], statuses[row.story]))
    candidate = prefix + "".join(row.render() + "\n" for row in rows) + suffix
    warnings = validate(candidate, planning, docs, project_code, metadata_required=False)
    if candidate != original or not all(metadata.get(key) for key in ("updated", "updated_by")):
        candidate = stamp(candidate, updated_by)
    return candidate, warnings


def apply_changes(changes: dict[Path, tuple[str | None, str]], *, dry_run: bool = False, check: bool = False) -> bool:
    changed = {path: pair for path, pair in changes.items() if pair[0] != pair[1]}
    for path, (old, new) in changed.items():
        if dry_run or check:
            print("".join(difflib.unified_diff((old or "").splitlines(True), new.splitlines(True), fromfile=str(path), tofile=str(path))), end="")
    if dry_run or check:
        return bool(changed)
    # Validate concurrent modifications and stage all writes before replacing any file.
    staged = []
    try:
        for path, (old, new) in changed.items():
            current = path.read_text(encoding="utf-8") if path.exists() else None
            if current != old:
                raise ValueError(f"File changed by another process: {path}; reread the sources")
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=path.parent, delete=False) as stream:
                temp = Path(stream.name)
                staged.append((temp, path))
                stream.write(new)
            os.chmod(temp, path.stat().st_mode & 0o777 if path.exists() else 0o644)
        for temp, path in staged:
            os.replace(temp, path)
    finally:
        for temp, _ in staged:
            temp.unlink(missing_ok=True)
    return bool(changed)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_code")
    parser.add_argument("--project-root", default=".")
    parser.add_argument("--docs-root")
    parser.add_argument("--author", default="JumpySpec", help="Author used when creating an execution plan. Default: JumpySpec.")
    parser.add_argument("--updated-by", help="Real identity of latest update; required for changes")
    parser.add_argument("--mode", choices=("create", "sync", "validate", "show"), default="sync")
    parser.add_argument("--proposal", type=Path, help="Complete JSON array in PO order; see execution-plan-reference.md")
    parser.add_argument("--from-plan", type=Path, help="Import existing plan into the canonical location, rebasing links and preserving order/creation metadata")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--dry-run", action="store_true", help="Preview without writing")
    modes.add_argument("--check", action="store_true", help="Check without writing; exit 1 if changes are required")
    add_language_argument(parser)
    return parser.parse_args()


def main() -> int:
    if sys.version_info < (3, 12):
        print("error: Python 3.12 or newer is required", file=sys.stderr)
        return 1
    args = parse_args()
    try:
        if not PROJECT_CODE_RE.fullmatch(args.project_code):
            raise ValueError("Invalid project code")
        docs = resolve_project_docs_dir(args.project_code, args.project_root, args.docs_root)
        path, planning_path = docs / "execution_plan.md", docs / "planning.md"
        planning = planning_path.read_text(encoding="utf-8")
        original = path.read_text(encoding="utf-8") if path.exists() else None
        if args.from_plan and (args.mode != "create" or args.proposal):
            raise ValueError("--from-plan requires --mode create and cannot be combined with --proposal")
        if args.mode in {"validate", "show"}:
            if args.proposal:
                raise ValueError("--proposal is not allowed for validate/show")
            if original is None:
                raise ValueError("No plan exists; request creation with a justified proposal")
            warnings = validate(original, planning, docs, args.project_code)
            if ensure_backlink(planning) != planning:
                raise ValueError("Missing plan backlink in registry; run sync")
            if args.mode == "show":
                print(original, end="")
            else:
                print(f"valid {path}")
        else:
            if args.mode == "create" and original is not None:
                raise ValueError("Plan already exists; use sync and preserve order")
            if args.mode == "sync" and original is None:
                raise ValueError("No plan exists; use create only on request")
            proposal = json.loads(args.proposal.read_text(encoding="utf-8")) if args.proposal else None
            if proposal is not None and not isinstance(proposal, list):
                raise ValueError("The proposal must be a JSON array")
            imported = import_plan(args.from_plan, docs) if args.from_plan else original
            candidate, warnings = build_plan(docs, args.project_code, planning, imported, args.author, args.updated_by, proposal, language=args.language)
            if args.from_plan:
                candidate = stamp(candidate, args.updated_by)
            changed = apply_changes({path: (original, candidate), planning_path: (planning, ensure_backlink(planning))}, dry_run=args.dry_run, check=args.check)
            for warning in warnings:
                print(f"warning: {warning}", file=sys.stderr)
            print(f"{'changes required' if changed and args.check else 'preview' if args.dry_run else 'updated' if changed else 'unchanged'} {path}")
            return 1 if args.check and changed else 0
        for warning in warnings:
            print(f"warning: {warning}", file=sys.stderr)
        return 0
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
