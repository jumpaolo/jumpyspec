"""Read marked decisions, preserving the status of superseded choices."""
from common.document_contract import (
    contract, decision_state, enum_choices, record_field, record_headings, record_section,
)
from common.read import NotFound, identifier, operations


DECISION = contract()["records"]["decision"]


def register(actions):
    single, _ = operations(actions, DECISION["document"], get, list_items, enum_choices("decision.state"))
    single.add_argument("code", type=identifier(r"D[0-9]{2,}"), help="Decision code, for example D05")
    part = single.add_mutually_exclusive_group()
    part.add_argument("--section", choices=DECISION["sections"], help="Return only this section with status")
    part.add_argument("--field", choices=DECISION["fields"], help="Return only this field with status")


def identity(text, code):
    value = record_field(text, code, "state")
    if not value:
        raise ValueError(f"Missing decision state: {code}")
    state, successor = decision_state(value)
    result = {"code": code, "state": state}
    if successor:
        result["superseded_by"] = successor
    return result


def get(text, args):
    """Read a decision, a single field or a single section by code."""
    headings = record_headings(text)
    if args.code not in headings:
        raise NotFound(f"Unknown decision: {args.code}")
    result = identity(text, args.code)
    if args.field == "state":
        return [result]
    if args.section or args.field:
        key = args.section or args.field
        read_part = record_section if args.section else record_field
        value = read_part(text, args.code, key)
        if value is None:
            raise NotFound(f"Missing decision element: {args.code}.{key}")
        if not value.strip():
            raise ValueError(f"Empty decision element: {args.code}.{key}")
        result[key] = value
    else:
        result["heading"] = headings[args.code]
        result["decided_by"] = record_field(text, args.code, "decided_by")
        for part in DECISION["sections"]:
            result[part] = record_section(text, args.code, part)
        missing = [key for key, value in result.items() if not value or not value.strip()]
        if missing:
            raise ValueError(f"Incomplete decision {args.code}: missing {', '.join(missing)}")
    return [result]


def list_items(text, args):
    """List decision codes, states, successors and headings without the narrative."""
    results = []
    for code, heading in record_headings(text).items():
        item = identity(text, code)
        if not args.state or item["state"] == args.state:
            results.append({**item, "heading": heading})
    return results
