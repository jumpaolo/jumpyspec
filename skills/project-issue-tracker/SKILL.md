---
name: project-issue-tracker
description: Maintain project issues under _issues, including ISS-NNNN allocation, triage, evidence, links, duplicates, resolution, verification, and archived history. Use project-archive to move closed issues.
---

# Project Issue Tracker

Track observable issues separately from stories, tasks, and technical debt. Use for registry initialization, registration, triage, diagnosis, state/evidence updates, related work, closure, and archived lookup.

Use `project-archive` for requested archival when available. Tracking handles registration/triage; archival moves documents and adjusts links without changing the terminal outcome. Code, planning, and tasklist edits require a distinct user request and their relevant skill.

## Language and execution

Templates are in English. The header line `language:` records the language of the document text as an ISO 639-1 code (two lowercase letters, such as `en`, `it`, `de`): pass `--language <code>`, or omit it to keep the language of the project's existing documents (English for a new project). Write the prose in that language; keep template headings, field names and state labels in English unless the user asks to translate them, since the markers stay the same either way. Do not translate existing documents automatically. Preserve technical identifiers, filenames, markers, and structural fields, and do not translate existing evidence or domain/UI copy.

Resolve the absolute installed skill directory separately from the target project:

~~~bash
skill_dir="<absolute-directory-of-this-skill>"
project_root="<absolute-target-project-root>"
python3 "$skill_dir/scripts/scaffold_issues.py" APP-DEMO --project-root "$project_root" --language en
python3 "$skill_dir/scripts/scaffold_issues.py" APP-DEMO --project-root "$project_root" --language en --add --title "Example filter does not refresh the list" --area "Frontend" --origin "Synthetic scenario" --story APP-DEMO-001 --task F01T01
~~~

Use the configured Python >=3.12 interpreter. The scaffold creates missing registry structures, allocates max(existing issue IDs) + 1 across registry, active files, and archived details, then adds a detail/row without overwriting existing details or archives. For nested layouts pass an absolute `--docs-root` pointing to the directory containing the project. Set `--author` to an explicitly provided attribution or a known public agent name. It defaults to `JumpySpec`. Never infer the author from Git configuration or use a personal email address.

New scaffolds use semantic IDs independent of translated labels. Read the [document contract](references/document-contract.md) before changing structural headings, fields, or tables. Preserve IDs and schema metadata. A document whose header does not declare `document-schema: jumpyspec.document/v1` is not managed: the scripts neither read nor change it.

## Workflow

1. Identify the project root and validate project code.
2. Use this skill's scaffold for initialization/registration; never allocate IDs manually.
3. Fill the detail using `references/issue-tracker-reference.md`, separating facts, hypotheses, and open decisions. Keep the marked standard sections; when adding a diagnosis, precede it with its `issue.diagnosis` marker.
4. Update detail and registry row together for state, severity, relationships, and outcome changes. `[ ]` To do means corrective work has not started, even after confirmation/reproduction. `[~]` In progress requires actual corrective work; confirmation, assignment, and planning alone are insufficient. Retain confirmation and its evidence in triage.
5. Choose the documentary triage outcome: confirm, request verification, absorb into a story/TD, reject, or duplicate.
6. Link an existing TD only for a structural deficiency identified by analysis, or create one on a distinct user request. Never turn issues into TDs automatically.
7. Mark `[x]` only after documented final verification; a commit, patch, or claimed fix alone is insufficient.
8. For duplicates use `[-]`, identify the canonical issue, and preserve symptoms/evidence without deleting row/file.
9. For `[a]` follow the index link and verify the archived detail's terminal `[x]`/`[-]`. This difference is intentional; do not synchronize markers to match. Reopening or restoring archived work requires a separate request.

## Contextual compatibility

Read detail, registry, triage, and evidence before updating an older issue. A historical `[~]` whose register legend gives it another meaning (for example Confirmed) becomes `[ ]` To do if work has not begun, or `[~]` In progress if correction actually started. With insufficient context, report uncertainty and preserve the old state; never infer progress from the marker alone.

No general migration. Update only the selected registry/detail pair and retain evidence. A new legend must not silently reinterpret historical rows: mixed registries retain the historical legend and explicitly list IDs using the new convention.

After assessing context, `scripts/update_issue_status.py` can apply `--work-state not-started` or `started` with supporting `--context`. `unknown` reports uncertainty without writing. The helper does not infer prose semantics or manage other states/archives; use the documented workflow for those.

## References and rules

- `references/issue-tracker-reference.md`: registry/detail schema, states, compatibility examples, and synchronization.
- `scripts/scaffold_issues.py`: deterministic registration.
- `scripts/update_issue_status.py`: one explicitly assessed active issue.
- Canonical registry: `<project-docs>/_issues/00_issues.md`. Details live in `_issues/` or `_archive/issues/`.
- IDs are progressive project-global four-digit values, never reused after closure, duplication, or archival, including archive-only details.
- Do not invent severity, cause, reproduction, or verification; declare missing evidence.
- Links do not imply ownership or authorize changes to their targets.
- Do not automatically create/update TDs, stories, planning, tasklists, or code. A distinct user request uses the relevant skill and preserves cross-references.
- Prefer incremental updates and retain useful history.
