"""Canonical document contract. Package copies are maintained by sync_document_contract.py.

Semantic IDs are authoritative. Localized labels belong to presentation data and
are only written, never read: documents are read through their markers. A
document without the schema declaration is not managed and is not read.
"""
from __future__ import annotations

from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
import re
from typing import NamedTuple

SCHEMA = "jumpyspec.document/v1"


class AmbiguousIdentifier(ValueError):
    """Multiple structures claim the same identifier."""


def _assets(owner: str) -> Path:
    """Resolve resources for helpers in scripts/ or scripts/common/."""
    folder = Path(owner).resolve().parent
    scripts = folder.parent if folder.name == "common" else folder
    return scripts.parent / "assets"


@lru_cache(maxsize=1)
def contract() -> dict:
    return json.loads((_assets(__file__) / "document_contract.json").read_text(encoding="utf-8"))


def label(kind: str, key: str) -> str:
    """The single label of a contract key, in the contract's labels_language (English)."""
    return contract()[kind][key]


def message(key: str) -> str:
    return label("messages", key)


def enum_labels(group: str) -> dict[str, str]:
    """Labels of an enumeration: states are part of the convention, written in one language."""
    return dict(contract()["enums"][group])


def enum_choices(group: str, keys=None) -> tuple[str, ...]:
    """Accepted command values: the stable keys only."""
    return tuple(key for key in contract()["enums"][group] if keys is None or key in keys)


def enum_key(group: str, value: str) -> str:
    if value not in contract()["enums"][group]:
        raise ValueError(f"Unrecognized {group}: {value}")
    return value


STABLE_VALUE = re.compile(r"\[([a-z][a-z_]*)\](?:[ \t]+-[ \t]+(.*))?$")


def stable_value(group: str, key: str, detail: str = "") -> str:
    """Write an enumeration value as '[key] - label': readers use the key, people read the label."""
    return f"[{key}] - {enum_labels(group)[key]}" + (f" {detail}" if detail else "")


def stable_key(group: str, value: str) -> tuple[str, str]:
    """Read '[key] - label ...' by its key alone: (key, text after the key)."""
    found = STABLE_VALUE.match(value.strip())
    if found is None or found[1] not in contract()["enums"][group]:
        raise ValueError(f"Unknown {group} value: {value}")
    return found[1], (found[2] or "").strip()


def severity(value: str | None, *, default: str = "medium") -> str:
    """Stable severity value from its key, e.g. '[high] - High'."""
    return stable_value("severity", enum_key("severity", value or default))


def mask_code(text: str) -> str:
    """Keep offsets/newlines, but never interpret code samples as document structure."""
    result, fence = [], None
    for line in text.splitlines(keepends=True):
        match = re.match(r"^[ \t]{0,3}(`{3,}|~{3,})", line)
        if fence is not None:
            result.append(re.sub(r"[^\r\n]", " ", line))
            if match and match[1][0] == fence[0] and len(match[1]) >= len(fence):
                fence = None
        elif match:
            fence = match[1]
            result.append(re.sub(r"[^\r\n]", " ", line))
        else:
            result.append(line)
    return "".join(result)


UNMANAGED = f"Document not managed by JumpySpec: its header does not declare document-schema: {SCHEMA}"


def schema(text: str) -> str | None:
    header = re.match(r"\A<!--\r?\n(.*?)\r?\n-->", text, re.S)
    values = re.findall(r"(?m)^document-schema:[ \t]*(\S+)[ \t]*\r?$", header[1]) if header else []
    if len(values) > 1 or values and values[0] != SCHEMA:
        raise ValueError("Unsupported or ambiguous document-schema; document left unchanged")
    return values[0] if values else None


def require_schema(text: str) -> None:
    """Structure is read only from v1 documents: anything else is reported as not managed."""
    if schema(text) is None:
        raise ValueError(UNMANAGED)


def metadata(text: str, key: str) -> str | None:
    """Value of a contract metadata entry (for example story.title) in the header comment."""
    header = re.match(r"\A<!--\r?\n(.*?)\r?\n-->", text, re.S)
    name = re.escape(contract()["metadata"][key]["key"])
    values = re.findall(rf"(?m)^{name}:[ \t]*(.*?)[ \t]*\r?$", header[1]) if header else []
    if len(values) > 1:
        raise ValueError(f"Ambiguous metadata: {key}")
    return values[0] or None if values else None


def title_length_warning(title: str) -> str | None:
    """Why a story title is too long for cards and planning rows, or None when it is within the maximum."""
    limits = contract()["metadata"]["story.title"]
    length = len(title.strip())
    if length <= limits["max_length"]:
        return None
    return (f"{length} characters, over the maximum of {limits['max_length']}; "
            f"aim for {limits['recommended_length']} or fewer")


def marker(kind: str, key: str) -> str:
    payload = key
    if kind == "table":
        payload += " " + ",".join(table_definition(key)["columns"])
    return f"<!-- jumpyspec:{kind} {payload} -->"


def _tagged(text: str, kind: str, key: str, pattern: str):
    masked = mask_code(text)
    tags = list(re.finditer(rf"(?m)^<!-- jumpyspec:{kind} {re.escape(key)}(?=[ \t>]|$)[^\r\n]*\r?$", masked))
    if len(tags) > 1:
        raise AmbiguousIdentifier(f"Duplicate semantic identifier: {kind} {key}")
    if not tags:
        return None
    tag = tags[0]
    if masked[tag.start():tag.end()].strip() != marker(kind, key):
        raise ValueError(f"Invalid semantic identifier or columns: {kind} {key}")
    rest = re.match(r"\r?\n(?:[ \t]*\r?\n)*", masked[tag.end():])
    offset = tag.end() + (rest.end() if rest else 0)
    match = re.compile(pattern, re.M).match(masked, offset)
    if match is None:
        raise ValueError(f"Semantic identifier does not identify a valid {kind}: {key}")
    return match


def headings(text: str, key: str, level: int = 2) -> list[re.Match]:
    require_schema(text)
    tagged = _tagged(text, "section", key, rf"^{'#' * level} [^\r\n]+\r?$")
    return [] if tagged is None else [tagged]


def section(text: str, key: str) -> re.Match | None:
    found = headings(text, key)
    if len(found) > 1:
        raise AmbiguousIdentifier(f"Ambiguous section: {key}")
    if not found:
        return None
    next_heading = re.compile(r"(?m)^## ").search(mask_code(text), found[0].end())
    end = next_heading.start() if next_heading else len(text)
    return re.compile(r"(?s)## [^\n]*\n(?P<body>.*)").match(text, found[0].start(), end)


def _entry_starts(text: str, key: str) -> dict[str, int]:
    """Map unique codes to absolute offsets of their content in the original document."""
    found = section(text, key)
    if found is None:
        return {}
    prefix = re.escape(contract()["entries"][key]["prefix"])
    starts = {}
    duplicates = set()
    for match in re.finditer(rf"(?m)^- \*\*({prefix}\d{{2,}})\*\*[ \t]*", mask_code(found.group("body"))):
        if match[1] in starts:
            duplicates.add(match[1])
        starts[match[1]] = found.start("body") + match.end()
    if duplicates:
        raise AmbiguousIdentifier(f"Duplicate entry identifiers in {key}: {', '.join(sorted(duplicates))}")
    return starts


def entries(text: str, key: str) -> list[str]:
    """All identified codes in document order, including retired overview entries."""
    return list(_entry_starts(text, key))


def _entry_body(text: str, start: int, key: str, *, stop_at_fence: bool = False) -> str:
    """Keep Markdown indentation on continuation lines and normalize line endings."""
    boundary = r"[ \t]*\r?$|- |#|<!--"
    if stop_at_fence or key in contract()["overview"]["sections"].values():
        boundary += r"|[ \t]{0,3}(?:`{3,}|~{3,})"
    end = re.compile(rf"(?m)^(?:{boundary})").search(text, start)
    body = text[start:end.start() if end else len(text)]
    return body.rstrip("\r\n").replace("\r\n", "\n")


def entry(text: str, key: str, code: str) -> str | None:
    """Text of one identified entry after its code, continuation lines included."""
    start = _entry_starts(text, key).get(code)
    if start is None:
        return None
    return "\n".join(line.strip() for line in _entry_body(text, start, key).splitlines()).strip()


class OverviewEntry(NamedTuple):
    code: str
    state: str
    decision: str | None
    text: str
    start: int  # Offset before any retirement prefix in the original document.


def overview_entries(text: str, key: str) -> list[OverviewEntry]:
    """Read R, C or AC entries. Only a separate leading [retired] token has meaning."""
    overview = contract()["overview"]
    if key not in overview["sections"].values():
        raise ValueError(f"Not an overview entry section: {key}")
    token = re.compile(re.escape(overview["retired"]) + r"(?=[ \t\n]|$)[ \t]*")
    separator = re.compile(r"-(?=[ \t\n]|$)[ \t]*(?:\((D\d{2,})\)(?=[ \t\n]|$)[ \t]*)?")
    result = []
    for code, start in _entry_starts(text, key).items():
        body = _entry_body(text, start, key)
        marker = token.match(body)
        if marker is None:
            result.append(OverviewEntry(code, "active", None, body, start))
            continue
        detail = separator.match(body, marker.end())
        offset = detail.end() if detail else marker.end()
        result.append(OverviewEntry(code, "retired", detail[1] if detail else None, body[offset:], start))
    return result


def active_entries(text: str, key: str) -> list[str]:
    """Overview codes applicable to new tasks and coverage checks."""
    return [item.code for item in overview_entries(text, key) if item.state == "active"]


def open_point_parts(value: str) -> tuple[str, str | None, str]:
    """Split an open point into the state key, optional reference and remaining prose."""
    found = re.match(r"\[([a-z][a-z_]*)\](?:[ \t]+-[ \t]+(?:\(([^)]*)\))?)?", value)
    if found is None:
        raise ValueError(f"Open point without a state: {value}")
    if found[1] not in contract()["enums"]["open_point.state"]:
        raise ValueError(f"Unknown open point state: {found[1]}")
    reference = found[2].strip() if found[2] is not None else None
    if reference is not None and (found[1] != "resolved" or not re.fullmatch(r"D\d{2,}|F\d{2,}T\d{2,}", reference)):
        raise ValueError(f"Invalid open point reference: {value}")
    return found[1], reference, value[found.end():].lstrip(" \t")


def open_point_state(value: str) -> tuple[str, str | None]:
    """Read the state that opens an open-point entry, '[resolved] - (D07) ...': (state key, reference)."""
    state, reference, _ = open_point_parts(value)
    return state, reference


def open_point_bodies(text: str) -> dict[str, str]:
    """Keep Markdown continuations and the structured prefix, excluding adjacent examples."""
    key = "story.open_points"
    return {code: _entry_body(text, start, key, stop_at_fence=True)
            for code, start in _entry_starts(text, key).items()}


TASK_TABLE = re.compile(r"(?m)^<!-- jumpyspec:table (story\.tasks\.F\d{2})(?=[ \t])[^\r\n]*\r?$")


def row_cells(line: str) -> list[str] | None:
    """Cells of a Markdown table row; an escaped pipe stays inside its cell."""
    stripped = line.strip()
    if not (stripped.startswith("|") and stripped.endswith("|") and len(stripped) > 1):
        return None
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", stripped[1:-1])]


def tasks(text: str) -> list[dict]:
    """Tasks of a tasklist, read only from the marked task tables, in document order.

    The structure is validated: a valid marker, the header and separator rows, one cell per column,
    a state from task.state and a task code that is not empty and appears once. Codes, descriptions
    and visible labels are free text. Each task: phase, code, state, dependencies, commits and line
    (0-based). Raises ValueError when the structure is invalid.
    """
    require_schema(text)
    lines = text.splitlines()
    states = set(contract()["enums"]["task.state"])
    found: list[dict] = []
    keys = TASK_TABLE.findall(mask_code(text))
    width = len(table_definition("story.tasks")["columns"])
    for key in dict.fromkeys(keys):
        start = table_indices(text, key)[0]
        separator = row_cells(lines[start + 1]) if start + 1 < len(lines) else None
        if separator is None or len(separator) != width or not all(
                re.fullmatch(r":?-+:?", cell) for cell in separator):
            raise ValueError(f"Invalid table separator for {key}")
        for index in range(start + 2, len(lines)):
            cells = row_cells(lines[index])
            if cells is None:
                break
            if len(cells) != width:
                raise ValueError(f"Invalid column count in {key} at line {index + 1}")
            state, code, _, dependencies, commits = cells
            if state not in states:
                raise ValueError(f"Unknown task state {state!r} in {key} at line {index + 1}")
            if not code:
                raise ValueError(f"Task without a code in {key} at line {index + 1}")
            found.append({"phase": key.rsplit(".", 1)[1], "code": code, "state": state,
                          "dependencies": dependencies, "commits": commits, "line": index})
    codes = [task["code"] for task in found]
    duplicates = sorted({code for code in codes if codes.count(code) > 1})
    if duplicates:
        raise ValueError(f"Duplicate task codes: {', '.join(duplicates)}")
    return found


def phase_state(states: list[str]) -> tuple[str | None, bool]:
    """Aggregate the task states of one phase: (todo | in_progress | resolved | None, delivered).

    Resolved means every task is done, moved or cancelled; delivered means every task is done,
    because moved or cancelled tasks do not prove that the capability exists.
    """
    known = set(contract()["enums"]["task.state"])
    unknown = sorted(set(states) - known)
    if unknown:
        raise ValueError(f"Unknown task states: {', '.join(unknown)}")
    if not states:
        return None, False
    delivered = all(state == "[x]" for state in states)
    if all(state in {"[x]", "[>]", "[-]"} for state in states):
        return "resolved", delivered
    if any(state != "[ ]" for state in states):
        return "in_progress", False
    return "todo", False


def record_headings(text: str, kind: str = "decision") -> dict[str, str]:
    """Map marked record IDs to their display headings, independently of label language."""
    prefix = re.escape(contract()["records"][kind]["prefix"])
    found = re.findall(rf"(?m)^<!-- jumpyspec:entry {re.escape(kind)}\.({prefix}\d{{2,}}) -->[ \t]*\r?$", mask_code(text))
    duplicates = sorted({value for value in found if found.count(value) > 1})
    if duplicates:
        raise AmbiguousIdentifier(f"Duplicate record identifiers: {', '.join(f'{kind}.{d}' for d in duplicates)}")
    return {record: _tagged(text, "entry", f"{kind}.{record}", r"^## ([^\r\n]+)\r?$")[1]
            for record in found}


def records(text: str, kind: str = "decision") -> list[str]:
    """IDs of the marked records (for example D01) in document order."""
    return list(record_headings(text, kind))


def _record_block(text: str, record: str, kind: str) -> tuple[int, int] | None:
    heading = _tagged(text, "entry", f"{kind}.{record}", r"^## [^\r\n]+\r?$")
    if heading is None:
        return None
    # A timestamp immediately before an entry belongs to that next record.
    following = re.compile(
        r"(?m)^(?:## |(?:<!-- \d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2} -->[ \t]*\r?\n)?<!-- jumpyspec:entry )"
    ).search(mask_code(text), heading.end())
    return heading.end(), following.start() if following else len(text)


def record_section(text: str, record: str, part: str, kind: str = "decision") -> str | None:
    """Body of a marked subsection (context, choice, impact) of one record."""
    block = _record_block(text, record, kind)
    tagged = _tagged(text, "section", f"{kind}.{record}.{part}", r"^### [^\r\n]+\r?$")
    if block is None or tagged is None or not block[0] <= tagged.start() < block[1]:
        return None
    following = re.compile(r"(?m)^(?:### |<!-- jumpyspec:)").search(mask_code(text), tagged.end(), block[1])
    return text[tagged.end():following.start() if following else block[1]].strip()


def record_field(text: str, record: str, name: str, kind: str = "decision") -> str | None:
    """Value of a marked field (state, decided_by) of one record."""
    block = _record_block(text, record, kind)
    tagged = _tagged(text, "field", f"{kind}.{record}.{name}", r"^- \*\*[^*\r\n]+\*\*:[ \t]*([^\r\n]*?)[ \t]*\r?$")
    if block is None or tagged is None or not block[0] <= tagged.start() < block[1]:
        return None
    return tagged[1]


def decision_state(value: str) -> tuple[str, str | None]:
    """Read a decision state, '[superseded] - Superseded by D34': (state key, superseding decision ID)."""
    key, rest = stable_key("decision.state", value)
    if key != "superseded":
        return key, None
    successor = re.search(r"(?<![\w-])(D\d{2,})(?![\w-])", rest)
    if successor is None:
        raise ValueError(f"Superseded decision state without a decision ID: {value}")
    return key, successor[1]


def table_definition(key: str) -> dict:
    # Tasklists contain one table per phase; the phase code identifies each instance.
    base = "story.tasks" if re.fullmatch(r"story\.tasks\.F\d{2}", key) else key
    return contract()["tables"][base]


def table_header(key: str) -> str:
    return "| " + " | ".join(table_definition(key)["labels"]) + " |"


def before_table(prefix: str, addition: str, key: str) -> str:
    """Keep the semantic marker attached to its table when inserting preceding prose."""
    tag = marker("table", key)
    index = prefix.rfind(tag)
    if index >= 0:
        return prefix[:index] + addition + prefix[index:]
    return prefix + addition


def table_indices(text: str, key: str) -> list[int]:
    require_schema(text)
    tagged = _tagged(text, "table", key, r"^\|[^\r\n]+\|[ \t]*\r?$")
    if tagged is None:
        return []
    cells = [c.strip() for c in tagged[0].strip().strip("|").split("|")]
    if len(cells) != len(table_definition(key)["columns"]) or any(not c for c in cells):
        raise ValueError(f"Invalid column count for {key}")
    return [text[:tagged.start()].count("\n")]


def debt_options(text: str) -> tuple[list[dict[str, str]], list[str]]:
    """Return valid rows and row ID warnings from the optional marked options table."""
    require_schema(text)
    key = "debt.options"
    tagged = _tagged(text, "table", key, r"^\|[^\r\n]*\|[ \t]*\r?$")
    if tagged is None:
        return [], []

    definition = table_definition(key)
    options = section(text, definition["section"])
    if options is None or not options.start("body") <= tagged.start() < options.end("body"):
        raise ValueError(f"Table {key} must be inside the {definition['section']} section")
    preceding = mask_code(text[options.start("body"):tagged.start()])
    if re.search(r"(?m)^(?:# |<!-- jumpyspec:section )", preceding):
        raise ValueError(f"Table {key} must be inside the {definition['section']} section")

    columns = definition["columns"]
    width = len(columns)
    row_id = definition["row_id"]
    lines = text[tagged.start():options.end("body")].splitlines()
    start = text.count("\n", 0, tagged.start()) + 1
    header = row_cells(lines[0])
    if header is None or len(header) != width or not all(header):
        raise ValueError(f"Invalid table header for {key} at line {start}: expected {width} non-empty labels")
    separator = row_cells(lines[1]) if len(lines) > 1 else None
    if separator is None or len(separator) != width or not all(re.fullmatch(r":?-+:?", cell) for cell in separator):
        raise ValueError(f"Invalid table separator for {key} at line {start + 1}: expected {width} delimiter cells")

    candidates = []
    for index, line in enumerate(lines[2:], start + 2):
        if not re.search(r"(?<!\\)\|", line):
            break
        cells = row_cells(line)
        if cells is None or len(cells) != width:
            raise ValueError(f"Invalid row in {key} at line {index}: expected {width} cells with outer pipes")
        candidates.append((index, dict(zip(columns, cells))))

    id_column = row_id["column"]
    counts = Counter(row[id_column] for _, row in candidates)
    rows = []
    warnings = []
    for index, row in candidates:
        code = row[id_column]
        if not re.fullmatch(row_id["pattern"], code):
            warnings.append(f"Invalid option ID {code!r} in {key} at line {index}: "
                            "expected a positive decimal integer without leading zeros")
        elif counts[code] > 1:
            warnings.append(f"Duplicate option ID {code!r} in {key} at line {index}")
        else:
            rows.append(row)
    return rows, warnings


STATE_VALUE = r"[ \t]*`?(\[[ ~!>x\-a]\])`?([^\r\n]*)\r?$"


def state_fields(text: str) -> list[re.Match]:
    require_schema(text)
    tagged = _tagged(text, "field", "issue.state", r"^- \*\*[^*\r\n]+\*\*:" + STATE_VALUE)
    return [] if tagged is None else [tagged]


def field_prefix(line: str) -> str:
    return re.match(r"^- \*\*[^*]+\*\*:", line)[0]


def historicize_correction(text: str) -> str:
    """Mark the current correction note as history; the note is found by its marker, never by its words."""
    tag = "<!-- jumpyspec:note issue.correction -->"
    tagged = re.compile(r"(?m)^- ([^\r\n]+?):([^\r\n]*?) " + re.escape(tag) + r"[ \t]*\r?$")
    return tagged.sub(lambda m: "- " + m[1] + message("issue.historical") + ":" + m[2]
                      + " <!-- jumpyspec:note issue.correction.history -->" + ("\r" if m[0].endswith("\r") else ""), text)


PLAN_OPERATIONS = ("requires", "coordinates", "resume", "delivery")


def typed_references(text: str, *, delivery: bool = False) -> list[tuple[str, str]]:
    """Plan operations written with their stable tokens, for example requires(APP-003.F01)."""
    pattern = r"\b(" + "|".join(PLAN_OPERATIONS) + r")\(([^)]+)\)"
    return [(kind, ref) for kind, ref in re.findall(pattern, text) if (kind == "delivery") == delivery]


LANGUAGE_CODE = re.compile(r"[a-z]{2}")


def language_code(value: str) -> str:
    """An ISO 639-1 code: two lowercase letters, for example en, it, de."""
    if not LANGUAGE_CODE.fullmatch(value):
        raise ValueError(f"Invalid language code {value!r}: use an ISO 639-1 code of two lowercase letters, such as en or it")
    return value


def detect_language(text: str) -> str | None:
    """Language of the document text, declared in the header; labels never establish it."""
    schema(text)
    header = re.match(r"\A<!--\r?\n(.*?)\r?\n-->", text, re.S)
    matches = re.findall(r"(?m)^language:[ \t]*(\S+)[ \t]*\r?$", header[1]) if header else []
    if len(matches) > 1:
        raise ValueError("Conflicting language metadata")
    return language_code(matches[0]) if matches else None


def select_language(explicit: str | None, texts=(), project_docs: Path | None = None) -> str:
    """Language written in a new header: the explicit one, else the one already used, else en.

    Templates exist in English only; the language only tells agents and readers which language the
    prose is written in, so differing languages across a project are not an error.
    """
    if explicit is not None:
        return language_code(explicit)
    for text in texts:
        if (language := detect_language(text)):
            return language
    if project_docs and project_docs.exists():
        paths = [project_docs / "planning.md", *sorted(project_docs.glob("*/00_overview.md"))]
        for path in paths:
            if path.is_file() and (language := detect_language(path.read_text(encoding="utf-8"))):
                return language
    return "en"


def _language_option(value: str) -> str:
    import argparse
    try:
        return language_code(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from None


def add_language_argument(parser) -> None:
    parser.add_argument("--language", type=_language_option,
                        help="ISO 639-1 code (two lowercase letters) of the document text, written in the header; "
                             "default: the language of the existing project documents, else en")


class TemplateCatalog:
    def __init__(self, owner: str):
        self.path = _assets(owner) / "templates.json"

    @lru_cache(maxsize=1)
    def catalog(self) -> dict:
        return json.loads(self.path.read_text(encoding="utf-8"))

    def render(self, key: str, **values: object) -> str:
        return self.catalog()[key].format_map(values)
