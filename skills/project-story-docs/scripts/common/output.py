"""Output conventions for read operations. Existing writers keep their messages."""
from __future__ import annotations

from enum import IntEnum
import json


class ReadStatus(IntEnum):
    OK = 0
    ERROR = 1
    USAGE = 2
    NOT_FOUND = 3
    AMBIGUOUS = 4
    UNMANAGED = 5


def render_read(story: str, source: str, items: list[dict[str, str]], *, output_format: str) -> str:
    """Format selected fields in document order. An empty selection is a valid list."""
    if output_format == "json":
        return json.dumps({"story": story, "source": source, "items": items}, ensure_ascii=False) + "\n"
    if output_format != "markdown":
        raise ValueError(f"Unknown output format: {output_format}")
    blocks = [f"# {story} · `{source}`"]
    for item in items:
        blocks.append("\n\n".join(f"**{key}**\n\n{value}" for key, value in item.items()))
    if not items:
        blocks.append("No matching entries.")
    return "\n\n---\n\n".join(blocks) + "\n"
