"""Select marked overview sections and entries without rewriting the source."""
import re

from common.document_contract import mask_code, overview_entries, section
from common.overview import DOCUMENT, SECTIONS, prefix
from common.read import NotFound, identifier, operations


MARKED = {"context": "document.context", "objective": "story.objective", **SECTIONS}


def register(actions):
    single, multiple = operations(actions, DOCUMENT, get, list_items, ("active", "retired"))
    target = single.add_mutually_exclusive_group(required=True)
    target.add_argument("code", nargs="?", type=identifier(r"(?:R|C|AC)[0-9]{2,}"), help="R, C or AC code")
    target.add_argument("--section", choices=MARKED, help="Read the whole marked section instead")
    multiple.add_argument("--type", choices=SECTIONS, help="Only include this overview category")


def item(category, entry):
    result = {"code": entry.code, "type": category, "state": entry.state, "text": entry.text}
    if entry.decision:
        result["decision"] = entry.decision
    return result


def get(text, args):
    """Read one overview entry by code or a section by name."""
    if args.section:
        key = MARKED[args.section]
        found = section(text, key)
        if found is None:
            raise NotFound(f"Missing marked section: {key}")
        body = found.group("body")
        # section() ends at the next heading, just after its marker.
        boundary = re.search(r"(?m)^<!-- jumpyspec:section ", mask_code(body))
        if boundary:
            body = body[:boundary.start()]
        return [{"section": args.section, "text": body.strip("\n")}]

    for category, key in SECTIONS.items():
        if args.code.startswith(prefix(key)):
            for entry in overview_entries(text, key):
                if entry.code == args.code:
                    return [item(category, entry)]
    raise NotFound(f"Unknown overview code: {args.code}")


def list_items(text, args):
    """List overview entries in document order, optionally filtered by type and state."""
    selected = []
    for category, key in SECTIONS.items():
        if args.type and category != args.type:
            continue
        if section(text, key) is None:
            raise ValueError(f"Missing marked section: {key}")
        for entry in overview_entries(text, key):
            if not args.state or entry.state == args.state:
                selected.append((entry.start, item(category, entry)))
    return [value for _, value in sorted(selected)]
