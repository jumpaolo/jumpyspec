---
name: project-story-docs
description: Create, read, update, or validate project story documentation under _docs, including overview, analysis, tasklist, decisions, optional implementation design, and the initial folder scaffold.
---

# Project Story Docs

Maintain project story documentation under `_docs/`. Use this skill for a new story, changes to its standard documents, or checks of naming, metadata, and structure. Code implementation belongs to `project-story-delivery`.

## Language and execution context

Follow the project's agreed documentation language; an explicit user request takes precedence for its stated scope. If the language is unknown or conflicting, agree it once before creating documents. Preserve existing documents rather than translating them automatically. Keep filenames, identifiers, state markers, and structural fields consistent.

Resolve this skill's absolute directory from its installed location or plugin metadata. Keep it separate from the target project root. Do not assume the skill lives inside the user's repository or change directory into the skill before writing project documents.

New scaffolds use semantic IDs independent of translated labels. Read the [document contract](references/document-contract.md) before changing structural headings, fields, or tables. Preserve IDs and schema metadata. A document whose header does not declare `document-schema: jumpyspec.document/v1` is not managed: the scripts neither read nor change it.

## Quick start

Use `scripts/story_docs.py` as the entry point. Run `--help` at any
level to discover commands and options. For example, use
`story_docs.py overview add --help` to check how to supply entries.

~~~bash
skill_dir="<absolute-directory-of-this-skill>"
project_root="<absolute-target-project-root>"
python3 "$skill_dir/scripts/story_docs.py" scaffold APP-DEMO-001 --project-root "$project_root" --language en --title "Catalogue text search"
python3 "$skill_dir/scripts/story_docs.py" scaffold --next --project-code APP-DEMO --project-root "$project_root" --language en --title "Catalogue export"
~~~

For an area layout (`_docs/<area>/<project-code>/`) pass `--docs-root "<absolute-path>/_docs/<area>"` instead of relying on `--project-root`.

Templates are in English. The header line `language:` records the language of the document text as an ISO 639-1 code (two lowercase letters, such as `en`, `it`, `de`): pass `--language <code>`, or omit it to keep the language of the project's existing documents (English for a new project). Write the prose in that language; keep template headings, field names and state labels in English unless the user asks to translate them, since the markers stay the same either way. Do not translate existing documents automatically.

Pass the story title with `--title`; it is stored as `title` in the overview header. Keep it within 60 characters and go up to 80 only when needed: it is the short description shown in cards and in the planning. Beyond 80 characters the script warns and still creates the story; propose a shorter title to the product owner. Use `--author "<author>"` for an explicitly provided attribution or a known public agent name. Omit it to use `JumpySpec`. Never infer the author from Git configuration or use a personal email address. Add `--with-design` only when implementation complexity warrants `04_design.md`. The script validates codes, creates missing standard files, and preserves existing files unless explicitly requested otherwise with `--force`.

## Workflow

1. Establish the codes. If the user names no project, list the existing projects under `_docs` (area folders included) and ask; for a new project ask for its code. Explain the rule to the user in plain words with examples, not as a regular expression: uppercase letters and digits, starting with a letter, in one or more segments separated by hyphens, for example `APP`, `SHOP-WEB` or `MYPREFIX-BILLING2`; do not impose a naming convention. The pattern `^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*$` is for validation only. If no story number is given, use `--next --project-code <code>` instead of choosing one. A given story code must match `^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*-[0-9]{3,4}$` and start with the project code.
2. Use the local `scaffold` command when the document structure is missing.
3. Follow `references/story-docs-reference.md` when writing or updating the documents.
4. If the overview has insufficient context, ask the product owner for clarification before producing the analysis. Do not invent requirements. Write context and objective in the marked sections. Use the overview commands below for requirements, constraints and acceptance criteria. In the analysis, keep assumptions apart from open questions and identify each open question with its code and state (`PA01`, `[open]`); update its state when a decision or a task resolves it.
5. Before finalizing the tasklist, assess whether implementation complexity needs a design. Create a focused or complete design when useful, then align tasks with it. Do not add a design just to leave empty sections or duplicate the analysis.
6. Generate the tasklist only after the overview and analysis are sufficient and, where needed, design decisions clarify complex implementation details.
7. Record only actual choices. Present alternatives with your recommendation and ask the product owner. After the answer, use `decided_by` set to `PO`. Use your agent name only for a choice explicitly delegated to you. For each new decision, [prepare one UTF-8 JSON object](references/story-docs-reference.md#adding-a-decision) and run `story_docs.py decision add` as shown below. Use the returned code in the design. When a decision replaces another, update the earlier state separately after the append succeeds.
8. Use `project-story-planning`, when available and needed, to synchronize the project registry after story creation or updates.
9. Obtain explicit approval before adding operational content to the story README.

## Reading existing stories

For a focused question, use `get` with the story and item codes. Use
`list` with filters to discover relevant codes. Follow a PA's explicit
resolution reference and check whether a decision has been superseded.

~~~bash
python3 "$skill_dir/scripts/story_docs.py" overview list APP-DEMO-001 --type requirements --state active --project-root "$project_root"
python3 "$skill_dir/scripts/story_docs.py" overview get APP-DEMO-001 R03 --project-root "$project_root"
python3 "$skill_dir/scripts/story_docs.py" analysis pa get APP-DEMO-001 PA03 --project-root "$project_root"
python3 "$skill_dir/scripts/story_docs.py" decision get APP-DEMO-001 D05 --section choice --project-root "$project_root"
~~~

These [read-only commands](references/story-docs-reference.md#targeted-reads)
return JSON by default. Use `--format markdown` for display. An empty list
only describes identified items. Read the surrounding section or full
document when free notes, dependencies or missing context may affect the
answer. Keep the required delivery review.

## JSON input

For `decision add` and `overview add` prefer `--input -` when the host can
send UTF-8 JSON through standard input. Supply exactly one object per
invocation. If using a file, keep it outside the story and pass its path
with `--input`. Both sources use the same validation rules. After a
successful write, use the code or codes printed by the command.

## Adding or retiring overview entries

For initial content and later additions, choose each category and write
the [entry texts](references/story-docs-reference.md#adding-overview-entries)
in the document language. Let the script assign codes. Use the returned IDs for
traceability. Run the retirement command only for an agreed withdrawal.
Keep the entry in place. Omit `--decision` if there is no related decision.

~~~bash
python3 "$skill_dir/scripts/story_docs.py" overview add APP-DEMO-001 --project-root "$project_root" --input - <<'JSON'
{"requirements":["Search by title."],"acceptance_criteria":["Ignore case."]}
JSON
~~~

For an existing R03 with a confirmed withdrawal recorded as D05, run

~~~bash
python3 "$skill_dir/scripts/story_docs.py" overview retire APP-DEMO-001 --project-root "$project_root" --code R03 --decision D05
~~~

Use only active R, C and AC entries for new work and coverage. Preserve
historical references. Resolve any ambiguity before retrying. Never
bypass a refusal by editing codes or states manually.

## Adding a decision

Use the existing story code and log. Put `title`, `decided_by`, `context`, `choice` and `impact` in a single JSON object. The example uses a UTF-8 file at `$decision_file`. Write the content in the document language. Let the script assign the code and generate all markers.

~~~bash
python3 "$skill_dir/scripts/story_docs.py" decision add APP-DEMO-001 --project-root "$project_root" --input "$decision_file"
~~~

For an area layout, use `--docs-root` as for the scaffold. If the command fails, report the reason and resolve it before retrying. Never bypass a refusal by appending a block by hand.

## Reference map

- `references/story-docs-reference.md`: names, metadata, templates, design criteria, and document responsibilities.
- `scripts/story_docs.py` exposes `scaffold`, `overview`, `analysis pa` and `decision`. Use `--help` for their operations.
- [Compatibility and input](references/story-docs-reference.md#command-compatibility) covers older script names and file input.

## Operating rules

- Keep the standard filenames; `04_design.md` remains optional.
- Document numbers identify types, not a rigid production order. Design can precede final tasklist preparation.
- Keep this skill's scripts self-contained; do not call another skill's script directly. Delegate planning through the available planning skill.
- Prefer incremental updates. Preserve existing content and fill only missing parts unless a change is justified.
