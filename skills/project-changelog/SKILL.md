---
name: project-changelog
description: Propose, validate, or release changelog entries and release notes in the repository's existing format, directly or from another skill, without running Git or creating commits.
---

# Project Changelog

Preserve the repository's changelog conventions. Default mode: `propose`.

## Required preflight

Before writing:

1. Identify the repository root without Git commands.
2. Read applicable `AGENTS.md`/`CLAUDE.md`. Follow their changelog rules without duplication or contradiction.
3. Locate the changelog. If several candidates remain and guidance does not resolve the choice, ask which to use.
4. Resolve this skill's absolute installed directory and run its `scripts/detect_changelog_format.py` with the target changelog's absolute path. Use the JSON as deterministic evidence and inspect relevant file context.
5. Detect and preserve heading style (ATX/underlined, version/date), unreleased section name or absence, grouped categories versus inline verbs, ID prefix style (backticks/colon/both/none), entry language, release order, and compare-link style.

Follow the project's agreed language or explicit scoped request. If unknown/conflicting, agree it once. Do not translate existing entries automatically.

If missing/empty, do not create it unilaterally: propose Keep a Changelog with SemVer as a default, show candidate content/diff, and request confirmation. For ambiguous/inconsistent formats, explain observed alternatives and ask; do not normalize silently.

## Eligible content

Include observable behavior changes for users, operators, or integrators. Exclude documentation, analysis, planning, debt registers, and internal details that deliver no behavior. Describe outcomes, not implementation steps. Do not invent IDs, scope, version, date, tags, issues, or behavior; use supplied facts or evidence available without Git.

## Granularity

These defaults yield to project changelog directives:

- At most one entry per category per story/TD ID per version section, including Unreleased; typically one or two entries overall. Combine related capabilities instead of listing every screen/field. Apply this to inline categories too, preserving detected format.
- Describe product-level user/operator capabilities. Keep implementation, UI, and field details in story/TD documentation.
- Refinements to unreleased behavior update the existing same-ID entry where needed. `Fixed` is reserved for defects in already released behavior.
- Mention interface version increments only for consumer-breaking changes, within the same ID's `Changed` entry.

## Modes

### propose — default

Derive entries from supplied changes or explicitly identified artifacts. Prefer updating an existing same-ID/category unreleased entry over adding another. Use only the unreleased portion and its language, order, categories, and syntax. If no unreleased section exists, propose a consistent placement and ask rather than introducing one automatically. Always show the proposed diff and obtain confirmation before writing.

### validate

Check existing entries against detected conventions and project rules. Unless overridden, flag repeated ID/category entries in one version section and `Fixed` entries for unreleased behavior. Base release verification on available facts; disclose insufficient evidence rather than assuming release. Report location, expected rule, and deviation. Do not fix, rewrite, or reorder.

### release

Use only on explicit request. Promote the unreleased section using the confirmed version/date. Never invent a version: use user input or a tag already supplied in context, without invoking Git. Add compare links only when already used, following existing form/location. Update a version source only when identified by project conventions; do not assume `VERSION` or tag schemes. Never change published release content/metadata. Show the diff and obtain confirmation before writing unless that exact diff was already approved.

## Boundaries and resource

Do not run `git` or create commits, tags, or remote releases. Do not impose Keep a Changelog or SemVer over existing conventions. Do not infer one universal rule from a file containing conflicting examples. Invocation by another skill does not expand authorization: return the proposed diff and follow the same confirmation requirements.

Resource: `scripts/detect_changelog_format.py`, deterministic JSON format detection.
