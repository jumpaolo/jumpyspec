# Changelog

All notable changes to this project are documented in this file.

The format follows Keep a Changelog and the project uses Semantic Versioning.

## [Unreleased]

## [0.2.0] - 2026-12-19

### Added

- The JumpySpec plugin for Codex includes three starter prompts to plan a short video,
  outline a to-do app, or pick up a project in a new chat. The plugin also links to
  the privacy policy and GitHub Issues, where you can get help, report a bug, or
  request a feature.
- The Claude Code plugin includes the JumpySpec icon and a description of how
  to plan a project and resume it in a new chat.
- Cursor and other Agent Plugins clients now use the same project summary
  as Claude Code. The Cursor setup guide covers exporting tracked files
  with Git on macOS, Linux and Windows.
- The Kimi Code plugin now includes the shared project summary, a longer
  description with examples, the publisher name and the project website.
- The Antigravity plugin now includes the JumpySpec logo, shared project
  summary, three suggested prompts, and search keywords.
- Grok Build terminal users can add the JumpySpec repository as a
  marketplace source and install the plugin by name. The installation
  guide covers skill discovery and refreshing local copies.
- OpenCode 2.x users can load all nine skills and their supporting files
  from a tagged release through an HTTP catalog.
- The shared plugin manifest now declares `jumpyspec` as the activation
  keyword for a Kiro IDE Power containing all nine skills. Users can
  still import or copy individual skills.

### Fixed

- Planning preserves task and phase references when adding story rows. It recovers valid
  references from older tasklists and reports malformed entries with the file and task code.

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
