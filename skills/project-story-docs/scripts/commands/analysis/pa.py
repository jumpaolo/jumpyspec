"""Read open questions and their explicit resolution references."""
from common.document_contract import enum_choices, open_point_bodies, open_point_parts, section
from common.read import NotFound, identifier, operations


def register(actions):
    single, _ = operations(actions, "01_analysis.md", get, list_items, enum_choices("open_point.state"))
    single.add_argument("code", type=identifier(r"PA[0-9]{2,}"), help="Open point code, for example PA03")


def item(code, body):
    state, reference, text = open_point_parts(body)
    if not text.strip():
        raise ValueError(f"Missing open point text: {code}")
    result = {"code": code, "state": state, "text": text}
    if reference:
        result["reference"] = reference
    return result


def get(text, args):
    """Read one open point by code, including its state and any resolution reference."""
    body = open_point_bodies(text).get(args.code)
    if body is None:
        raise NotFound(f"Unknown open point: {args.code}")
    return [item(args.code, body)]


def list_items(text, args):
    """List identified open points in document order, optionally filtered by state."""
    if section(text, "story.open_points") is None:
        raise ValueError("Missing marked section: story.open_points")
    items = [item(code, body) for code, body in open_point_bodies(text).items()]
    return [entry for entry in items if not args.state or entry["state"] == args.state]
