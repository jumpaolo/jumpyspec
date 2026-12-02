# Commit format reference

This skill prepares messages and commands; it does not execute them automatically.

## Subject

`<story-code|[*]> - [@<scope|*>] <title>`

Use `[*]` for entirely general work even on a story branch; do not infer a story code. Use the actual story code if any entry references one or more `FxxTyy` tasks, including mixed task/general entries.

Single scopes: `FE` frontend, `BE` backend, `INFRA` infrastructure, `SCRIPT` automation, `DB` data/migrations, `CI` pipelines, `TEST` tests only, `DOCS` documentation.

`*` requires at least two atomic dependent scopes. Use it only when coherent separate commits are not possible. `[*]` is the general activity code; `[@*]` is the multi-scope classification. They are not interchangeable.

~~~text
[*] - [@DOCS] Clarify contributor guidance
APP-DEMO-001 - [@SCRIPT] Validate input identifiers
APP-DEMO-001 - [@*] Implement profile updates
~~~

## Descriptions

Each additional `-m` contains a list entry:

- General: `- [#] <description>`.
- Single task: `- [#F01T01] <description>`.
- Multiple tasks: `- [#F01T01, #F01T24] <description>`.

All messages are English. For `[@*]` each entry must include its specific scope before the task reference:

~~~text
- [@BE][#F01T01] Expose the profile endpoint
- [@FE][#F01T02] Connect the form to the endpoint
- [@INFRA][#] Grant access to the resource
~~~

At least two distinct scopes are required. Do not repeat an entry scope for a single-scope subject.

## Selection and execution

Include only related files; do not force ignored files. The product owner must explicitly request execution. Once authorized, use `git add` and `git commit` in the same execution:

~~~bash
git add -- scripts/example.py && git commit -m "APP-DEMO-001 - [@SCRIPT] Validate input identifiers" -m "- [#F01T01] Validate identifiers before writing"
~~~

## Generator inputs

Resolve `scripts/build_commit_command.py` from this skill's absolute installed directory. The printed file paths are relative to the target repository, where the authorized command will run.

Required: `--story-code` (actual story code or `[*]`), `--scope`, `--title`. Repeat `--file` and `--entry` as needed.

Entry syntax:

- `description`: general.
- `F01T01:description`: one task.
- `F01T01,F01T24:description`: multiple tasks.
- With multi-scope: `BE|F01T01:description` or `INFRA|general description`.

The generator rejects general-only entries with a story code, task entries with `[*]`, multi-scope entries without specific scopes or with fewer than two distinct scopes, and entry scopes under a single-scope subject.
