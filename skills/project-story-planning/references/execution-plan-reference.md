# Execution plan reference

For new documents, preserve the semantic IDs described in the [document contract](document-contract.md). Visible labels come from English templates and may be translated on request; identifiers and declared column order remain stable. A document whose header does not declare `document-schema: jumpyspec.document/v1` is not managed: the scripts neither read nor change it.

## Sources and boundaries

The plan is `<project-docs>/execution_plan.md` beside `planning.md`. Use the skill's project-doc resolver for normal, nested, or supported legacy roots; never hard-code a real project's identifiers or paths.

Planning is authoritative for stories/states; tasklists describe remaining work, decisions record choices, and explicit choices take precedence over inference. Inspect archive evidence when relevant without writing it. The plan does not independently change tasks, decisions, assignments, or states.

Keep only metadata, title, one relative registry link, optional legend, and the table. Do not add numeric summaries, operational instructions, skill maintenance, or history. Any numeric registry summary must derive from its table without duplication; these scripts do not introduce one.

## Format and metadata

~~~markdown
<!--
file: execution_plan.md
date: 2026-01-01
author: Original author
updated: 2026-01-01T10:30:00+01:00
updated_by: Codex
description: Story execution plan
document-schema: jumpyspec.document/v1
-->
# Story execution plan

[Planning](planning.md)

<!-- jumpyspec:table plan.order priority,story,state,delivery,conditions -->
| Priority | Story | Status | Next delivery and reason for position | Prerequisites / coordination |
| --- | --- | --- | --- | --- |
| 1 | APP-003 | [~] | Verify the implemented contract to unblock integration. | coordinates(APP-002) |
| 2 | APP-002 | [s] | Next agreed delivery. | resume(APP-003.F01T01); explicit PO request needed. |
~~~

Example IDs are illustrative, not an actual proposal. Follow project language. Text before the table is free: one `#` title, one link to `planning.md`, and optional legends or definitions; the scripts read only the marked table.

A state cell starts with the state symbol, bare or in backticks, optionally followed by a label; a label alone is not a state. Preserve the cell style when aligning with planning; a new label is the English state label. Priorities must be consecutive 1..n in row order. Story cells may contain relative Markdown links. All links must resolve inside the project's documentation directory. Escape pipes with `\|`. Anchors must be actual Markdown headings or explicit IDs/names, not plain task text.

Preserve original `date` and `author` literally, including date-only values; missing creation metadata blocks changes rather than inviting invention. Keep only the latest `updated` (date, time, UTC offset) and real `updated_by`. New plans record the language of their text in `language:`. `--author` applies only to creation and defaults to `JumpySpec`; actual changes require `--updated-by`, e.g. Codex without invented model/persona details. Legacy plans lacking update fields can be synchronized explicitly; validate/show/no-op must not write.

## Proposing order and meaning

1. Read all open registry stories including suspended/reopened/evergreen, their remaining tasks, and decisions. Exclude completed/archived.
2. Prioritize useful deliveries: implemented work awaiting verification, prerequisites unblocking others, risks, and product value. Whole-story closure is not required before every next story.
3. Preserve PO priorities, manual descriptions, and conditions. Propose a justified insertion/renumbering for new/reopened stories. Surface missing information; suspension preserves position and does not authorize resumption.
4. When work changes, verify next-delivery/condition meanings against sources and propose updates; scripts do not rewrite those meanings.

Show the proposal to the PO before writing: the order, the reason for each position and the next deliveries. Create or change the plan only after the PO approves it; a request to "prepare a plan" asks for the proposal. Script proposals are temporary complete ordered JSON arrays. Each object has exactly `story`, `next_delivery`, `conditions`. Order supplies priority; registry supplies state. Copy existing manual text faithfully and show only justified differences. Do not maintain the proposal as a second persistent priority/state source.

~~~json
[
  {"story":"APP-003","next_delivery":"Verify the implemented contract.","conditions":"coordinates(APP-002)"},
  {"story":"APP-002","next_delivery":"Implement after contract verification.","conditions":"requires(APP-003.F01T01)"}
]
~~~

## Commands

Resolve scripts from this skill's absolute installed location; keep target paths separate:

~~~bash
skill_dir="<absolute-directory-of-this-skill>"
docs_root="<absolute-directory-containing-project-docs>"
python3 "$skill_dir/scripts/update_planning.py" APP --docs-root "$docs_root" --updated-by Codex --dry-run
python3 "$skill_dir/scripts/manage_execution_plan.py" APP --docs-root "$docs_root" --mode create --language en --proposal "<absolute-proposal.json>" --author Codex --updated-by Codex --dry-run
python3 "$skill_dir/scripts/manage_execution_plan.py" APP --docs-root "$docs_root" --mode create --from-plan "<absolute-existing-plan>" --updated-by Codex --dry-run
python3 "$skill_dir/scripts/manage_execution_plan.py" APP --docs-root "$docs_root" --proposal "<absolute-proposal.json>" --updated-by Codex --dry-run
python3 "$skill_dir/scripts/update_planning.py" APP --docs-root "$docs_root" --execution-proposal "<absolute-proposal.json>" --updated-by Codex --dry-run
python3 "$skill_dir/scripts/manage_execution_plan.py" APP --docs-root "$docs_root" --mode sync --updated-by Codex --dry-run
python3 "$skill_dir/scripts/manage_execution_plan.py" APP --docs-root "$docs_root" --mode validate
python3 "$skill_dir/scripts/manage_execution_plan.py" APP --docs-root "$docs_root" --mode show
python3 "$skill_dir/scripts/update_planning.py" APP --docs-root "$docs_root" --check
~~~

Remove dry-run only for verified, authorized changes. Import preserves order, prose, creation metadata, and logical link targets; it rebases links and updates one registry backlink without touching the source. Removal of the old source is a separate explicit action after verification.

Check mode writes nothing and returns 1 if changes are needed. Validate returns 1 for structural/state/link errors and verifiable cycles. Unsatisfied prerequisites/semantic readiness remain warnings: structural validity does not establish executability.

Synchronization removes closed/archived rows and conservatively renumbers. Missing open stories block writes and identify IDs needing placement. Validate registry and plan before replacing either. Individual replacements are atomic, not a two-file filesystem transaction; after an I/O failure reread/check both. Never write archives.

## Dependencies and limits

Distinguish necessary prerequisites, coordination, and resumption conditions. Prefer a concrete delivery/task/phase when whole-story closure is unnecessary. Evergreen work must not be closed as a prerequisite; identify its required capability/task.

Free text is allowed and preserved. Optional deterministic forms:

- `requires(APP-003.F01T01)` / `requires(APP-003.F01)`: necessary task/phase prerequisite.
- `requires(APP-003)`: whole-story closure only when actually decided; invalid for evergreen.
- `coordinates(APP-003.F01T01)`: coordination, no implicit closure wait.
- `resume(APP-003.F01T01)`: condition to verify before resumption, not authority to resume `[s]`.
- `delivery(APP-002.F01T01)` in next delivery: the row's exact task/phase for explicit delivery-cycle checks.

Only these tokens are operations; other words, in any language, are free text.

Verify referenced IDs/tasks/phases against active/archive tasklists. A phase reference covers the marked task table of that phase. All `[x]` gives documentary completion to verify in context; `[>]`/`[-]` do not prove capability delivery. Whole-story prerequisites use registry `[x]`/`[a]`. Detect cycles in explicit whole-story closure requirements and exact declared deliveries without projecting every task constraint onto whole-story closure. No inference of free-text graphs, equivalent phases/deliveries, or decision meanings; do not import registry dependencies mechanically.

Always verify sources before classifying a blocker or selecting work. Never drop conditions to make a row executable. Clarify ambiguous/conflicting references with the PO. Add candidate implementation stories only once defined with the PO; do not invent IDs or present design as delivered behavior.

## Selection and event handoffs

For “continue with the plan”, reread current sources even after successful synchronization. Scan priorities, skip assigned/suspended/unready work with reasons. Script output selects/assigns no team and proves no readiness.

| Event | Owner's consolidated state | Plan operation |
| --- | --- | --- |
| Delivery/closure | Delivery verified tasks and planning. | Align state, review next delivery, remove closed rows. |
| Archival | Archive moved and marked `[a]`. | Remove row and renumber without modifying archive. |
| Reopening | Reopen moved if needed and marked `[r]`. | Propose a justified position; never restore/invent one automatically. |
| Suspension | Planning marked `[s]`. | Update state without moving/removing row. |
| Explicit resumption | Planning/delivery removed `[s]`/`[r]` through its workflow. | Align state and check current conditions. |

If planning is unavailable or alignment fails, the caller reports the plan unverified/pending instead of duplicating this algorithm. Resolve the diagnosis before proceeding.
