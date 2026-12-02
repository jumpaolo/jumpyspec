---
name: project-archive
description: Archive already closed project stories, technical debt items, or issues under _archive/stories, _archive/tech_debt, or _archive/issues, updating [a] and the relevant registry links.
---

# Project Archive

Archive closed work by moving its documents and marking the relevant registry `[a]`. An archive request authorizes these moves and targeted state/link updates; it does not close open work.

Follow the project's documentation language or an explicit scoped user request. If unknown/conflicting, agree it once. Preserve existing language, names, identifiers, markers, and metadata rather than translating archived content.

## Locations

Find the actual project documentation directory, normally `_docs/<project-code>/`. Preserve nested/custom layouts such as `_docs/<area>/<project-code>/`. The archive belongs to that same project directory.

| Item | Source relative to project docs | Destination |
| --- | --- | --- |
| Story | `<story-code>/` | `_archive/stories/<story-code>/` |
| Technical debt | `_tech_debt/TD-NNNN.md` | `_archive/tech_debt/TD-NNNN.md` |
| Issue | `_issues/ISS-NNNN.md` | `_archive/issues/ISS-NNNN.md` |

Move a whole story folder, including attachments and subdirectories. For TDs/issues move only the detail file; retain the single registry in its active location. Registry-only TDs remain `[x]`, registry-only issues retain their terminal state: report the missing detail without creating one. Never move the entire TD/issue directory.

## State and links

- Stories: after moving, change only their planning row's status to `[a]`; preserve description, dependencies, and all archived task states.
- TDs: retain the registry row, change status to `[a]` and detail link to `../_archive/tech_debt/TD-NNNN.md`. The detail remains `[x]` Resolved; its index link, when present, becomes `../../_tech_debt/00_tech_debt.md`.
- Issues: retain the row, change its marker to `[a]` and ID link to `../_archive/issues/ISS-NNNN.md`. The detail remains `[x]` Resolved or `[-]` Rejected / duplicate, preserving verification, reason, and canonical reference. Its index link becomes `../../_issues/00_issues.md`. See [the issue reference](references/issue-archive-reference.md) for other affected links.
- If missing, add the archived legend entry at the end of the status list, before explanatory notes, using the document's language. Preserve surrounding text and other tables. In the issue registry, add one `[a]` row to the status legend table rather than converting it to a list.
- If a registry or row is missing, report the update not performed. Do not invent metadata or scaffold it during archival. Planning can be reconstructed through `project-story-planning` when separately requested and available.
- Archive location determines story `[a]` during planning synchronization. Historical TD/issue rows remain, and IDs stay reserved, including issue details found only in the archive.

## Workflow

1. Identify the project and requested items. For “archive all closed work”, inspect only that project's active items, excluding its archive. Clarify an ID ambiguous across projects before moving it.
2. Verify closure from available sources:
   - Exclude evergreen stories and TDs `[e]` even when individual tasks/fixes are complete. Removing evergreen classification requires a distinct explicit request before normal closure criteria apply.
   - Exclude reopened stories `[r]` and suspended stories `[s]`; old resolved tasks do not close them.
   - Read story tasklists and any planning row. A standard story is closed when all tasks are resolved (`[x]`, `[>]`, `[-]`); `[ ]`, `[~]`, `[!]` remain open. An empty tasklist proves nothing.
   - For active TDs, check `[x]` in detail and registry when present. A promoted or absorbed TD `[>]` is not closed: skip it until its resolution is verified and marked `[x]`. An archived TD with index `[a]` and detail `[x]` is consistent and needs no new move. The same archive-location distinction applies to closed story tasks.
   - For issues, `[x]` requires documented final verification; `[-]` requires a reason and canonical issue for duplicates. These are the only terminal outcomes. Absorbed/planned `[>]` does not establish resolution; `[ ]`, `[!]`, `[~]` remain open. Do not choose the archivable state when active index and detail disagree.
   - Respect explicit project conventions. If documented states are missing, an explicit user declaration that the items are closed is sufficient. Clarify conflicting/uncertain cases while progressing with definitely closed items.
3. Verify the source and final destination. Never overwrite an occupied destination, including a symlink, merge folders, or invent alternative names. If only the archive exists, report it already archived and finish only missing state/link updates. If both exist, report a collision without changing state. For issues prepare the link-destination map before moving, especially a related batch.
4. Create only necessary destination directories and move each verified source directly with available tools.
5. Update states/links only after a successful move. Never mark an active item `[a]`. Do not run full planning synchronization merely to change one row.
6. Verify source removal, destination contents, states, and updated TD/issue links. Preserve all content outside the allowed edits. Report moves, updated states, skipped items, and reasons. If a move succeeds but an update fails, report the results separately and complete missing updates where possible; do not claim full completion with unresolved errors.
7. After archiving stories, if an execution plan exists, use the available `project-story-planning` skill to synchronize against the already updated registry: remove closed/archived rows, conservatively renumber, and validate. Do not duplicate ranking or reaggregate every tasklist to change one archived row. Report pending plan alignment separately without undoing completed archival.

## Boundaries

- Keep names, IDs, and internal structure. Allowed edits are index states/legends, the specified TD links, and affected issue link destinations. Do not update dates, changelog, or other metadata.
- Do not invoke closure or promotion workflows as a side effect.
- Do not create archive copies, ZIPs, summaries, or extra indexes.
- External plan synchronization does not expand permitted edits to archived content.
- Do not archive open/evergreen items or entire TD/issue folders. Do not stage or commit Git changes.

Preserve existing `document-schema` metadata and `jumpyspec:section`, `jumpyspec:field`, `jumpyspec:table`, and `jumpyspec:note` comments when editing or moving documents. Do not add a schema declaration or markers to a document that is not managed as a side effect of this workflow.
