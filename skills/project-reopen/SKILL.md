---
name: project-reopen
description: Reopen a closed or archived project story, returning it alongside active stories and setting [r] Reopened in planning without changing task states.
---

# Project Reopen

Reopen stories on user request. Move archived stories from `_archive/stories/<story-code>/` back to `<story-code>/` relative to the actual project docs directory, normally `_docs/<project-code>/`. In nested layouts use the directory containing the project planning, not the repository root. Preserve the entire story, name, and ID.

Follow established project documentation language or an explicit scoped user request; agree it once if unknown/conflicting. Preserve existing language, structural fields, filenames, and markers.

## Workflow

1. Identify project/story; clarify IDs ambiguous across projects before moving. Read planning and available documents to distinguish closed from open. Do not remove `[e]`: an open evergreen story needs no reopening, and an archived evergreen story is inconsistent.
2. Locate the story:
   - Archived: prepare to move beside active stories. Never overwrite/merge an active directory or symlink; report collision without changing planning.
   - Active `[x]`: reopen through planning without moving.
   - Active with planning still `[a]` and absent from archive: complete an interrupted reopening by setting `[r]`.
   - Active `[r]`: report already reopened, without duplicate rows.
   - Active `[ ]`, `[~]`, or `[e]`: already open; preserve state.
   - `[s]`: explicit resumption belongs to planning/delivery when available; do not move or convert to `[r]`.
   - Missing at both locations: report missing source without creating a story or changing state.
3. Prepare the planning row before moving. If file/row is missing, use `project-story-planning` when available to reconstruct it from the current location while preserving existing rows/notes. Otherwise add only the required row:

   ~~~markdown
   | Status | Story | Short Description | Depends On |
   | --- | --- | --- | --- |
   | [a] | APP-DEMO-001 | Story description | - |
   ~~~

   Initial state is `[a]` for an archived story, `[x]` for an active closed one. Derive description/dependencies from documents; use “To be defined.” and `-` if unavailable. A new planning uses `# Planning` and a status legend covering `[ ]`, `[~]`, `[x]`, `[a]`, `[e]`, `[r]`, `[s]`. Do not rewrite other tables or prose. Clarify ambiguous formats before moving.
4. If archived, move the whole directory and verify the source is gone and all files exist at the active destination.
5. Only after a successful move, or for an already active closed story, set its planning row to `[r]`. Preserve description/dependencies. Add the reopened legend entry (`[r] Reopened`) at the end of the existing status list before notes, if missing; preserve surrounding text.
6. Report final path/state. Distinguish a successful move from a failed planning update and complete missing updates where possible. Reopening is incomplete until `[r]` is set.
7. If an execution plan exists, invoke the available planning skill's reopening synchronization point. Agree a justified position with the PO; never automatically restore an old priority or append it. If unavailable or unranked, report pending alignment while preserving `[r]` and task states. This does not start work or resume `[s]`.

## Meaning of reopened

`[r]` means reopened and awaiting actual work. Planning preserves it even when old tasks are completed; synchronization alone does not select `[x]` or `[~]`. Subsequent delivery may update analysis/tasklist and explicitly changes `[r]` to `[~]` when a task actually starts. Reopening itself starts no task.

## Boundaries

Do not reset/reopen old tasks or change story overview, analysis, tasklist, decisions, attachments, or dates. Evergreen classification is a separate choice. Do not alter TD/issue registries, changelog, or other stories; this workflow does not reopen TDs. Do not create copies, ZIPs, or replacement IDs. Do not stage/commit Git changes.

Preserve existing `document-schema` metadata and `jumpyspec:section`, `jumpyspec:field`, `jumpyspec:table`, and `jumpyspec:note` comments when editing or moving documents. Do not add a schema declaration or markers to a document that is not managed as a side effect of this workflow.
