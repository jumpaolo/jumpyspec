---
name: project-story-planning
description: Maintain the project story registry planning.md and optional execution_plan.md, synchronize states, manage evergreen/reopened/suspended stories, and propose or validate upcoming delivery priorities.
---

# Project Story Planning

`planning.md` is authoritative for stories and states. The optional `execution_plan.md` beside it orders useful next deliveries. Tasklists describe remaining work; decision logs record choices.

Use for registry creation/synchronization, explicit evergreen/suspension/resumption, execution priorities, or selecting the next activity. Story documentation belongs to `project-story-docs`; individual task status belongs to `project-story-delivery`.

## Language and execution

Templates are in English. The header line `language:` records the language of the document text as an ISO 639-1 code (two lowercase letters, such as `en`, `it`, `de`): pass `--language <code>`, or omit it to keep the language of the project's existing documents (English for a new project). Write the prose in that language; keep template headings, field names and state labels in English unless the user asks to translate them, since the markers stay the same either way. Do not translate existing documents automatically. Preserve existing documents and structural fields; the scripts read only the markers.

Resolve this skill's absolute installed directory separately from the target project:

~~~bash
skill_dir="<absolute-directory-of-this-skill>"
project_root="<absolute-target-project-root>"
python3 "$skill_dir/scripts/update_planning.py" APP-DEMO --project-root "$project_root" --language en
~~~

For nested documentation roots, pass an absolute `--docs-root` containing project directories. `--author` applies to creation and defaults to `JumpySpec` for both registries and execution plans. Use an explicitly provided attribution or a known public agent name. Never infer the author from Git configuration or use a personal email address. The script reads active and archived stories, preserves existing descriptions/dependencies and surrounding text, reports orphan rows, and adds missing state legends without duplicating markers.

New scaffolds use semantic IDs independent of translated labels. Read the [document contract](references/document-contract.md) before changing structural headings, fields, or tables. Preserve IDs and schema metadata. A document whose header does not declare `document-schema: jumpyspec.document/v1` is not managed: the scripts neither read nor change it.

## Registry workflow

1. Validate the project code against `^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*$` (explain it to users in plain words with examples, not as a pattern) and locate the actual existing project docs directory.
2. Run the local registry updater, using the explicit docs root where needed.
3. Verify manually maintained descriptions/dependencies survive, including archived, evergreen, reopened, and suspended rows. Refine newly introduced descriptions/placeholders when needed.
4. Report rows without a matching active/archive directory; preserve their state rather than guessing closure.
5. If an execution plan exists, the same command aligns states, removes closed/archived rows, conservatively renumbers, and retains one reciprocal link. Use the real `--updated-by` identity for actual plan changes, `--dry-run` for a diff, or `--check` without writing.
6. Propose a justified position for newly unranked stories; the script does not choose ranking. Format or coverage failures prevent both files from being written.
7. Verify the meaning of next delivery and conditions against current sources; mechanical synchronization does not update those meanings.

## Optional execution plan

Read [the execution-plan reference](references/execution-plan-reference.md) for order, metadata, conditions, proposals, and selection. Do not create an absent plan during ordinary registry synchronization.

Preserve PO order and manual content. Before creating the plan, reordering it, or placing a story in it, show the proposed order with the reason for each position and the next deliveries, and wait for the PO's approval; a request such as "prepare a plan" asks for that proposal, not for its approval. A new position requires a justified visible proposal; surface missing information. Do not infer priorities from IDs/states or turn every historical registry dependency into a whole-story closure requirement.

For “continue with the plan”, reread planning, remaining tasks, and decisions for candidates in priority order, including relevant archive evidence. Select the first useful delivery verified as executable. Skip suspended work, unmet prerequisites, and work assigned to other teams, explaining why. `[~]` alone proves no assignment. Select a concrete task for evergreen work. Before editing use the relevant skill; implementation uses delivery. Explicit PO order takes precedence after prerequisite checks. Do not start/assign another team or infer authorization for resumption, domain choices, paid generation, services, migrations, seeds, or other separately authorized actions. If nothing is executable, present blockers and the needed choice.

## Synchronization point after an event

Complete the event's owning workflow first. After delivery/closure, archival, reopening, suspension, or explicit resumption, invoke this skill when a plan exists:

~~~bash
python3 "$skill_dir/scripts/manage_execution_plan.py" APP-DEMO --docs-root "<absolute-docs-root>" --mode sync --updated-by "Codex" --dry-run
~~~

Review the diff, apply the authorized change without `--dry-run`, update next-delivery/condition meanings where needed, and validate. This command uses consolidated registry states; it does not reaggregate tasks or write archives. An unranked new/reopened story requires a justified proposal without undoing its event or falsely declaring alignment. Reread sources after external changes; scripts do not observe other teams automatically.

## Special story states

- `[e]` Evergreen: set only on explicit request in the registry, creating a missing row via synchronization first and adding a missing legend entry. It remains open with empty/missing/resolved tasks, cannot be archived, and cannot satisfy whole-story closure. Remove classification only explicitly, then reaggregate.
- `[r]` Reopened: set by the reopening workflow; retain even with old resolved tasks until delivery explicitly starts work and changes it to `[~]`. Never put `[r]` on tasks.
- `[s]` Suspended: explicit user-requested pause of started work, not inferred from inactivity, blockers, or open decisions. Keep the active directory and all task states. Preserve during synchronization regardless of tasks. It is neither completed nor archivable and does not satisfy closure dependencies. Explicit resumption changes it to `[~]` and synchronizes; delivery does this at actual resumption, even for an already-in-progress task. Do not use `[r]` or a task-level `[s]`.

Registry-only classifications are not recoverable from tasklists if their rows are lost.

## Reference map and rules

- `references/story-planning-reference.md`: registry schema, aggregation, and preservation.
- `references/execution-plan-reference.md`: priorities, dependencies, selection, and plan metadata.
- `scripts/update_planning.py`: registry plus optional existing-plan synchronization.
- `scripts/manage_execution_plan.py`: explicit plan create/sync/validate/show.

For ordinary active stories: no started/resolved tasks gives `[ ]`; some started/resolved work with remaining tasks gives `[~]`; all resolved gives `[x]`. `[>]`/`[-]` count as resolved; `[!]` keeps work open.

Archive location determines story `[a]`, not archived task markers. An active/archive duplicate or an evergreen/reopened/suspended row pointing to an archive is an error: preserve visibility and stop without writing. Unknown tables, invalid rows, or duplicate story IDs also prevent writes.

This skill reads archives but does not move them; use `project-archive` for that. Do not update tasklists or scaffold stories here.
