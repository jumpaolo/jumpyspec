"""Keep text I/O independent of the platform locale and line-ending defaults."""
from __future__ import annotations

import ast
from pathlib import Path
import unittest


REPOSITORY = Path(__file__).parents[2]
TEXT_CALLS = {"open", "read_text", "write_text", "NamedTemporaryFile"}


def calls(root: Path):
    for path in sorted(root.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call):
                func = node.func
                name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", None)
                if name in TEXT_CALLS:
                    yield path, node, name


def constant(node: ast.Call, keyword: str, position: int | None = None) -> object:
    for item in node.keywords:
        if item.arg == keyword and isinstance(item.value, ast.Constant):
            return item.value.value
    if position is not None and len(node.args) > position and isinstance(node.args[position], ast.Constant):
        return node.args[position].value
    return None


def mode(node: ast.Call, name: str) -> str:
    if name == "write_text":
        return "w"
    if name == "read_text":
        return "r"
    if name == "NamedTemporaryFile":
        return str(constant(node, "mode", 0) or "w+b")
    # Path.open(mode) takes the mode first; the builtin open(file, mode) second.
    position = 0 if isinstance(node.func, ast.Attribute) else 1
    return str(constant(node, "mode", position) or "r")


class PortabilityTest(unittest.TestCase):
    def test_text_io_declares_utf8(self) -> None:
        for root in ("skills", "scripts", "tests"):
            for path, node, name in calls(REPOSITORY / root):
                if "b" in mode(node, name):
                    continue
                with self.subTest(location=f"{path.relative_to(REPOSITORY)}:{node.lineno}"):
                    # utf-8-sig also reads files that an editor saved with a byte order mark.
                    self.assertIn(constant(node, "encoding"), ("utf-8", "utf-8-sig"),
                                  "the Windows locale encoding is not UTF-8 before Python 3.15")

    def test_distributed_writers_use_lf(self) -> None:
        for root in ("skills", "scripts"):
            for path, node, name in calls(REPOSITORY / root):
                text_mode = mode(node, name)
                if "b" in text_mode or not set(text_mode) & set("wax+"):
                    continue
                with self.subTest(location=f"{path.relative_to(REPOSITORY)}:{node.lineno}"):
                    self.assertIn(constant(node, "newline"), ("\n", ""),
                                  "Windows would otherwise write CRLF into project documents")


if __name__ == "__main__":
    unittest.main()
