"""Shared input and target checks for incremental story edits."""
import re

from .document_contract import mask_code, require_schema


PROJECT_CODE_RE = re.compile(r"^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*$")
# TD-NNNN and ISS-NNNN are debt and issue codes, never story codes.
STORY_CODE_RE = re.compile(r"^(?!(?:TD|ISS)-[0-9]{4}(?![\w-]))([A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*)-([0-9]{3,4})$")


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


def check_header(text: str, story: str, document: str) -> None:
    require_schema(text)
    header = text.split("-->", 1)[0].splitlines()
    for key, expected in (("story", story), ("file", document)):
        values = [line.partition(":")[2].strip() for line in header if line.startswith(key + ":")]
        if values != [expected]:
            raise ValueError(f"Expected {key}: {expected} in the document header")


def visible_markdown(text: str, source: str) -> str:
    # A probe after the last line must remain visible for the next marker.
    visible = mask_code(text + "\nEND")
    if not visible.endswith("\nEND"):
        raise ValueError(f"Unclosed code fence in {source}")
    return visible[:-4]
