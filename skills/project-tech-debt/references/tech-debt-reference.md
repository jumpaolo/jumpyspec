# Technical debt reference

For new documents, preserve the semantic IDs described in the [document contract](document-contract.md). Visible labels come from English templates and may be translated on request; identifiers and declared column order remain stable. A document whose header does not declare `document-schema: jumpyspec.document/v1` is not managed: the scripts neither read nor change it.

## Location and identifiers

Registry: `_docs/<project-code>/_tech_debt/00_tech_debt.md`. Detail: `TD-NNNN.md` in that directory when analysis is needed.

Project code: `^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*$`. TD code: `^TD-[0-9]{4}$`. Allocate `max(existing IDs) + 1` from active files, all registry IDs (including archived, evergreen, and registry-only entries), and `_archive/tech_debt/`. Never reuse archived IDs.

## Registry

~~~markdown
<!--
file: 00_tech_debt.md
date: YYYY-MM-DD HH:MM:SS
author: <author>
description: Project technical debt register (<project-code>)
document-schema: jumpyspec.document/v1
-->
# Technical Debt Register
~~~

Standard sections: Purpose, Structure, Status convention, Severity, Workflow, Register. Templates are English; `language:` records the language of the text.

States: `[ ]` To do, `[~]` In progress, `[>]` Promoted / absorbed (a linked story owns the fix), `[x]` Resolved, `[a]` Archived (detail moved), `[e]` Evergreen (always open).

Severity: High (correctness, security, or blocks near-term evolution), Medium (maintainability/duplication requiring planning), Low (cosmetic/opportunistic). Write it as a stable value, `[medium] - Medium`, with the key in English and the label in the document language, in the detail and in the register.

~~~markdown
<!-- jumpyspec:table debt.register state,id,area,description,severity,story,detail -->
| Status | ID | Area | Short description | Severity | Linked story | Detail |
| --- | --- | --- | --- | --- | --- | --- |
| [ ] | TD-0001 | `src/example.py` | Short debt description | Medium | - | [TD-0001](TD-0001.md) |
~~~

Area identifies an affected file/module in backticks. Linked story is `-` until promotion, then the story code. Detail links to an existing active or archived detail; simple debt can remain registry-only. Status follows the debt convention. Column headers may be in any language: the table marker identifies the columns.

## Detail

~~~markdown
<!--
file: TD-NNNN.md
date: YYYY-MM-DD HH:MM:SS
author: <author>
description: Technical debt detail TD-NNNN - <short title>
document-schema: jumpyspec.document/v1
-->
# TD-NNNN - <title>

<!-- jumpyspec:field debt.area -->
- **Area**: `src/example.py`
<!-- jumpyspec:field debt.severity -->
- **Severity**: [medium] - Medium
<!-- jumpyspec:field debt.state -->
- **Status**: [ ] To do
<!-- jumpyspec:field debt.story -->
- **Linked story**: -
<!-- jumpyspec:field debt.index -->
- **Index**: [00_tech_debt.md](00_tech_debt.md)
~~~

Sections, each preceded by its semantic marker; labels may be translated on request:

- Context (`document.context`): where debt occurs, why it exists, current pattern; code examples when useful.
- Impact (`debt.impact`): maintainability, risk, future evolution.
- Remediation options (`debt.options`): `| # | Pattern | Pros | Cons |`.
- Recommended fix (`debt.recommendation`): choice, reasons, technologies, and whether one intervention or several stories are appropriate.
- Notes (`debt.notes`): constraints and cross-references.

Other sections, such as closure or dated reviews, may be added without a marker.

For large debt describe decomposition and existing story IDs; for small debt describe the single intervention needed.

## Promotion and resolution

Set the linked story in both registry and detail and change the state to `[>]` in both. Create/update the story and synchronize planning through their available skills. Keep debt and work backlogs separate. `[>]` also covers debt absorbed by another story or debt; it always names the linked story. It does not mean that work started, that the debt is resolved, or that it can be archived: progress follows the story. Only after verifying the resolution set `[x]` in registry/detail, except for evergreen debt, which stays `[e]`, and retain the historical row.

## Evergreen

Explicitly set `[e]` in registry and an existing detail; simple items may stay registry-only. Add the evergreen entry (`[e] Evergreen (always open)`) at the end of the status list before notes. `--add --evergreen` initializes both states and adds a missing legend entry, preserving rows and notes. Later additions leave existing evergreen debt unchanged. A completed intervention does not make evergreen debt resolved/archivable. Removing classification requires an explicit request and matching states.

## Archival

Use `project-archive` when available:

1. Verify resolution; exclude evergreen debt if either registry or detail says `[e]` even if the other says `[x]`.
2. Move only the detail into `_archive/tech_debt/TD-NNNN.md` relative to project docs.
3. After success change the registry marker to `[a]` and link to `../_archive/tech_debt/TD-NNNN.md`.
4. Keep detail `[x]` and change its index link to `../../_tech_debt/00_tech_debt.md` when present.
5. Add a missing archived legend entry before explanatory notes without changing other rows or recreating active details.

Registry-only resolved debt stays `[x]`: never create a detail to archive it. New registers include archived status; existing registers get that legend entry during archival. The scaffold does not restore/synchronize archived details.

New rows go at the end of the register table before subsequent notes/sections/tables. Invalid semantic declarations, documents that are not managed, or invalid separators abort before detail creation or registry changes.

## Scaffold invocation

Invoke the skill-local `scripts/scaffold_tech_debt.py` directly using its absolute installed path and the target `--project-root`; do not ask the PO to run a routine command.

Arguments: project code; `--add` (requires area/description); `--evergreen` (requires add); area; description; severity key (`high`/`medium`/`low`, default `medium`); title (defaults to description); linked story (defaults to `-`); author (defaults to Claude); project root, or `--docs-root` for a nested layout (the directory containing the project folder); `--language` (ISO 639-1 code of the text, default: the project's language, else `en`); explicit `--force` replacement only.

Write descriptions in the language recorded in `language:`. Preserve user-supplied descriptions, paths, and domain terminology verbatim.
