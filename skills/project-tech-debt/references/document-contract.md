# Document contract v1

New generated documents declare `document-schema: jumpyspec.document/v1` in
their initial metadata comment. Human-facing labels are presentation;
semantic identifiers determine the role of a section, field, or table.
Preserve these identifiers when editing or translating a document.

## Sections and fields

Place a marker on its own line immediately before the associated content,
with optional blank lines between them:

```markdown
<!-- jumpyspec:section story.objective -->
## Objective

Describe the expected result.

<!-- jumpyspec:field issue.state -->
- **State**: `[ ]` To do
```

`Objective` and `State` can be relabeled without changing the IDs. The issue
state marker remains authoritative; its descriptive label does not determine
whether corrective work has started. Preserve confirmation/evidence in triage.

Story overviews mark `document.context`, `story.objective`,
`story.requirements`, `story.constraints`, and `story.acceptance`.
Story analyses mark `document.scope`, `story.activities`, `story.impacts`,
`story.assumptions`, and `story.open_points`.
Sections used by current tooling include `story.objective`,
`document.status_convention`, `issue.triage`, `plan.legend`, and `plan.order`.
Other scaffold markers identify `document.context`, `document.scope`,
`document.purpose`, `issue.states`, and `story.phase.Fxx` (for example
`story.phase.F01`). Each phase uses its own existing phase code, avoiding
duplicate identifiers when a tasklist contains multiple phases.

Issue fields use `issue.state`, `issue.severity`, `issue.area`, `issue.origin`,
`issue.reporter`, `issue.stories`, `issue.tasks`, `issue.debts`, `issue.issues`,
and `issue.index`. Issue details mark `issue.symptom`, `issue.evidence`,
`issue.reproduction`, `issue.impact`, `issue.triage`, `issue.resolution`,
`issue.verification`, and `issue.notes`; an optional diagnosis uses
`issue.diagnosis`. Debt fields use `debt.state`, `debt.severity`, `debt.area`, `debt.story`,
and `debt.index`. Debt details mark `document.context`, `debt.impact`,
`debt.options`, `debt.recommendation`, and `debt.notes`. Some are descriptive for downstream readers rather than
inputs to a current update command.

## Entries

Some marked sections hold identified entries: list items that start with a
bold code. Readers count and locate entries by code inside the marked
section, without reading labels. Codes are unique per document, have at least
two digits, and are never renumbered.

| Section | Entry code |
| --- | --- |
| `story.requirements` | `R01`, `R02`, ... |
| `story.constraints` | `C01`, `C02`, ... |
| `story.acceptance` | `AC01`, `AC02`, ... |
| `story.open_points` | `PA01`, `PA02`, ... |

```markdown
<!-- jumpyspec:section story.acceptance -->
## Acceptance criteria

- **AC01** Search results ignore letter case.
```

### Retiring overview entries

For R, C and AC, only the exact first token `[retired]` after the bold
code marks a retired entry. A space, tab or end of line ends the token.
Keep every other prefix as ordinary text. No extra header or author
check is needed. Writers preserve the original text and use a dash,
optionally followed by a decision code from the same story.

```markdown
- **R01** Search by title.
- **R02** [retired] - Search by author.
- **R03** [retired] - (D05) Search by ISBN.
```

Readers also accept `- **R03** [retired]` alone or followed directly by
whitespace and text. `entries()` and `entry()` still expose all codes and
the original content including any prefix. `overview_entries()` separates
state, optional decision and text. Use `active_entries()` for new tasks
and coverage. For numbering use the highest number in each series plus
one, including retired codes. Never fill gaps or renumber. A duplicate
across states is still a duplicate.

This v1 rule also applies to historical entries beginning with the exact
token. Older readers may include them in active totals. No document is
rewritten on read. Physical deletion loses the evidence needed to reserve
a number. Other entry types retain their own state rules.

### Open points

An open point starts with its stable state value right after the code:
`[open]` or `[resolved]` from the `open_point.state` enumeration. A resolved
point may name what resolved it, a decision or a task, in parentheses.

```markdown
<!-- jumpyspec:section story.open_points -->
## Open questions

- **PA01** [open] - Which export format comes first.
- **PA02** [resolved] - (D07) Results are paginated on the server.
```

Generated documents contain no placeholder entries or records: a new
section holds only its placeholder text, so counts measure real entries.

## Stable values

Values taken from an enumeration without a symbol of their own are written
as `[key] - label`: the English key in square brackets, then the label.
Readers use only the key and the codes that follow; the label is for people.

State labels are part of the convention and are written in English in every
document, whatever its language: the contract lists one English label per
state, and the scripts write it in legends and values (`[high] - High`,
`- [x] Completed`). An agent may write the label in another language when the
user asks for it; readers ignore it either way. Localized display is up to the
reading tool. Headings, field names and prose follow the document language.

| Value | Enumeration | Example |
| --- | --- | --- |
| Issue and debt severity | `severity` | `[high] - High` |
| Decision state | `decision.state` | `[superseded] - Superseded by D34` |
| Open point state | `open_point.state` | `[resolved] - (D07) ...` |

Severity keys: `critical`, `high`, `medium`, `low`, `unassessed`. Decision
state keys: `active`, `superseded` (followed by the replacing decision code),
`revoked`. Open point keys: `open`, `resolved`. States written as symbols
(`[x]`, `[~]`, ...) are already stable.

## Metadata

The story overview header carries the story title as `title: <one line>`.
The planning registry uses it as the short description of new rows. The
contract gives its lengths in characters: `recommended_length` (60) and
`max_length` (80). Tools warn beyond the maximum and never reject a title.

## Records

A record is a repeated block with its own code, such as a decision. The
`entry` marker precedes its level-2 heading; its subsections and fields carry
markers that include the record code, so each identifier stays unique in the
document. Readers count and locate records by code without reading titles.

```markdown
<!-- 2026-11-26 16:45:00 -->
<!-- jumpyspec:entry decision.D05 -->
## Decision 05 - Short title

<!-- jumpyspec:field decision.D05.state -->
- **State**: [superseded] - Superseded by D34
<!-- jumpyspec:field decision.D05.decided_by -->
- **Decided by**: PO

<!-- jumpyspec:section decision.D05.context -->
### Context
<!-- jumpyspec:section decision.D05.choice -->
### Decision
<!-- jumpyspec:section decision.D05.impact -->
### Impact
```

| Record | Code | Subsections | Fields |
| --- | --- | --- | --- |
| `decision` (in `03_decision.md`) | `D01`, `D02`, ... | `context`, `choice`, `impact` | `state`, `decided_by` |

Decision states are stable values of the `decision.state` enumeration:
`[active]`, `[superseded]` (followed by the code of the replacing decision),
and `[revoked]`. The date comment before the marker records when
the decision was taken.

## Annotations

Corrective-work annotations carry the inline marker
`<!-- jumpyspec:note issue.correction -->`. On a subsequent assessment the
previous annotation becomes `issue.correction.history`; its evidence is retained.

## Tables

The marker identifies the role and the ordered column IDs. Visible column
labels may change; the declared column order/count must match this contract.
Current tooling does not implement arbitrary column reordering or extra columns.

| Table ID | Ordered column IDs |
| --- | --- |
| `story.register` | `state,story,description,dependencies` |
| `story.tasks.Fxx` (for example `story.tasks.F01`) | `state,task,description,dependencies,commits` |
| `issue.register` | `state,id,title,area,severity,origin,links,outcome` |
| `debt.register` | `state,id,area,description,severity,story,detail` |
| `debt.options` | `option,pattern,pros,cons` |
| `plan.order` | `priority,story,state,delivery,conditions` |

The `state` column of `story.tasks.Fxx` holds a symbol from the `task.state`
enumeration: `[ ]` to do, `[~]` in progress, `[x]` completed, `[>]` moved or
split into another story, `[-]` no longer applicable, `[!]` needs
clarification. The `commits` column lists the task's commits, `[abc1234]`,
or `-`. A phase state is not written: it follows from its tasks.

Tools read tasks only from marked `story.tasks.Fxx` tables and validate the
structure: the marker, the header and separator rows, five cells per row, a
state from `task.state`, and a task code that is not empty and appears once in
the document. The task code, the description, and the visible labels are free
text: the scaffolds write `FxxTyy` as a convention, not a requirement. Rows
outside a marked table are not tasks. When the structure is invalid, tools
report it and leave the document and the states derived from it unchanged.
An execution plan reference to a task (`requires(APP-003.F01T01)`) needs an
`FxxTyy` code; a phase reference (`requires(APP-003.F01)`) covers the marked
table of that phase.

| Phase state | Rule |
| --- | --- |
| to do | every task is `[ ]` |
| in progress | at least one task is not `[ ]`, and the phase is not resolved (`[!]` included) |
| resolved | every task is `[x]`, `[>]`, or `[-]`: the scope is closed |
| delivered | every task is `[x]`: only then is the capability complete |
| none | the phase has no tasks |

A resolved phase is not necessarily delivered: moved and cancelled tasks do
not prove that the capability exists.

The `state` column of `issue.register` and the `issue.state` field hold a
symbol from the `issue.state` enumeration: `[ ]` to do, `[!]` to verify,
`[~]` in progress, `[>]` planned or absorbed, `[x]` resolved, `[-]` rejected
or duplicate, `[a]` archived. The register legend shows the same symbols and
labels.

The `state` column of `debt.register` and the `debt.state` field hold a symbol
from the `debt.state` enumeration: `[ ]` to do, `[~]` in progress, `[>]`
promoted or absorbed, `[x]` resolved, `[a]` archived, `[e]` evergreen.
`[a]` appears only in the register row: the archived detail keeps its
terminal `[x]` state.

`[>]` means that the remediation is owned by another artifact: a story, or a
story or debt that absorbed it. The debt has no work of its own and its
progress follows the linked story. A `[>]` debt names that story in the
`debt.story` field and in the `story` column; a reader reports a `[>]`
without a linked story as a warning. `[>]` does not mean that work started
(`[~]`), that the resolution was verified (`[x]`, set explicitly after the
check), or that the debt can be archived: only `[x]` is archived. An
evergreen debt stays `[e]` even with linked stories. `[>]` is an additive
extension of v1: documents written without it remain valid.

A TD detail can contain one marked `debt.options` table in the
`debt.options` section. Readers distinguish the section and table by
marker type. They map cells by position in the declared order
`option,pattern,pros,cons`. The default English labels are `#`, `Pattern`,
`Pros`, and `Cons`. Authors can choose the visible labels in the document's
language. The labels have no effect on the cell mapping.

The section may contain Markdown prose before and after the table. Use blank
lines to separate the prose from the table block. Readers render the prose
in place and render the structured table in place of its Markdown block.

```markdown
<!-- jumpyspec:section debt.options -->
## Remediation options

Both approaches fit in one release.

<!-- jumpyspec:table debt.options option,pattern,pros,cons -->
| # | Pattern | Pros | Cons |
| --- | --- | --- | --- |
| 1 | Add a search index | Faster lookups | Extra disk space |

Confirm the available disk space before scheduling the work.
```

The header has four non-empty labels. The separator has four Markdown
delimiter cells, and each data row has exactly four cells, with leading
and trailing pipes. Escape a pipe within a cell as `\|`. The `option`
cell is the row identifier. Assign positive decimal integers in sequence
starting at `1`. An ID matches `^[1-9][0-9]*$` after trimming cell
whitespace, with no leading zeros, and is unique within the table.
Preserve IDs when reordering or removing options. Gaps are valid. A table
with just the header and separator is valid.

An empty or invalid option ID makes its row invalid. A duplicate option ID
makes every row with that ID invalid. Readers report a warning for each
invalid row and keep the remaining valid rows in document order.

An invalid or duplicate marker, a table outside the options section, or a
malformed header, separator or data row is a structure error. The optional
marker is an additive change to `jumpyspec.document/v1`. A detail without
it remains valid and its unmarked options stay as section content.

The `debt.recommendation` section may mention an option by number in
prose, for example “Choose option 1.” This is human-readable text. The
contract defines no machine-readable reference or cross-reference
validation for this section.

The `Marker | State | Meaning` table in the issue register is a legend for
readers and has no `jumpyspec:table` marker.

```markdown
<!-- jumpyspec:table issue.register state,id,title,area,severity,origin,links,outcome -->
| State | ID | Title | Area | Severity | Origin | Stories / tasks / TD | Outcome |
| --- | --- | --- | --- | --- | --- | --- | --- |
```

Fenced code examples are not document structure. Duplicate marker IDs, malformed
markers, invalid column declarations, and unsupported schema versions produce
errors before the relevant update. A well-formed marker with an identifier
unknown to the reader, for example one added by a later additive extension,
is ignored without error; it must not be confused with a malformed marker.
Entries with a code outside the contract prefixes (for example an earlier
`CA01`) are not identified entries: they stay as text. An invalid explicit marker must never be
reinterpreted through a coincidentally matching visible label.

## Story and task dependencies

For new `dependencies` cells in `story.register` and `story.tasks.Fxx`,
write `-` for no dependencies or a list of distinct references separated by
a comma and a space. The order is unrestricted. Put explanations in the task
description or story notes.

Both tables accept `STORY`, `STORY.TASK`, and `STORY.PHASE`. A story code
consists of a project code, a hyphen, and three or four digits, such as
`APP-DEMO-002` or `APP-DEMO-0042`. A task code in a dependency reference
has the form `FxxTyy`, and a phase code has the form `Fxx`. Each pair of
placeholders represents two digits.

Tasklists also accept local task and phase references such as `F02T03` and
`F02`. A tasklist may wrap the entire list in square brackets. For example,
`[APP-DEMO-002.F03T01, APP-DEMO-0042.F04, F02T03]` in a tasklist corresponds
to `APP-DEMO-002.F03T01, APP-DEMO-0042.F04` in a new planning row. If there are
only local references, the planning cell is `-`.

These are authoring rules for v1. Existing cell text, including historical
notes and separators, remains readable and is preserved during status
updates. Dependency text can be outside the authoring format in a
structurally valid table.

When a tasklist supplies dependencies for a new planning row, read each
comma-separated item as a whole reference and allow surrounding whitespace.
Report malformed items with the tasklist path and task code while using any
valid external references from the same cell. Preserve the source cell.

## Compatibility and language

Tools read structure only from documents that declare
`document-schema: jumpyspec.document/v1`, and only through their markers:
visible headings, field names, table headers and state labels are never read.
A document without the declaration is not managed. Scripts that would change
it stop with a "Document not managed by JumpySpec" error and leave it
unchanged; the planning sync reports the story and keeps its existing row. A
malformed marker in a managed document is a structure error instead. Do not
add a schema declaration without the corresponding markers.

Issue work-status
scope markers (`issue-work-status-v1`) are independent of document-schema IDs;
they retain their original meaning and must not be removed or repurposed.

The contract file declares `labels_language: en` and holds one label per key:
section and field names, table headers, state labels and messages. Templates
are written in that language only. The header line `language:` records the
language of the document text as an ISO 639-1 code (`en`, `it`, `de`, ...): it
tells agents which language to write in and readers which language to display.
Scripts take it from `--language`, else from the project's existing
documents, else `en`; different languages within a project are not an error.
Labels never establish the language. A reading tool that displays documents in
another language translates by key (`story.objective`, `[x]`), and shows text
that differs from the contract label as it is.

Plan operations use the stable tokens `requires`, `coordinates`, `resume`,
and `delivery`, independently of document language. Other words, in any
language, are free text.

## Maintaining the contract

The repository's canonical source is `contracts/documents/v1/`. Run
`python3 scripts/sync_document_contract.py` from a source checkout after changing
it; `--check` verifies package copies without writing. Each generating skill
ships its own synchronized reader, contract data, and this reference. Installed
skills require neither this checkout nor another installed skill at runtime.

Changes to schema semantics require an explicit version/compatibility decision.
Additive identifiers (new sections, entries, or metadata keys) keep the v1
schema: documents without them stay valid, and readers that find them may use
them.
Framework tests do not establish support in Studio or in a provider host;
coordinate downstream readers separately.
