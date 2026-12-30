# Delivery reference

## Minimum inputs

Before delivery, the story must have `00_overview.md`, `01_analysis.md`, and `02_tasklist.md`. If missing, use `project-story-docs`.

## Operating flow

### Task selection and intervention plan

Identify a phase or task. Avoid parallel tasks without a clear reason. If the task does not exist, agree its addition with the product owner first.

Before editing, explain the change, affected files/areas, risks, and dependencies.

### Tasklist updates

- `todo` → `[ ]`.
- `in_progress` → `[~]`.
- `done` → `[x]`.
- `moved` → `[>]`.
- `cancelled` → `[-]`.
- `open_decision` → `[!]`.

Mark in progress when starting, completed only after verification, moved when split/moved to another story, cancelled when no longer applicable, and open decision when clarification is still needed. Add a commit reference only after the commit exists.

~~~markdown
<!-- jumpyspec:table story.tasks.F01 state,task,description,dependencies,commits -->
| Status | Task | Description | Depends On | Commit |
| --- | --- | --- | --- | --- |
| [ ] | F01T01 | Task description | - | - |
~~~

The script changes only rows of the marked task tables and finds the task by the exact code in its Task column, whatever its form. If the tasklist structure is invalid (see `document-contract.md`), it reports the error and leaves the file unchanged. Marker and commit updates preserve document language and other cells. Resolve the script from its installed skill and pass the target tasklist's absolute path.

### Implementation and verification

Use the [overview retirement rule](document-contract.md#retiring-overview-entries)
for R, C and AC. Only a separate `[retired]` token immediately after a code
marks a retired entry. Check coverage against active entries. Resolve
historical references against the full list and flag affected existing
tasks for review before changing their scope or status.

Stay within the task; avoid unrelated changes and large out-of-scope refactors. Check formal and syntactic validity and relevant executable tests. If checks cannot run, state that explicitly.

### Open questions and decisions

Compare the task outcome with the story analysis and decision log before
completion. In `01_analysis.md`, mark an affected question `[resolved]` when
it is fully answered and reference the task or decision that resolved it.
Keep partially answered questions `[open]` and record what is still missing.

In `03_decision.md`, record actual choices confirmed by the product owner,
or choices made by the agent under explicit delegation. Use the story
documentation skill when available and preserve the decision format,
including `Decided by`. If a choice required by the task is still pending,
record the blocker and keep the task open.

For example, if `F01T01` resolves `PA01` through verified implementation
and the product owner confirms `D01` for `PA02`, link those questions to
`F01T01` and `D01` respectively. A third question still awaiting an answer
stays `[open]`.

### Handoff

Before a commit:

- For the last task and an existing changelog, invoke `project-changelog` in `propose` mode, show the diff, and follow its confirmation rules.
- Do not create a missing changelog or let its absence block closure.
- Explain what changed, checks performed/missing, and questions still open. Report any story document updates that could not be made.
- Await product-owner review and an explicit commit request.

## Registry and execution plan

The project registry contains one row per story:

~~~markdown
| Status | Story | Short Description | Depends On |
| --- | --- | --- | --- |
| [~] | APP-DEMO-001 | Short description | - |
~~~

Aggregated status:

- `[ ]`: no tasks started or completed.
- `[~]`: at least one started/completed task, but unresolved tasks remain.
- `[x]`: all tasks completed.
- `[>]` and `[-]` count as resolved tasks for aggregation.
- `[!]` keeps the story in progress until its decision is resolved.

The task updater does not synchronize `planning.md`. Use the independent `project-story-planning` skill when available.

If `execution_plan.md` exists, apply the planning skill's synchronization point after delivery, closure, or explicit resumption. Align the registry first; inspect sources for next delivery and conditions, preview the diff, then validate. Do not rewrite these meanings through the task updater. Report whether the plan was verified or alignment remains pending.
