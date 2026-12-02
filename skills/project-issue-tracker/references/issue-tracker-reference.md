# Issue tracking reference

For new documents, preserve the semantic IDs described in the [document contract](document-contract.md). Visible labels come from English templates and may be translated on request; identifiers and declared column order remain stable. A document whose header does not declare `document-schema: jumpyspec.document/v1` is not managed: the scripts neither read nor change it.

## Location and identifiers

Active registry/details: `_docs/<project-code>/_issues/00_issues.md` and `ISS-NNNN.md`. Archive details: `<project-docs>/_archive/issues/ISS-NNNN.md`; keep one registry with actual links. For nested layouts pass `--docs-root` containing project folders.

Project code: `^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*$`. Issue code: `^ISS-[0-9]{4}$`. Next ID is max(registry, active files, archived details) + 1, including archive-only files. Never reuse IDs after resolution, rejection, duplication, or archival. At ISS-9999, fail without reusing values.

## States

| Marker | State | Meaning |
| --- | --- | --- |
| `[ ]` | To do | Corrective work not started, even if confirmed/reproduced. |
| `[!]` | To verify | Analysis/partial correction exists; final verification missing. |
| `[~]` | In progress | Corrective work actually started; confirmation, assignment, and planning are insufficient. |
| `[>]` | Planned / absorbed | Work belongs to an identified story, task, or TD. |
| `[x]` | Resolved | Correction and final verification complete with evidence. |
| `[-]` | Rejected / duplicate | No independent correction; retain reason/canonical reference. |
| `[a]` | Archived | Index only; archived detail retains terminal `[x]`/`[-]`. |

Typical, nonmandatory transitions: `[ ] -> [~] -> [!] -> [x]`, with rejection/duplication possible; `[ ] -> [>]` only when concrete work absorbs it.

Record confirmation and evidence in triage separately from correction progress. For resolution state what was checked, how, when, and outcome. A partial/claimed fix without conclusive verification uses `[!]`. Only `[x]`/`[-]` are terminal for archival; all other active states remain excluded.

## Severity

Critical: major blockage/data loss/immediate security risk/substantial outage. High: significant correctness/core-flow impact. Medium: incorrect behavior with a workaround or limited scope. Low: minor/cosmetic. To assess: insufficient evidence. Never infer severity from a related story/task's priority. Write it as a stable value, `[high] - High`, with the key in English and the label in the document language, in the detail and in the register.

## Registry

~~~markdown
<!--
file: 00_issues.md
project: <project-code>
date: YYYY-MM-DD
author: <author>
description: Project issue register
document-schema: jumpyspec.document/v1
-->
# <project-code> - Issue register
~~~

Sections: Purpose, Conventions, States, Register.

~~~markdown
<!-- jumpyspec:table issue.register state,id,title,area,severity,origin,links,outcome -->
| State | ID | Title | Area | Severity | Origin | Stories / tasks / TD | Outcome |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `[ ]` | [ISS-0001](ISS-0001.md) | Title | Area | To assess | Report | `APP-001`, F01T02 | Triage pending |
~~~

The row is a summary; detail holds facts, diagnosis, and verification. Escape pipes in cells. Write the text in the language recorded in `language:`; templates are English.

## Detail

~~~markdown
<!--
file: ISS-NNNN.md
project: <project-code>
origin: <origin>
date: YYYY-MM-DD
author: <author>
description: <title>
document-schema: jumpyspec.document/v1
-->
# ISS-NNNN - <title>

<!-- jumpyspec:field issue.state -->
- **State**: `[ ]` To do
<!-- jumpyspec:field issue.severity -->
- **Severity**: [unassessed] - To assess
<!-- jumpyspec:field issue.area -->
- **Area**: <area>
<!-- jumpyspec:field issue.reporter -->
- **Reported by**: <source or ->
<!-- jumpyspec:field issue.origin -->
- **Origin**: <origin or ->
<!-- jumpyspec:field issue.stories -->
- **Linked stories**: <codes or ->
<!-- jumpyspec:field issue.tasks -->
- **Linked tasks**: <codes or ->
<!-- jumpyspec:field issue.debts -->
- **Related TDs**: <links/codes or ->
<!-- jumpyspec:field issue.issues -->
- **Related issues**: <links/codes or ->
<!-- jumpyspec:field issue.index -->
- **Index**: [00_issues.md](00_issues.md)
~~~

Sections, each preceded by its semantic marker; labels may be translated on request:

- Symptom (`issue.symptom`): observed and expected behavior, no unproven cause.
- Evidence (`issue.evidence`): facts/logs/screenshots/cases, separate hypotheses.
- Reproduction (`issue.reproduction`): conditions/steps or reason not reproducible.
- Impact (`issue.impact`): users, flows, quality.
- Triage (`issue.triage`): confirmation/evidence, reproducibility, reasoned severity, ownership, correction progress, outcome.
- Diagnosis (`issue.diagnosis`): add when investigated, with confidence level, placed after triage.
- Resolution direction (`issue.resolution`): options/agreed work, without automatically changing code/backlog.
- Closure verification (`issue.verification`): criteria/evidence before `[x]`.
- Notes (`issue.notes`): references, open decisions, useful history.

Other sections, such as dated updates, may be added without a marker.

Adapt sections to the case without removing information needed for symptoms, evidence, triage, and outcome.

## Relationships

Use full story IDs, task IDs with their story where possible, existing TD links (`../_tech_debt/TD-NNNN.md`), and issue links (`ISS-NNNN.md`). Linking does not convert issues to debt or authorize editing the target. Keep index/detail aligned. Archived details link to `../../_issues/00_issues.md`; registry links to `../_archive/issues/ISS-NNNN.md`. Preserve logical destinations for canonical issues, stories, TDs, and attachments after moving.

Triage should gather environment/reproduction, observed/expected behavior, evidence/scope, reasoned severity, ownership/absorbing artifact, verification criteria, and whether/when correction started. Direct fixes remain issues until verified. Absorption uses `[>]` plus a concrete artifact. Link existing structural debt when justified; propose/create new debt only on a distinct request. Duplicates use `[-]` plus canonical reference; rejection/nonreproduction preserves attempts/evidence.

## Contextual compatibility examples

| Case | Context | Update only the selected pair |
| --- | --- | --- |
| New, unverified defect | No correction started | `[ ]` To do; complete triage. |
| New confirmed defect | Reproduced, assigned/planned only | `[ ]` To do; retain confirmation/proof. |
| Actual corrective work | Work started | `[~]` In progress; retain work evidence. |
| Historical `[~]` meaning Confirmed in the register legend | No work started | `[ ]` To do; preserve confirmation/evidence in triage. |
| Historical confirmed | Correction started | `[~]` In progress; preserve confirmation/evidence. |
| Historical confirmed | Progress cannot be established | Report uncertainty, no automatic conversion. |
| Mixed registry | One sufficiently understood issue updated | Update that pair and explicitly scope the new convention; retain other rows. |
| Other states/archive | `[!]`, `[>]`, `[x]`, `[-]`, `[a]` | Preserve existing meaning. |

A legend is not a data migration. Do not globally replace Confirmed with In progress: historical rows may never have been worked. Keep the old legend and add a note listing only IDs using the new convention. New registries apply the current convention globally. Scope notes identify issues without duplicating current state.

Scaffold initialization leaves existing registry/details/archives unchanged. Adding a new issue to an old registry retains historical legend/rows and scopes only the new ID, without evaluating other issues.

## Explicit contextual update

The agent assesses context; the local updater applies one decision to one active detail/registry pair:

~~~bash
skill_dir="<absolute-directory-of-this-skill>"
python3 "$skill_dir/scripts/update_issue_status.py" "<absolute-project-docs>/_issues/ISS-0001.md" --work-state not-started --context "Reproduced in a synthetic case; assigned but no correction started."
~~~

Use `started` only with real work evidence in context. `unknown` reports uncertainty without writing. Confirmation alone does not authorize started. Existing evidence is retained; the visible state label is not read, so record any confirmation that matters in the context. New progress assessments retain earlier ones as historical. No mass conversion, removal of proofs, changes to other states, or archive edits. A disagreeing pair requires review without choosing one source to overwrite.

Manual changes follow the same rules. Script consistency checks do not prove that an agent's semantic assessment is correct.

## Synchronization and archival

For state, severity, title, area, relationships, or outcome updates, check both detail and row:

- Progress marker/label agree; confirmation/evidence remain in triage.
- Mixed-registry scope distinguishes updated and historical issues.
- The row points to the correct detail and declared file links resolve.
- `[x]` has verification; `[-]` has a reason and canonical duplicate reference.

For `[a]`, consistency intentionally means archived detail `[x]`/`[-]`. Do not change severity, verification, or rejection reason just to match markers.

Delegate requested archival to `project-archive` when available; preserve the historical row/title/outcome/ID and one registry. A terminal registry-only issue has no file to invent/move. Use the archival workflow for collisions, link repair, and repeat operations.
