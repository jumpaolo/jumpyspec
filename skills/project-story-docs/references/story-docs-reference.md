# Story documentation reference

For new documents, preserve the semantic IDs described in the [document contract](document-contract.md). Visible labels come from English templates and may be translated on request; identifiers and declared column order remain stable. A document whose header does not declare `document-schema: jumpyspec.document/v1` is not managed: the scripts neither read nor change it.

## Location and identifiers

Each story lives under `_docs/<project-code>/<story-code>/`, for example `_docs/APP-DEMO/APP-DEMO-001/`. An optional area level groups projects: `_docs/<area>/<project-code>/<story-code>/`, for example `_docs/ACME/ACME-WEB/ACME-WEB-001/`. The area name is free; pass the folder that contains the project as `--docs-root`. Once a project uses an area, every skill works on it with the same `--docs-root`.

- Project code: `^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*$`: uppercase letters and digits, starting with a letter, in one or more hyphen-separated segments, with no length limit (`APP`, `APP-DEMO`, `MYPREFIX-BILLING2`). Any naming convention is the user's choice.
- Story code: the project code, a hyphen and 3 or 4 digits: `^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*-[0-9]{3,4}$`. Existing 3-digit codes stay valid. `TD-NNNN` and `ISS-NNNN` are debt and issue codes, never story codes.
- The story prefix must match the project code.
- Inside a project folder, a folder whose name is a story code of that project is a story; every other folder starts with `_` (`_issues`, `_tech_debt`, `_archive`).

Choosing the codes:

- If the user does not name the project, list the projects already under `_docs` (including area folders) and ask which one to use. For a new project, explain the rule in plain words with examples (`APP`, `SHOP-WEB`, `MYPREFIX-BILLING2`) rather than showing the regular expression, and ask for the code; do not invent one or impose a naming convention.
- If the user does not give a story number, let the scaffold allocate it with `--next --project-code <code>`: it takes one more than any story folder, archived story or planning row of the project. Do not pick numbers by hand.

Required files: `00_overview.md`, `01_analysis.md`, `02_tasklist.md`, `03_decision.md`, `README.md`. Optional: `04_design.md`, covering the full implementation or only complex parts.

## Targeted reads

Run `story_docs.py` with one operation below. Replace `STORY` with the
story code and use `--project-root` or `--docs-root` as for existing edits.
Reads take no input file. They never update a story or acquire a write lock.

| Operation | Selection |
| --- | --- |
| `overview get STORY R03` | One R, C or AC entry including its type, state, text and optional retirement decision. |
| `overview get STORY --section objective` | Body of `context`, `objective`, `requirements`, `constraints` or `acceptance_criteria`, including free notes. |
| `overview list STORY` | All entries. Optional filters are `--type requirements\|constraints\|acceptance_criteria` and `--state active\|retired`. |
| `analysis pa get STORY PA03` | Open point text, state and optional explicit `reference`. Prose citations stay in the text. |
| `analysis pa list STORY` | Identified questions, optionally filtered with `--state open\|resolved`. |
| `decision get STORY D05` | Heading, status, author of the choice (`decided_by`), context, choice and impact. Narrow with `--section context\|choice\|impact` or `--field state\|decided_by`. |
| `decision list STORY` | Codes, states and headings, optionally filtered with `--state active\|superseded\|revoked`. |

Decision results always include the code, state and any declared
`superseded_by` code. A reference records what the source declares.
Retrieve the target separately before relying on it. Examples inside
fenced code blocks do not contribute identifiers.

The default UTF-8 JSON object has `story`, `source` (filename relative to
the story folder) and `items` in document order. A successful `get` returns
one item. With `--format markdown` the same selection includes the story
and filename. Multiline text keeps its continuation indentation.

Successful reads exit with 0, including lists with no matches. Errors
write diagnostics to stderr and leave stdout empty. Exit codes are 1 for
I/O or malformed or incomplete data, 2 for invalid arguments, 3 for a
missing requested item or section, 4 for ambiguous identifiers and 5 for
a missing or unsupported schema. A document without a requested list's
required section is incomplete. Check the original document before
drawing conclusions from errors or from an empty list.

## Metadata and language

Start each file with:

~~~markdown
<!--
file: <filename>
story: <story-code>
title: <story title, overview only>
date: YYYY-MM-DD HH:MM:SS
author: <author>
description: <short description, at most 10 words>
document-schema: jumpyspec.document/v1
-->
# <story-code> - <document title>
~~~

Templates are English. The header line `language:` records the language of the document text as an ISO 639-1 code (`en`, `it`, `de`, ...); `--language` sets it and defaults to the language of the project's existing documents, else `en`. Write the prose in that language; headings, field names and state labels stay in English unless the user asks to translate them. Do not translate existing documents automatically. Preserve technical keys, codes, filenames, and markers.

Suggested titles: Overview, Analysis, Tasklist, Decisions, Design, README, respectively.

## Document responsibilities

### 00_overview.md

Describe context and the objective from the product owner's request. If empty or insufficient, ask for a more precise description; do not invent missing requirements.

Record the story title as `title` in the overview header (`--title` in the scaffold) and keep it to one line. The planning registry uses it as the story's short description, and tools show it in story cards. Aim for 60 characters or fewer and use up to 80 only when needed; the scaffold and the planning warn beyond 80 characters without blocking. To shorten an existing title, propose it to the product owner and write it after their answer.

Standard sections, each preceded by its semantic marker; labels may be translated on request:

| Section | Marker | Entries |
| --- | --- | --- |
| Context | `document.context` | - |
| Objective | `story.objective` | - |
| Requirements | `story.requirements` | `R01`, `R02`, ... |
| Constraints | `story.constraints` | `C01`, `C02`, ... |
| Acceptance criteria | `story.acceptance` | `AC01`, `AC02`, ... |

Other sections (for example out of scope, dependencies, or open points) may be added when useful. They carry no marker and are not read by tools. Story dependencies come from the tasklist.

#### Adding overview entries

Use `story_docs.py overview add` with the story code and `--input -`
for standard input or `--input` followed by the path to a UTF-8 JSON file. Supply one or more of these
categories, each containing a non-empty list of texts.

~~~json
{
  "requirements": ["Search by title.", "Search by author."],
  "constraints": ["Keep the original title language."],
  "acceptance_criteria": ["Ignore case.\nReturn all matching titles."]
}
~~~

On a fresh scaffold the script reports `R01, R02, C01, AC01` and writes
list items such as `- **R01** Search by title.` It replaces only a lone
`- To be defined` in a requested section. It indents continuation lines.
Omit codes, state prefixes, blank lines, fences and HTML comments from
input. Submit only new content. Repeating an addition creates new IDs.
All categories in a request succeed together or the file stays unchanged.

Each series starts at 01 and continues above its highest number, including
retired entries, with at least two digits. Never renumber or fill gaps.
Check the source if a number is ambiguous. A deleted line alone leaves
no evidence that its number was used.

#### Retiring overview entries

For an agreed withdrawal use `story_docs.py overview retire` with the
story code and `--code R03`. Supply `--decision D05` only for a decision
recorded in the same story. Both overview commands accept `--project-root`
or `--docs-root` as for the scaffold.

~~~markdown
- **R03** [retired] - (D05) Search by ISBN.
~~~

The script keeps the code, position and text. Repeating the same retirement
leaves the document unchanged. Resolve a conflicting decision with the
product owner. Existing tasks and historical links stay intact. For new
tasks and final verification use only active requirements, constraints
and acceptance criteria. See the [v1 reading rule](document-contract.md#retiring-overview-entries)
for manually written entries and older readers.

### 01_analysis.md

Describe functional and technical analysis at a high level. Minimum input: a complete or nearly complete overview.

Standard sections, each preceded by its semantic marker; labels may be translated on request:

| Section | Marker | Entries |
| --- | --- | --- |
| Scope | `document.scope` | - |
| Main activities | `story.activities` | - |
| Impacts | `story.impacts` | - |
| Assumptions | `story.assumptions` | - |
| Open questions | `story.open_points` | `PA01`, `PA02`, ... |

Keep assumptions and open questions apart. An assumption is taken as true for the story and has no state. An open question still needs an answer: write it as a list item that starts with its code in bold and its stable state, `[open] - ` or `[resolved] - `. A resolved question may name what resolved it, a decision or a task, in parentheses: `- **PA02** [resolved] - (D07) Results are paginated on the server.` A question answered only in part stays open; explain what is missing in its text. Codes follow the overview rules: unique in the document, at least two digits, never renumbered. Refer to open questions by code from other documents.

Other sections may be added when useful. They carry no marker and are not read by tools.

### 02_tasklist.md

List implementable phases and tasks with traceable dependencies:

- Phase: `Fxx`, the key of its markers. Task: `FxxTyy` by convention; tools accept any code that is unique in the tasklist.
- `[ ]` To do; `[~]` In progress; `[x]` Completed.
- `[>]` Moved / split into another story.
- `[-]` No longer applicable / cancelled.
- `[!]` Needs clarification / open decision.

~~~markdown
<!-- jumpyspec:table story.tasks.F01 state,task,description,dependencies,commits -->
| Status | Task | Description | Depends On | Commit |
| --- | --- | --- | --- | --- |
| [ ] | F01T01 | Task description | - | - |
~~~

For a new `Depends On` cell, use `-` or list distinct references separated
by a comma and a space. Square brackets around the entire list are optional.
Use a story code, a task or phase qualified by a story code, or a local task
or phase code. For example, `[APP-DEMO-002, APP-DEMO-002.F01T02,
APP-DEMO-0042.F02, F01T01, F03]` combines all five forms. The brackets are
also optional for a single reference such as `F01T01`.

`[F01T01; F03]` and `F01T01 after review` are outside the format for new
cells. Write the explanation in the task description and use `F01T01` in
the dependency cell. See the [dependency contract](document-contract.md#story-and-task-dependencies).

### 03_decision.md

Record business, architecture, or development decisions. Each actual decision has a unique code (`D01`, `D02`, ...). Keep existing codes stable.

#### Adding a decision

Once the choice is confirmed, prepare a UTF-8 JSON object containing exactly five non-empty strings. For example, a product owner might choose how to order search results.

~~~json
{
  "title": "Sort matching titles alphabetically",
  "decided_by": "PO",
  "context": "Two books can have the same title.\n\nSearch results need a stable order.",
  "choice": "Sort by `title`, then by `catalogue_id`.",
  "impact": "Repeated searches use the same order across pages."
}
~~~

Send the object to `story_docs.py decision add` with `--input -` or save
it in a temporary file outside the story. For file input, set `decision_file`
to its absolute path and run

~~~bash
python3 "$skill_dir/scripts/story_docs.py" decision add APP-DEMO-001 --project-root "$project_root" --input "$decision_file"
~~~

Use `--docs-root` for an area layout, just as for the scaffold. Keep `title` and `decided_by` on one line each. Use JSON string escapes such as `\n` for line breaks in the three Markdown bodies. Use `####` or deeper for nested headings. Put sample document markers and higher-level headings inside closed fenced code blocks.

The script requires the story's existing `03_decision.md` with its v1 schema, file and story metadata. It adds `D01` to an empty log or increments the highest record number, skipping gaps and ignoring fenced examples. It prints the assigned code. Use that code for references. The JSON is temporary and the Markdown log remains the record of the choice.

The command refuses invalid input and unsafe numbering, including a decision identifier found only on a field or section. It leaves existing records intact. If another writer holds the log, wait for that writer to finish and check whether the choice has already been recorded before retrying. A successful append makes no assessment of the completeness of older decisions.

#### Record format

The script supplies the timestamp, code, initial state and markers. An example fifth decision follows.

~~~markdown
<!-- YYYY-MM-DD HH:MM:SS -->
<!-- jumpyspec:entry decision.D05 -->
## Decision 05 - Short title

<!-- jumpyspec:field decision.D05.state -->
- **State**: [active] - Active
<!-- jumpyspec:field decision.D05.decided_by -->
- **Decided by**: PO

<!-- jumpyspec:section decision.D05.context -->
### Context
...

<!-- jumpyspec:section decision.D05.choice -->
### Decision
...

<!-- jumpyspec:section decision.D05.impact -->
### Impact
...
~~~

- Start each decision with its date comment and record marker, then a short title after the number.
- `State` is `[active] - Active`, `[superseded] - Superseded by D12` (naming the decision that replaces it), or `[revoked] - Revoked`. Generated labels follow the English template. When translating labels, keep the keys unchanged. When a new decision replaces an earlier one, update the earlier state separately and keep its text as history.
- `Decided by` names who took the decision: a role such as `PO` or the agent (for example `Claude` or `Codex`). It can differ from the file `author`. Never write personal names or e-mail addresses.
- Choices between alternatives belong to the product owner: present the options with a recommendation and record the answer as `Decided by: PO`. An agent records a decision as its own only when the product owner explicitly delegated that choice.
- Mark the Context, Decision, and Impact subsections with the record code. Other subsections are allowed without markers.
- Refer to decisions by code (`D05`), also from other documents.

### 04_design.md

Explain how to implement the story when high-level analysis is insufficient. Use a complete flow or a focused design for the relevant complexity:

- Coordination across components or services.
- API/event contracts, persistence, or data migration.
- Nontrivial errors, concurrency, security, or performance.
- Deployment, compatibility, or rollback strategy.
- An algorithm or component needing an explicit implementation approach.

Do not add a design for simple stories, to repeat the analysis, or to collect decisions already recorded in `03_decision.md`.

Include only relevant sections: Objective and scope; Implementation flow; Components; Implementation details; Contracts, APIs and data model; Errors and edge cases; Migration, deployment and rollback; Verification strategy; Related decisions.

Open questions live only in the analysis, with their `PA` codes; the design refers to them by code (`PA03`), as it refers to decisions (`D05`) under Related decisions.

Relationships:

- Analysis explains what changes, why, and its impact; design explains how.
- Tasklist turns the design into traceable activities and may reference its sections.
- Decision log retains context, choice, and consequences; design links to it.
- Substantial design changes require alignment of tasks, open questions, and related decisions.
- Numbering identifies document types; design can precede tasklist finalization.

### README.md

Collect commands or operational notes useful to the story. Beyond metadata and the minimum scaffold, operational content requires product-owner approval.

## Command compatibility

Run `python3 "$skill_dir/scripts/story_docs.py" --help` from the target
project. The previous names in `scripts/` remain available for existing
integrations. Both entry points call the same implementation. Run only
one of them per operation to avoid adding content twice.

| Previous entry point | Command after `story_docs.py` |
| --- | --- |
| `scaffold_story_docs.py` | `scaffold` |
| `add_decision.py` | `decision add` |
| `add_overview_entries.py` | `overview add` |
| `retire_overview_entry.py` | `overview retire` |

For structured input, `--input -` reads UTF-8 bytes through the end of
standard input. `--input PATH` reads one file. An initial UTF-8 BOM is
accepted in both cases. Empty input, malformed JSON, duplicate keys and
unknown fields are rejected before writing. When the shell or host cannot
send UTF-8 reliably, use a UTF-8 file. A successful command exits with 0.
Check stderr and the target before retrying a failed command.

## Initial generation

Run `scripts/story_docs.py scaffold` directly for routine story creation.

Resolve the script from the installed skill directory, keep the current working directory in the target project, and supply an absolute `--project-root`. Relative paths in the user's repository are not paths to the installed skill.

Parameters:

- `story_code`: the story code; omit it with `--next`.
- `--next`: allocate the next free story number; requires `--project-code`. The script prints the allocated code.
- `--project-code`: optional with a story code, where it must match the story prefix; required with `--next`.
- `--project-root`: target project root; default is the current working directory.
- `--docs-root`: the folder containing the project folder, for an area layout such as `_docs/<area>/`.
- `--author`: metadata author for new documents, defaulting to `JumpySpec`.
- `--language <code>`: ISO 639-1 code of the document text, written in the header; default: the language of the project's existing documents, else `en`.
- `--with-design`: include the optional design.
- `--force`: overwrite only when the user explicitly requested replacement.
