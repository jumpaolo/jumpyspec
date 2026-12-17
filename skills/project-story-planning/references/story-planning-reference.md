# Story registry reference

For new documents, preserve the semantic IDs described in the [document contract](document-contract.md). Visible labels come from English templates and may be translated on request; identifiers and declared column order remain stable. A document whose header does not declare `document-schema: jumpyspec.document/v1` is not managed: the scripts neither read nor change it.

For upcoming delivery priorities see [execution-plan-reference.md](execution-plan-reference.md). The registry remains authoritative for states; the plan does not replace tasklists or decisions.

## Location and metadata

Default: `_docs/<project-code>/planning.md`. A nested root can hold `_docs/<area>/<project-code>/planning.md`; pass its absolute containing root via `--docs-root`. Supported legacy `--project-root` layouts remain accepted.

Project code: `^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*$`. Story code adds a final segment of 3 or 4 digits. The area level of `_docs/<area>/<project-code>/` is optional and its name is free; use the same `--docs-root` in every skill.

~~~markdown
<!--
file: planning.md
date: YYYY-MM-DD HH:MM:SS
author: <author>
description: Story planning
document-schema: jumpyspec.document/v1
-->
# Planning

<!-- jumpyspec:section document.status_convention -->
## Status convention

- [ ] To do
- [~] In progress
- [x] Completed
- [a] Archived
- [e] Evergreen (always open)
- [r] Reopened
- [s] Suspended (standby)

<!-- jumpyspec:table story.register state,story,description,dependencies -->
| Status | Story | Short Description | Depends On |
| --- | --- | --- | --- |
| [ ] | APP-DEMO-001 | Short description | - |
~~~

Templates are English; `language:` records the language of the text, and existing legends in other languages remain valid. Preserve the four ordered column IDs; versioned documents identify the table independently of its visible labels.

## Aggregation and explicit classifications

For ordinary active stories, derive state from task rows: none started/resolved gives `[ ]`; some started/resolved work with unresolved tasks gives `[~]`; all resolved gives `[x]`. `[>]` moved and `[-]` cancelled count as resolved; `[!]` open decision keeps the story in progress. Missing/empty valid task rows give `[ ]`.

Evergreen `[e]` is an explicit story-level registry classification, never inferred from description/tasks. Retain it with empty/missing/resolved tasks. It remains open, nonarchivable, and cannot satisfy whole-story closure dependencies. An explicit removal and synchronization restore aggregation.

Reopened `[r]` is set after reopening closed work, with old tasks unchanged. Retain until delivery explicitly starts work and changes it to `[~]`. It is not a completed/archivable state and cannot be reconstructed from tasklists.

Suspended `[s]` is an explicit user-requested pause, not inactivity or `[!]`. Preserve the active directory and all task states, including `[~]`. Retain it during synchronization regardless of task completion. It is not a task state, closure, archive eligibility, or satisfied whole-story prerequisite. Explicit resumption changes the registry to `[~]` and reaggregates; delivery does this on actual work resumption. Do not use reopened `[r]` for this.

If registry rows are lost, none of these three classifications can be recovered solely from tasks.

For `_archive/stories/<story-code>/` the state is always `[a]`, including absent tasklists. Preserve archived task markers. When restored to active, ordinary aggregation applies unless an explicit classification is set. An evergreen/reopened/suspended row associated with an archive is inconsistent and blocks writing.

## Synchronization

- Scan active and archived story directories under the actual project docs root; ignore assets, files, and invalid story-directory names.
- Preserve existing Short Description, Depends On, row content, and explicit active `[e]`/`[r]`/`[s]`.
- Preserve orphan rows, including state/description/dependencies, and report them on stderr; absence does not imply closure.
- Include active/archive stories sorted by code.
- Add missing archived/evergreen/reopened/suspended markers to the existing status list before notes without duplicates.
- Modify only the planning table and needed legend entries; preserve prefix/suffix and other tables.
- Duplicate active/archive story codes, duplicate registry IDs, unknown headers, or invalid rows prevent writing.

For a new row, the description is the story title from the overview header (`title`). When the title is missing or still the placeholder, it comes from the first prose line under the section identified by `story.objective`, independently of its visible title. Existing descriptions are preserved. Descriptions stay within 60 characters where possible and at most 80. Synchronization warns, without changing any row, when a new row takes its description from the objective because the title is missing, and when any description is longer than 80 characters. On such a warning, propose a shorter title to the product owner; after their answer, write it as `title` in the overview header and in the planning row. Missing descriptions use the localized “To be defined.”

## Writing dependencies

New planning rows use `-` or a comma-and-space list of distinct story,
story-task, or story-phase references. For example,
`APP-DEMO-002, APP-DEMO-002.F03T01, APP-DEMO-0042.F04` is a valid planning
cell. Local task and phase codes belong in the tasklist. `F02T03` and
`APP-DEMO-002 after review` are outside the format for a new planning cell.
Put the explanation in the story notes.

Use the tasklist's `Depends On` cells as the source for dependencies in a
new planning row. Keep the task or phase suffix, omit local references, and
include each distinct reference once. Use `-` when no references remain.
See the [dependency contract](document-contract.md#story-and-task-dependencies).

When a tasklist cell mixes references and prose, use the valid external
references that occupy whole comma-separated items. For example,
`APP-DEMO-002.F03T01, after review` contributes `APP-DEMO-002.F03T01`.
Report the malformed item with the tasklist path and task code and preserve
the source cell. Existing planning rows keep their dependency text during
status synchronization.

## Existing execution plans

The registry CLI prepares the registry first, then an existing execution plan. It never creates an absent plan. Actual plan edits require a real `--updated-by` identity. `--dry-run` previews both files; `--check` writes neither. An unranked new story needs a complete justified `--execution-proposal`. Format/coverage errors prevent writing either file.

Keep exactly one relative plan backlink while preserving other sections, without numeric summaries. Do not mechanically interpret or copy registry dependencies into plan prerequisites.
