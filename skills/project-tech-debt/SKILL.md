---
name: project-tech-debt
description: Create and maintain project technical debt under _docs, including the 00_tech_debt.md registry, TD-NNNN details, remediation options, evergreen items, and archived history.
---

# Project Tech Debt

Manage `_docs/<project-code>/_tech_debt/`. Use for registry initialization, debt registration/analysis, story promotion, and explicit evergreen classification. For story documents use `project-story-docs`; for aggregate story planning use `project-story-planning`.

## Language and execution

Templates are in English. The header line `language:` records the language of the document text as an ISO 639-1 code (two lowercase letters, such as `en`, `it`, `de`): pass `--language <code>`, or omit it to keep the language of the project's existing documents (English for a new project). Write the prose in that language; keep template headings, field names and state labels in English unless the user asks to translate them, since the markers stay the same either way. Do not translate existing documents automatically. Explicit scoped user requests take precedence. Preserve identifiers, filenames, markers, and structural fields.

Resolve the absolute installed skill directory separately from the target project. Use the configured project interpreter (Python >=3.12) and an absolute project root:

~~~bash
skill_dir="<absolute-directory-of-this-skill>"
project_root="<absolute-target-project-root>"
python3 "$skill_dir/scripts/scaffold_tech_debt.py" APP-DEMO --project-root "$project_root" --language en
python3 "$skill_dir/scripts/scaffold_tech_debt.py" APP-DEMO --project-root "$project_root" --language en --add --area "src/example.py" --description "Duplicated validation in example handlers" --severity medium
~~~

For nested layouts such as `_docs/<area>/<project-code>/` pass an absolute `--docs-root` pointing to the directory containing the project. Use `--add --evergreen` for an explicitly requested always-open item. Optional title and linked story use `--title` and `--story`. Set `--author` to an explicitly provided attribution or a known public agent name. It defaults to `JumpySpec`. Never infer the author from Git configuration or use a personal email address.

The scaffold validates the project code, creates a missing registry, allocates the next ID from active details, every registry row, and archived details, then creates a detail and inserts its row inside the register table before trailing notes/sections. It preserves existing rows and archives.

New scaffolds use semantic IDs independent of translated labels. Read the [document contract](references/document-contract.md) before changing structural headings, fields, or tables. Preserve IDs and schema metadata. A document whose header does not declare `document-schema: jumpyspec.document/v1` is not managed: the scripts neither read nor change it.

## Workflow

1. Validate the project code against `^[A-Z][A-Z0-9]*(?:-[A-Z0-9]+)*$` (explain it to users in plain words with examples, not as a pattern) and locate its existing documentation root.
2. Use this skill's scaffold for initialization or `--add`; do not allocate IDs manually.
3. Fill context, impact, remediation alternatives, and recommendation using `references/tech-debt-reference.md`, keeping the marked standard sections.
4. For large debt explain a split into stories; for small debt describe one sufficient intervention. The choice among remediation options belongs to the product owner: recommend one and ask before recording it in a promoted story.
5. When scheduled, set the linked story and the state `[>]` Promoted / absorbed in registry/detail, and align planning through the available planning skill. `[>]` means neither started work nor resolution: progress follows the story. Use the story documentation skill to create/update story documents when needed.
6. After verifying the resolution set `[x]` in registry/detail, except evergreen `[e]` items, which remain open after individual fixes.
7. For requested archival use `project-archive` when available: move only the detail, retain the registry row with `[a]` and its archive link, and preserve detail `[x]`.

## References and invariants

- `references/tech-debt-reference.md`: metadata, registry, details, states, and archival.
- `scripts/scaffold_tech_debt.py`: deterministic scaffold/registration.
- `scripts/preview_debt_options_migration.py`: review a patch for active and archived v1 details with an unmarked options table before applying changes.
- Keep `_tech_debt/`, `00_tech_debt.md`, `TD-NNNN.md`. IDs are progressive four-digit values and never reused, even for archived or registry-only items.
- Debt backlog and story work backlog remain separate.
- Prefer incremental updates; simple debts may remain registry-only. Create details for analysis, alternatives, or technology choices.
- Set `[e]` only on request in registry and an existing detail. Add its legend entry before notes; do not create a detail just for this classification.
- Preserve evergreen status during updates. Individual fixes neither close nor make it archivable. Removing the classification requires an explicit request and matching registry/detail states.
- `[a]` is reserved for registry rows whose details actually moved. Registry-only resolved items stay `[x]`. Preserve archived rows/links/IDs and never recreate active archived details.
- An unrecognized table header/separator prevents both registry mutation and new detail creation.
- Archival changes only the registry detail link to `../_archive/tech_debt/TD-NNNN.md` and the detail index link to `../../_tech_debt/00_tech_debt.md`, retaining other content.
