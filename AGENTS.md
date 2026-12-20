# JumpySpec contributor guidance

## Purpose and scope

JumpySpec provides reusable agent skills for project documentation, planning,
delivery, issues, and related project workflows. Favor clear instructions,
straightforward installation, and consistent behavior across supported tools.

These guidelines apply to contributions to JumpySpec itself. When using its
skills in another project, follow that project's instructions and the selected
skill's documented workflow.

## Making changes

- Read the relevant skill instructions, references, scripts, and tests before
  changing behavior.
- Keep each contribution focused on a clear problem or agreed improvement.
  Discuss broader workflow or architectural changes with maintainers first.
- Treat skill instructions and templates as behavior-affecting source. Keep
  guidance, examples, scripts, and tests consistent when changing a workflow.
- Explain compatibility implications when changing document formats, status
  meanings, identifiers, or installation behavior. Preserve existing user
  content and evidence; make any migration explicit.
- Preserve unrelated work and include only intended files in a commit.

## Portability and content

- Design for macOS, Linux, and native Windows. State which environments were
  actually verified.
- Use the Python standard library for runtime tooling; keep development and
  test dependencies separate.
- Write public instructions, documentation, and program messages in English.
  Documents produced by skills follow the target project's language or the
  user's explicit request.
- Use synthetic examples. Keep private project documents, credentials, local
  configuration, and generated output out of distributable content.

## Verification

- Run checks appropriate to the change and add reproducible scenarios for
  changes to skill behavior or compatibility.
- Report what was checked, the environment, the result, and checks not run.
  Do not claim outcomes without evidence.
- Filesystem or script tests alone do not prove that a provider discovers and
  invokes a skill. Verify those claims in the relevant host.

## Git and review

- Develop changes on an activity branch and target pull requests at `develop`.
  Activity pull requests are squash merged; release pull requests from
  `develop` to `main` use merge commits. Tags and releases identify the released
  commit on `main`.
- Name branches by the kind of work.
  - Use `feature/<story-code>_<short-desc>` or `feature/<td-code>_<short-desc>`
    for features tracked as stories or technical debt.
  - Use `fix/<issue-code>_<short-desc>` for fixes tracked as issues.
  - Use `release/vX.Y.Z` for releases.
- Keep pull requests focused. Explain the problem, resulting behavior,
  compatibility implications, and verification performed.
- Agents must have human authorization for commits, pushes, pull requests,
  tags, and releases. Honor authorization already given for the agreed scope;
  prepare and validate the work before requesting publication approval.

### Release checklist

1. Prepare release changes on a release branch based on `develop`. Confirm
   the release version, date, and changes intended for distribution.
2. Set `[project].version` in `pyproject.toml`, refresh `uv.lock` with
   `uv lock`, and regenerate the provider manifests and catalogs with
   `uv run --frozen python scripts/sync_plugin_manifests.py`. Review the
   generated diff and keep dependency upgrades scoped to the release plan.
3. Add a dated version section to `CHANGELOG.md` in its existing format.
   Summarize user-facing changes and compatibility implications. Preserve
   earlier entries and track the document schema version independently.
4. Verify the candidate with `uv lock --check`,
   `uv run --frozen python scripts/sync_plugin_manifests.py --check`,
   `uv run --frozen python scripts/sync_document_contract.py --check`, and
   `uv run --frozen pytest`. Run relevant provider checks for installation
   or invocation changes and record the environments and results.
5. Integrate the preparation into `develop` and verify CI on the resulting
   release candidate. Open or update the release pull request from `develop`
   to `main` with the release version, summary, and verification results.
   Use a merge commit for this pull request.
6. Verify that the resulting `main` commit has the intended release version
   and tested content. With publication authorization, tag that commit
   `vX.Y.Z` and publish the GitHub release from that tag using the matching
   changelog entry as the release notes.
