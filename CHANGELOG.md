# Changelog

All notable changes to this project are documented in this file.

The format follows Keep a Changelog and the project uses Semantic Versioning.

## [Unreleased]

### Added

- Story authors can append a complete, numbered decision from a UTF-8 JSON
  file while preserving the existing decision log.

### Fixed

- Reading a decision’s impact no longer includes the next decision’s timestamp.

## [0.2.0] - 2026-12-21

### Changed

- Updated JumpySpec’s packaging to support installation through multiple
  agent marketplaces.

### Fixed

- New planning entries now preserve dependencies on specific tasks and
  phases in other stories. Existing entries stay unchanged.

## [0.1.3] - 2026-12-08

### Added

- OpenCode 2.x setup instructions cover installing JumpySpec skills from a configured path or a copied workspace folder, updating them, and verifying that OpenCode runs the story documentation helper.

## [0.1.2] - 2026-12-08

### Changed

- The installation guide explains how to update JumpySpec in each supported host. The Kiro walkthrough includes a version-pinned workspace setup and a complete first-story example.

### Fixed

- New documents use `JumpySpec` as the default author. Explicit author values and existing author metadata are preserved.
- Task delivery updates resolved questions and records confirmed decisions before task completion so later sessions can resume from the story documents.

## [0.1.1] - 2026-12-04

### Added

- Kiro IDE installation instructions for importing skills from GitHub or copying them into a workspace.

### Fixed

- Technical debt remediation options now use an optional marked table so readers can display them as structured data. Existing v1 details remain valid.

## [0.1.0] - 2026-12-02

### Added

- Nine skills for story documentation, planning, delivery, issues, technical debt, commits, changelogs, archiving, and reopening.
- Document contract `jumpyspec.document/v1`: documents are read through stable markers, so visible labels and text can be in any language, recorded as an ISO 639-1 code.
- Optional execution plan with delivery priorities and conditions.
- Free project prefixes in story codes, optional area folders, and automatic allocation of the next story number.
- Story titles, used as short descriptions, aim for 60 characters; story creation and planning warn beyond 80 without blocking.
- Technical debt that can be promoted to a story.
- Native plugin manifests for Codex, Claude Code, Cursor, Kimi Code, Antigravity, and Grok Build.
- Installation guide, first-story walkthrough, and CI on Ubuntu and Windows with Python 3.12 and 3.14.
