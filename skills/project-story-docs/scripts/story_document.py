"""Shared input and target checks for incremental story edits."""
from document_contract import mask_code, require_schema


def check_header(text: str, story: str, document: str) -> None:
    require_schema(text)
    header = text.split("-->", 1)[0].splitlines()
    for key, expected in (("story", story), ("file", document)):
        values = [line.partition(":")[2].strip() for line in header if line.startswith(key + ":")]
        if values != [expected]:
            raise ValueError(f"Expected {key}: {expected} in the document header")


def unique_fields(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate input field: {key}")
        result[key] = value
    return result


def visible_markdown(text: str, source: str) -> str:
    # A probe after the last line must remain visible for the next marker.
    visible = mask_code(text + "\nEND")
    if not visible.endswith("\nEND"):
        raise ValueError(f"Unclosed code fence in {source}")
    return visible[:-4]
