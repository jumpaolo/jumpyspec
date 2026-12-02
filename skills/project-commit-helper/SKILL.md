---
name: project-commit-helper
description: Prepare or validate project commit messages and explicit git add/commit commands, classify technical scope, and associate changes with FxxTyy tasks without executing commits automatically.
---

# Project Commit Helper

Prepare commits following repository conventions. Use for a story or general project activity, technical scope selection, message validation, task references, and a single-execution `git add ... && git commit ...` command. Technical implementation belongs to delivery or the normal development workflow.

## Quick start

Resolve this skill's installed directory and inspect the target repository separately:

~~~bash
skill_dir="<absolute-directory-of-this-skill>"
python3 "$skill_dir/scripts/build_commit_command.py" --story-code APP-DEMO-001 --scope SCRIPT --title "Validate input identifiers" --file scripts/example.py --entry "F01T01:Validate identifiers before writing"
~~~

The script prints a reviewable command and performs no Git operations. File arguments belong to the target repository; execute the resulting command there only when authorized.

## Workflow

1. Verify a story or activity consistent with the commit and that every selected file is in scope.
2. Choose the subject code: `[*]` for entirely general work, including work on a story branch; do not infer a story code. Use the actual story code when at least one description references tasks. Mixed general/task entries also use that story code.
3. Classify scope: `FE`, `BE`, `INFRA`, `SCRIPT`, `DB`, `CI`, `TEST`, or `DOCS` for one area. Use `*` only for at least two atomic, dependent scopes that cannot form coherent separate commits; otherwise prepare separate commits.
4. Subject: `<story-code|[*]> - [@<scope|*>] <title>`.
5. Add descriptions: general `- [#] ...`; one task `- [#F01T01] ...`; multiple tasks `- [#F01T01, #F01T24] ...`. For `*` prefix each entry with its specific scope, e.g. `- [@SCRIPT][#F01T01] ...`.
6. When the product owner authorizes execution, use one execution containing `git add` and `git commit`.

## References and rules

- `references/commit-helper-reference.md`: exact format and examples.
- `scripts/build_commit_command.py`: command generation only.
- Commit messages are always English, independently of project document language.
- Preserve unrelated work; select explicit files and never force ignored files.
- Do not run Git commands without explicit product-owner approval. Honor authorization already given for the agreed scope.
