# JumpySpec

Pick up where you left off. JumpySpec helps your agent turn a rough idea
into a plan and keep track of decisions, tasks, and progress in Markdown
files in your project folder. Use it to plan a video shoot, record what
you tried during a repair, or take an app from idea to release.

Once you have a plan, try this in a new chat in the same folder.

> Use JumpySpec to pick up where I left off. What’s done, what’s blocked, and what should I tackle next?

## Install the plugin

Use your agent's native plugin manager where one is available. JumpySpec
includes one shared set of skills for Codex, Claude Code, Cursor, Kimi Code,
Antigravity, Grok Build, OpenCode, and Kiro IDE. See the
[verification status](docs/installation.md#verification-status) for tested
hosts and limitations.

You need **Python 3.12 or newer** to run the skills' helper scripts, and an
agent able to execute commands in your project. Normal use needs only the
Python standard library; development dependencies are separate.

The repository commands below require a published revision containing the
plugin files. To try an unpublished checkout, use the
[installation guide's local plugin routes](docs/installation.md).

### Codex

Run in your terminal:

```sh
codex plugin marketplace add jumpaolo/jumpyspec
codex plugin add jumpyspec@jumpyspec
```

Start a new session, then select the JumpySpec skill in the skill picker.
See [Codex setup and management](docs/installation.md#codex) for local
installation and desktop details.

### Claude Code

Run inside a Claude Code session:

```text
/plugin marketplace add jumpaolo/jumpyspec
/plugin install jumpyspec@jumpyspec
```

Reload plugins or start a new session.
See [Claude Code setup and management](docs/installation.md#claude-code).

### Cursor

From a clean clone, export the tracked files to an empty local plugin
folder. Run this in the repository root using a shell or PowerShell.

```sh
git checkout-index --all --prefix="$HOME/.cursor/plugins/local/jumpyspec/"
```

Reload the Cursor window and look for JumpySpec and its nine skills in
Customize. A current client with Agent Plugins support is required.

See [Cursor setup and limitations](docs/installation.md#cursor).

### Kimi Code

Run inside a current Kimi Code CLI session:

```text
/plugins install https://github.com/jumpaolo/jumpyspec
```

Run `/reload`, then `/plugins info jumpyspec` to check the installed version
and skills. The GitHub URL selects the latest release when one exists.
See [Kimi Code setup and invocation](docs/installation.md#kimi-code).

### Antigravity

Run in your terminal:

```sh
agy plugin install https://github.com/jumpaolo/jumpyspec
```

Check that `agy plugin list --json` shows JumpySpec as enabled. Start a new
session in your project and try one of the three suggested prompts.
See [Antigravity setup and validation](docs/installation.md#antigravity).

### Grok Build

In the Agents Window, follow the [Cursor instructions](#cursor).
For the Grok Build terminal, review the source before granting trust and run:

```sh
grok plugin install jumpaolo/jumpyspec --trust
grok plugin details jumpyspec
```

Open `/skills` in a new terminal session to check the nine skills.
The [Grok Build guide](docs/installation.md#grok-build) also covers
adding the JumpySpec repository as a marketplace source.

### OpenCode

OpenCode 2.x loads skill folders directly. Clone the repository, then add
its `skills` folder to the `skills` array in `opencode.json` in the target
project or in your global configuration:

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "skills": ["/absolute/path/to/jumpyspec/skills"]
}
```

You can also load all nine skills from a release using the
[OpenCode HTTP catalog](docs/installation.md#opencode-http-catalog).
The [setup guide](docs/installation.md#opencode) covers local copies,
updates, and a first-use check.

### Kiro IDE

Install all nine skills as one custom Power. In **Powers → Add Custom Power**,
choose **Import power from a folder** and select the JumpySpec checkout
containing `plugin.json`. Mention **JumpySpec** in a new chat.

The [Kiro IDE guide](docs/installation.md#kiro-ide) also covers installing
from GitHub, using individual skills, and checking which copy runs.

## First use

Open the project you want to work on in your agent. Start a new session or
reload plugins as required by the host, then select JumpySpec's story
documentation skill. For example, ask:

```text
Use JumpySpec's project-story-docs skill for APP-DEMO-001 in this repository.
Use English for the generated documents.
The goal is to add text search to a sample product catalogue.
Read the project instructions and ask me for any missing requirements.
```

Review the files under `_docs/APP-DEMO/APP-DEMO-001/` in your project.
Use `project-story-planning` to maintain the project registry and
`project-story-delivery` when you are ready to work on a documented task.
Skill instructions and document templates are in English. Each document
records the language of its text in the `language:` header (an ISO 639-1
code such as `en` or `it`), and agents write the text in that language.

To try a complete example before installing anything permanently, follow
[Your first story](docs/first-story.md). It creates a sample story, stops,
and resumes it in a new session. It also shows how to run the skills without
the plugin manager.

## Included skills

| Skill | Use it to |
| --- | --- |
| [project-story-docs](skills/project-story-docs/SKILL.md) | Create and maintain story documentation and optional implementation design. |
| [project-story-planning](skills/project-story-planning/SKILL.md) | Maintain story states and an optional execution plan. |
| [project-story-delivery](skills/project-story-delivery/SKILL.md) | Work on a documented task, verify it, and prepare its handoff. |
| [project-issue-tracker](skills/project-issue-tracker/SKILL.md) | Record, triage, track, and verify project issues. |
| [project-tech-debt](skills/project-tech-debt/SKILL.md) | Record technical debt and evaluate remediation options. |
| [project-commit-helper](skills/project-commit-helper/SKILL.md) | Prepare scoped commit messages and commands. |
| [project-changelog](skills/project-changelog/SKILL.md) | Prepare entries using an existing changelog's conventions. |
| [project-archive](skills/project-archive/SKILL.md) | Archive eligible closed stories, issues, and technical debt. |
| [project-reopen](skills/project-reopen/SKILL.md) | Reopen a closed or archived story while retaining its history. |

The skills read documents only through the identifiers of the
`jumpyspec.document/v1` contract, so visible labels and content can be written
in any language. Documents without the schema declaration are not read or
changed; see the
[document contract](contracts/documents/v1/references/document-contract.md).

## What runs in your workspace

The skills guide your agent through each task. Depending on your request
and permissions, the agent can read project files and Git history and run
the bundled Python scripts to create, check, update, or archive documents
under `_docs/`. Those documents stay in your project after you uninstall
the plugin.

The scripts run locally without network requests or telemetry. Your agent
may process prompts, files, and command output remotely. See the
[privacy policy](PRIVACY.md) for details.

## Local trials and development

You can clone this repository with Git for local plugin trials and
development. Keep the plugin checkout separate from the project whose
documents you are editing. Follow the
[local installation and development instructions](docs/installation.md#local-trials-and-development).

## Feedback and contributions

Open [GitHub Issues](https://github.com/jumpaolo/jumpyspec/issues) and choose
**Get help** for installation or usage questions, **Report a bug** for
reproducible problems, or **Feature request** to suggest an improvement.

Issues are public. Use made-up examples and remove personal information,
credentials, and private project details from logs and screenshots.
See the [privacy policy](PRIVACY.md) and [contributor guidance](AGENTS.md).

## License

[MIT](LICENSE).
