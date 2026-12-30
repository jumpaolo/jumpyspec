---
name: project-story-delivery
description: Implement a phase or task of an already documented project story, update task status, verify the work, and prepare the product-owner handoff.
---

# Project Story Delivery

Manage delivery for an existing story under `_docs/`. Use this skill to choose a task, align the work before coding, update the tasklist, verify delivery, and prepare review. For initial story documentation use `project-story-docs`.

## Quick start

Resolve this skill's absolute installed directory separately from the target project:

~~~bash
skill_dir="<absolute-directory-of-this-skill>"
project_root="<absolute-target-project-root>"
python3 "$skill_dir/scripts/update_tasklist_status.py" "$project_root/_docs/APP-DEMO/APP-DEMO-001/02_tasklist.md" F01T01 --status in_progress
~~~

After verification, use `--status done`; append an actual commit with `--add-commit <sha>` only once it exists. Use `project-story-planning`, when available, for registry synchronization.

## Workflow

1. Select one phase or task unless there is an explicit, justified exception.
2. Read at least the overview, analysis, and tasklist. Consult the decision log for choices that affect the selected work.
   Exclude retired overview entries from new work and active coverage. Preserve historical references.
3. Explain the intended changes, affected areas, and dependencies before editing code.
4. Mark the selected task in progress. For a reopened `[r]` or suspended `[s]` story, an explicitly authorized start/resumption also changes only its planning row to `[~]`, even if the task was already in progress. Later synchronization resumes aggregation.
5. Implement only the work needed for the selected task.
6. Verify formal validity, syntax, and executable checks appropriate to the change.
7. Before marking the task completed, [update the affected open questions and decisions](references/story-delivery-reference.md#open-questions-and-decisions). Mark it completed only after the minimum checks pass or missing checks are justified.
8. If the project registry exists and `project-story-planning` is available, synchronize it. If an execution plan also exists, apply its synchronization point: check the next delivery and conditions against current sources, show the diff, and validate. Task status alone does not establish plan alignment. If unavailable or unsuccessful, report pending alignment; do not duplicate the planning workflow or rewrite ranking.
9. Only when completing the last story task and a changelog already exists, invoke `project-changelog` in `propose` mode before handoff. Show its diff and follow that skill's confirmation rules. Do not create a missing changelog or block closure because one is absent.
10. Hand off the outcome for functional/document review and the product owner's commit decision.

## Reference map

- `references/story-delivery-reference.md`: status conventions, verification, and handoff.
- `scripts/update_tasklist_status.py`: deterministic task and commit-column updates.
- `references/document-contract.md`: marked task tables and how their structure is validated.

## Operating rules

- Follow the agreed project documentation language or an explicit scoped user request. If unknown/conflicting, agree it once. Preserve existing documents, filenames, markers, and structural fields; do not translate them automatically.
- Keep the work within the chosen task. Explain new dependencies or blockers.
- An evergreen `[e]` story remains open even after all tasks complete. Do not remove evergreen classification or archive it automatically.
- Reopening `[r]` preserves old task states. Add/update only work necessary for the resumption.
- Suspension `[s]` preserves task states. Document edits and synchronization do not resume the story; an explicit request is required.
- Plan selection alone does not authorize resuming `[s]`. Check prerequisites, decisions, and current assignments. `[~]` alone does not identify another team.
- Do not depend on another skill's scripts. Use the available planning skill for aggregation.
- Changelog work is conditional on the last task and an existing changelog; do not alter released versions through this workflow.

Preserve existing `document-schema` metadata and `jumpyspec:section`, `jumpyspec:field`, `jumpyspec:table`, and `jumpyspec:note` comments when editing or moving documents. Do not add a schema declaration or markers to a document that is not managed as a side effect of this workflow.
