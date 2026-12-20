# Installation and local use

JumpySpec contains nine reusable skills. It ships native plugin manifests for
the hosts that support them and an HTTP catalog for OpenCode. The plugin
name and repository marketplace name are both `jumpyspec`.

This guide covers installation from GitHub and local checkouts. Use a
revision containing `plugin.json`, `skills/`, and the provider manifests
and catalogs. JumpySpec does not require a separate account. See the
[privacy policy](../PRIVACY.md) for how the plugin uses your workspace.

## Prerequisites

Install and sign in to your agent using its official setup instructions.
Check its operating-system support and any organization policy affecting
plugins. JumpySpec targets macOS, Linux, and native Windows; the verification
limits are listed [below](#verification-status).

The agent must be able to run **Python 3.12+** in the target project. Plugin
installation does not install Python for you. Check your interpreter, for
example:

```sh
python3 --version
```

On Windows, check the launcher/interpreter actually available, for example
`py -3 --version` or `python --version`, and confirm it reports 3.12 or newer.
Tell the agent which command works. Use that verified interpreter for helper
commands when `python3` is unavailable. Host sandbox and shell permissions
still apply. Kimi's current Windows client uses Git Bash supplied by Git for
Windows; follow its [setup guide](https://www.kimi.com/code/docs/en/kimi-code-cli/guides/getting-started).

Normal helper-script execution needs no pip packages. `uv`, pytest, PyYAML,
and jsonschema are development tools, not user runtime requirements.

## Codex

Run these commands in your terminal to register the GitHub repository
as a marketplace and install the plugin.

```sh
codex plugin marketplace add jumpaolo/jumpyspec
codex plugin add jumpyspec@jumpyspec
```

For a local checkout, replace the marketplace source with its absolute path:

```sh
codex plugin marketplace add "/absolute/path/to/jumpyspec"
codex plugin add jumpyspec@jumpyspec
```

Inspect the installed version with `codex plugin list --json`. Start a new
session and verify JumpySpec is available. For desktop use, browse the
configured marketplace in the native plugin UI. Local installs can load a
cached copy; do not assume checkout edits are immediately active.

Remove the installed plugin with `codex plugin remove jumpyspec@jumpyspec`,
then the marketplace with `codex plugin marketplace remove jumpyspec`.

### Update Codex

For a Git marketplace, refresh its catalog, install the selected version,
and inspect the result.

```sh
codex plugin marketplace upgrade jumpyspec
codex plugin add jumpyspec@jumpyspec
codex plugin list --marketplace jumpyspec --json
```

For a local-path marketplace, switch the source checkout to the desired
revision, then install from that marketplace again. If Codex still loads an
older cached copy, remove the installed plugin and add it again. Start a new
session, check the installed version and source, and verify skill invocation
in the target project. See the [Codex plugin commands](https://learn.chatgpt.com/docs/developer-commands?surface=cli).

## Claude Code

Inside a Claude Code session:

```text
/plugin marketplace add jumpaolo/jumpyspec
/plugin install jumpyspec@jumpyspec
```

For a local trial, open a terminal in your target project and load the
checkout for that session:

```sh
claude --plugin-dir "/absolute/path/to/jumpyspec"
```

For persistent local installation, add the local marketplace path instead
of `jumpaolo/jumpyspec`, then install the same plugin ID. Both steps are
required: adding the marketplace alone installs nothing, and the skills stay
unknown until `/plugin install` runs. A local marketplace install copies the
whole directory, including ignored files such as virtual environments, so
install from a fresh clone rather than a working checkout. Plugins install at
user scope by default and load in every Claude Code session.

Use `/plugin` to inspect the plugin. Remove a marketplace installation from
your shell with `claude plugin uninstall jumpyspec@jumpyspec`.

### Update Claude Code

Use the following commands for a marketplace install.

```sh
claude plugin marketplace update jumpyspec
claude plugin update jumpyspec@jumpyspec
claude plugin list
```

Check the version in the scope where you originally installed the plugin.
For a local marketplace, switch the source checkout to the desired revision
first. To test local changes with the same manifest version, start a session
with `--plugin-dir` pointing at the desired checkout. Reload plugins or start
a new session to apply an update. See [Claude's installation guide](https://code.claude.com/docs/en/plugins/install).

## Cursor

Use a current desktop client with Agent Plugins support. In a clean clone,
check out the revision you want to test. From the repository root, run
this command in a shell or PowerShell with a new or empty destination.
Keep the trailing slash. Git exports the files in the index, leaving out
the repository history, virtual environments and untracked files.

```sh
git checkout-index --all --prefix="$HOME/.cursor/plugins/local/jumpyspec/"
```

Run **Developer: Reload Window** or restart Cursor. In **Customize**, check
that JumpySpec appears as a local plugin with nine skills. The installed
folder must contain `plugin.json` and `skills/` at its root. **Import from
Disk** in Customize is an alternative where available. To verify that
the agent runs the helpers, try [Your first story](first-story.md) in
a separate project.

The editor only follows local plugin symlinks that resolve inside the local
plugins folder. Enterprise administrators may disable local imports. If a
marketplace copy also appears in Customize, keep one source active while
verifying an update. The [editor's local plugin folder](https://docs.grok.com/build/agents-window/plugins#test-plugins-locally)
is separate from the [Grok Build terminal installation](#grok-build).

### Update Cursor

Prepare a fresh checkout of the desired revision. Set aside the installed
`jumpyspec` directory outside the local plugins folder, copy the new
checkout to the original location as above, and restart Cursor. In
Customize, confirm that the selected source is the local plugin and check
its version. To remove the local install, remove its folder and restart
Cursor.

## Kimi Code

Inside a current Kimi Code CLI session:

```text
/plugins install https://github.com/jumpaolo/jumpyspec
```

The repository URL selects the latest GitHub release or, if there are no
releases, the default branch. To pin a revision, append `/tree/<ref>` to
the repository URL and replace `<ref>` with a published tag or commit.

For a local trial, use a clean checkout containing `.kimi-plugin/plugin.json`
and `skills/` at the root. Kimi copies local installations into its managed
plugin directory. Reinstall after changing the source files.

```text
/plugins install /absolute/path/to/jumpyspec
```

Run `/reload` and check `/plugins info jumpyspec` for the installed version
and diagnostics. Use `/plugins` to inspect, disable, or remove the plugin.
In a separate project, invoke the story documentation skill by its
qualified name.

```text
/skill:jumpyspec:project-story-docs
```

Use the current client rather than assuming the legacy Python-based client
implements this plugin format. See [Kimi's plugin documentation](https://www.kimi.com/code/docs/en/kimi-code-cli/customization/plugins).

### Update Kimi Code

In `/plugins`, select JumpySpec in **Installed** and press **Enter** to
apply an offered update. For a local install, switch the source checkout to
the desired revision and run `/plugins install /absolute/path/to/jumpyspec`
again. For a direct GitHub install, use `/plugins install` with the
repository URL for the latest release or the new tag URL for a pinned
install. Run `/reload` or `/new` to activate the change. Use
`/plugins info jumpyspec` to check the installed plugin and confirm that the
qualified skill loads.

## Antigravity

From your terminal:

```sh
agy plugin install https://github.com/jumpaolo/jumpyspec
```

To check a local checkout before installing it, run:

```sh
agy plugin validate --json "/absolute/path/to/jumpyspec"
```

Look for `.antigravity-plugin/plugin.json` as the active manifest, nine
skills, and no errors. In this repository, Antigravity can warn that it
ignores the root `plugin.json` and `AGENTS.md`. The first file supports
other agents and the second contains contributor instructions. Review
any other warnings before installing.

```sh
agy plugin install "/absolute/path/to/jumpyspec"
agy plugin list --json
```

Check the version and enabled state, then start a new session in a separate
project. See [First use](../README.md#first-use) for an example.
The CLI also supports
`agy plugin disable jumpyspec` and `agy plugin uninstall jumpyspec`.

### Update Antigravity

Run `agy plugin install` again with the original GitHub URL or the local
checkout at the desired revision. Use `agy plugin list --json` to confirm
that `jumpyspec` is enabled and check its version and path. In a new
session, verify that the helper runs from that plugin directory. Check for
same-named skills installed separately if the session selects another copy.
See [Antigravity's plugin guide](https://antigravity.google/docs/plugins/?tab=cli)
and [validation guidance for multi-tool repositories](https://antigravity.google/docs/build-plugins/).

## Grok Build

The [Agents Window](https://docs.grok.com/build/agents-window/plugins#test-plugins-locally)
uses the [Cursor local plugin folder](#cursor). The [Terminal UI](https://docs.grok.com/build/features/skills-plugins-marketplaces)
has its own plugin manager and marketplace sources. The commands below
apply to the terminal. Choose one installation method per profile.

### Install directly in the terminal

Review the source before using `--trust`. It allows Grok to install
the plugin without another confirmation. JumpySpec includes skills
and Python helpers, with no hooks, agents, or MCP servers.

```sh
grok plugin install jumpaolo/jumpyspec --trust
```

To test an unpublished revision, validate and install a clean local
checkout instead. Run these commands from outside the checkout.

```sh
grok plugin validate "/absolute/path/to/jumpyspec"
grok plugin install "/absolute/path/to/jumpyspec" --trust
```

### Add the repository as a terminal marketplace

Once the default branch contains `.grok-plugin/marketplace.json`, you can
add the repository as a source and browse it in `/marketplace`. Check
the available entry before installing by name.

```sh
grok plugin marketplace add jumpaolo/jumpyspec
grok plugin list --json --available
grok plugin install jumpyspec --trust
```

The entry fetches the plugin from the GitHub repository's default
branch. Its version is a display value. For a specific revision, use
the direct install command with `jumpaolo/jumpyspec@<commit-sha>`
and replace the placeholder with the full published commit ID.

### Verify the terminal installation

From a separate project, run:

```sh
grok plugin details jumpyspec
grok inspect --json
```

Validation and plugin details count one skill directory. In the
`skills` section of the inspection output, look for nine entries with
`source.plugin_name` set to `jumpyspec`. A remote catalog entry can
show zero skills before installation. Open `/skills` in a new session
and try [Your first story](first-story.md) to check invocation.

Use the plugin name for management commands:

```sh
grok plugin disable jumpyspec
grok plugin uninstall jumpyspec
```

### Update Grok Build

For a GitHub install, run `grok plugin update jumpyspec` and check
`grok plugin details jumpyspec`. For a local install, check whether
the installed files reflect your changes. Grok Build 1.0.92 can keep a
copy even when the update command reports a live link. To refresh that
copy, preserve plugin data and reinstall from the desired checkout:

```sh
grok plugin uninstall jumpyspec --keep-data
grok plugin install "/absolute/path/to/jumpyspec" --trust
```

Start a new session and repeat the verification above.

## OpenCode

OpenCode 2.x loads skill folders directly. Clone the repository and add the
absolute path to its `skills` folder to your configuration's `skills` array:

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "skills": ["/absolute/path/to/jumpyspec/skills"]
}
```

Use `opencode.json` in the target project or `~/.config/opencode/opencode.json`
for all projects. Keep any existing entries in the array. OpenCode 1.x uses
`skills.paths` for additional directories. See the [OpenCode migration guide](https://opencode.ai/docs/migrate-v1/#skills).

Alternatively, copy the folders from JumpySpec's `skills/` directory into
`.opencode/skills/` in the target project or `~/.config/opencode/skills/` for
all projects. Keep each folder intact.

In a sample project, mention `@project-story-docs` and ask OpenCode to
scaffold a story. Check that it runs the Python helper from the expected
JumpySpec skill folder and creates the story documents under `_docs/`.
See [OpenCode's skills documentation](https://opencode.ai/docs/skills/) for
skill discovery and precedence.

### OpenCode HTTP catalog

OpenCode 2.x can download all nine skills without a local checkout. Once
the `v0.2.0` tag is published, add this URL to the `skills` array in
`opencode.json`. Use a single JumpySpec source across your project and
global settings to avoid duplicate skill IDs.

```json
{
  "skills": ["https://raw.githubusercontent.com/jumpaolo/jumpyspec/v0.2.0/skills/"]
}
```

Keep the trailing slash. OpenCode reads [the index](../skills/index.json)
and downloads each skill's instructions, Python helpers, templates, and
references from the same release. Review the release before running its
helpers. See [OpenCode catalogs](https://opencode.ai/docs/skills/#catalogs)
for the file layout and cache rules.

### Update OpenCode skills

For the HTTP catalog, replace the tag in the URL with the new release tag.
OpenCode uses each skill's version in the index to refresh its cache.
For a local install, point the `skills` entry at the new checkout or replace
the copied JumpySpec folders. OpenCode reloads when a configuration file changes.
After updating, open a fresh session and repeat the first-use check. If
OpenCode still selects the old skill, restart it and check the helper path.
To remove JumpySpec, delete its entry or copied folders from the scope you used.

## Kiro IDE

Choose one installation method. Use a custom Power for all nine skills,
or install standalone skills to control which ones are available in a
workspace. Avoid installing the same skill through both methods.

### Install the JumpySpec Power

1. Open **Powers → Add Custom Power** in Kiro IDE.
2. Choose the source.
   - **Import power from a folder** — Select the root of a clean JumpySpec
     checkout or extracted release containing `plugin.json` and `skills/`.
     Use version 0.2.0 or later.
   - **Import power from a repository URL** — Once 0.2.0 is on `main`, use
     `https://github.com/jumpaolo/jumpyspec`. Kiro uses `main` for this URL.
3. Review the source and click **Install**. Check **Installed** for
   `jumpyspec`. The Power provides skills only and requires no MCP server.

Open an empty sample workspace without standalone JumpySpec skills.
In a new chat, mention the Power by name and try this request.

> Use JumpySpec to create the story APP-DEMO-001 in English for a catalogue
> text search. Show the Python helper path you used. Do not write app code.

Check that Kiro activates the Power and uses its `project-story-docs`
helper. Look for `_docs/APP-DEMO/APP-DEMO-001/00_overview.md` in the
sample workspace.

For a repository install, select **Check for updates** in the Powers panel
and then **Install updates** when available. For a local copy, import the
new checkout after uninstalling the old Power. Select **Uninstall** to
remove it. See [Kiro's Power installation guide](https://kiro.dev/docs/powers/installation/).

### Import from GitHub

For standalone skills, open your project and select the Kiro icon in the
activity bar.

1. In **Agent Steering & Skills**, click **+**, choose **Import a skill**,
   and select **Import skill from a repository URL**. Kiro IDE 1.5.49 also
   showed workspace and global skill choices in the method picker.
2. Paste the GitHub URL for the individual skill's folder. For example, use
   this URL for the story documentation skill:

   ```text
   https://github.com/jumpaolo/jumpyspec/tree/v0.1.1/skills/project-story-docs
   ```

3. Repeat with the URL of each skill you want. Use the same release tag for
   each URL. To install all nine skills at once, use the copy route below.

### Copy from a local checkout or release

Clone JumpySpec or download and extract a release. Copy the folders you
want from JumpySpec's `skills/` directory into one of these locations:

| Scope | Destination |
| --- | --- |
| Workspace | `.kiro/skills/` under your target project's root |
| Global | `~/.kiro/skills/` under your home directory (on Windows, `%USERPROFILE%\.kiro\skills\`) |

Keep each folder intact so the skill has its helper scripts, references,
and assets where present. For example, a workspace install should contain
`.kiro/skills/project-story-docs/SKILL.md`.

To copy all nine skills from `v0.1.1` into a fresh example workspace, start
in a parent directory where `jumpyspec-release` and `catalogue-demo` are new.

**macOS and Linux**

```sh
git clone --branch v0.1.1 --depth 1 https://github.com/jumpaolo/jumpyspec.git jumpyspec-release
mkdir -p catalogue-demo/.kiro/skills
cp -R jumpyspec-release/skills/project-* catalogue-demo/.kiro/skills/
```

**Windows PowerShell**

```powershell
git clone --branch v0.1.1 --depth 1 https://github.com/jumpaolo/jumpyspec.git jumpyspec-release
New-Item -ItemType Directory -Path 'catalogue-demo/.kiro/skills' -Force | Out-Null
Copy-Item -Path 'jumpyspec-release/skills/project-*' -Destination 'catalogue-demo/.kiro/skills' -Recurse
```

Open `catalogue-demo` in Kiro. To try the whole workflow, continue with
[the Kiro route in the first-story walkthrough](first-story.md#kiro-workspace).

### Verify the installation

Under **Agent Steering & Skills**, look for `project-story-docs`. In a new
chat with Kiro's default agent, try
`/project-story-docs` and ask it to scaffold an English story with code
`APP-DEMO-001` and title `Catalogue text search` in a sample project.
If the slash command is unavailable, ask Kiro to use the
`project-story-docs` skill explicitly. Check that Kiro activates the skill,
runs its Python helper, and creates
`_docs/APP-DEMO/APP-DEMO-001/00_overview.md` in the sample project.

### Update Kiro skills

For skills imported by URL, import the desired revision of each skill into
the same scope. If Kiro asks you to resolve a name collision, set aside the
old folder outside the skills directory before importing. For a bulk copy,
replace the JumpySpec skill folders in that scope with the folders from the
desired revision. Keep any other workspace or global skills. Record the tag
or commit you copied.

Open a new chat and verify which helper path Kiro uses. Workspace skills
take precedence over global skills with the same name. To remove the
installation, remove the JumpySpec skill folders from the scope you used.
See [Kiro's Agent Skills documentation](https://kiro.dev/docs/skills/).

## Using the skills in your project

Open your target project, then select the installed skill in the host's
picker or use its qualified invocation. Names exposed by a host may
include a plugin namespace; the canonical skill names remain `project-*`.
Use the [first-use prompt](../README.md#first-use) to create a story.
For a complete create-and-resume example, including trials without a
persistent installation, see [Your first story](first-story.md).

Review generated documents in your project's `_docs/` directory. Scripts
belong to the installed skill; `--project-root` or `--docs-root` identifies
where project documents are written. Do not use the skill directory as
the destination for your project's documentation.

Scaffold templates are in English; each document records the language of
its text in the `language:` header. Documents include stable semantic
identifiers; preserve them when editing visible labels. A document without
`document-schema: jumpyspec.document/v1` is not managed, and the schema must
not be added without its corresponding identifiers.
See the [document contract](../contracts/documents/v1/references/document-contract.md).

## Local trials and development

Clone the repository with Git into a fresh folder, then use the relevant
local plugin route above. Some hosts copy the whole folder, so avoid
installing from a working checkout with virtual environments or build output. If the default branch lacks plugin files, check
out a revision that contains them before installing. The checkout and the
target project should be separate directories.

To develop JumpySpec itself, use Python 3.12+ and the optional uv workflow:

```sh
uv sync --dev
uv run python scripts/sync_plugin_manifests.py --check
uv run python scripts/sync_document_contract.py --check
uv run pytest
```

`pyproject.toml` is the source of plugin identity/version metadata. After an
intentional metadata change, run `uv run python scripts/sync_plugin_manifests.py`
and review all generated files. Runtime skill resources stay inside each skill.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Plugin cannot be found | Confirm repository access, selected revision, manifest files, and marketplace name. For Codex/Claude, the full ID is `jumpyspec@jumpyspec`. |
| Installed, but the skill is missing | Check enablement, host plugin or skills support, organization policies, source, and whether a new session/reload is needed. |
| Another copy of a skill is selected | Global skill folders with the same skill names (for example `~/.agents/skills` or a host's own skills folder) can take precedence over plugin skills. Use the host's qualified plugin name where available, check which script path the agent runs, and do not automatically replace an existing installation. |
| A helper script cannot run | Check the interpreter visible to the agent, Python version, shell permissions, and the quoted script/project paths. |
| Generated documents are in the wrong folder | Check the target project root; keep it separate from the installed skill directory. |
| Document format or language is ambiguous | Read the diagnostic and agree the language/context. Preserve evidence and avoid bulk rewrites. |
| An update appears unchanged | Check the installed source and version. Claude can retain a cached package when its manifest version is unchanged, even after new commits. |

For Claude's cache/version rules, see its [loading reference](https://code.claude.com/docs/en/plugins/loading).
Report the agent/version, OS, Python version, plugin version or revision,
installation source, reproducible steps, and sanitized output.

## Verification status

Automated checks run on every change merged into `develop`: the test suite
and plugin consistency checks on Ubuntu and native Windows with Python 3.12
and 3.14. macOS is checked locally (arm64, Python 3.12 and 3.14).

Host trials, installing from a local clone (macOS 26 arm64 in November 2026,
unless noted):

| Agent | Install | Skill runs its helper script | Update | Remove |
| --- | --- | --- | --- | --- |
| Claude Code 2.1.278 | Passed | Passed | Passed | Passed |
| Codex CLI 0.163.0 | Passed | Passed | Git marketplaces only | Passed |
| Antigravity CLI 1.2.3 | Passed | Passed | By reinstalling | Passed |
| Grok Build 1.0.70 | Passed | Passed | Local install is live | Passed |
| Cursor 3.32.4 | Passed | Passed | By copying again | Passed |
| Kimi Code CLI 2.8.0 | Passed | Not run | Not tried | Pending |
| OpenCode 2.4.5 (Linux) | Passed | Passed | Project config reload | Passed |

The OpenCode contributor tested both a project `skills` entry and a project
`.opencode/skills` copy from a local checkout on Linux x86_64 in December
2026 (Python 3.14.4). OpenCode discovered all nine skills and ran the story
documentation helper, which created the expected files for `APP-DEMO-001`.
The reported reload covers the project configuration. Reload after replacing
copied folders and local checkout trials on Windows and macOS remain unverified.

On macOS 26.6.2 arm64, OpenCode 2.6.6 discovered all nine skills through
a local HTTP catalog in an isolated global configuration. All 53 downloaded
files matched the source. Running the cached helpers directly with Python
3.12.11 created a sample story and updated its planning registry. This trial
did not exercise chat invocation or downloads from a public release.

Claude Code was also installed from the GitHub repository through a Git
marketplace. On macOS, Antigravity CLI 1.5.25 was checked with the GitHub
installation of `v0.1.1` and generated a story and planning in German.
Plugin-manager host trials on Linux and Windows are still pending.

In December 2026, the Git marketplace update commands reported JumpySpec
`0.1.1` installed and enabled in Codex and Claude Code. This check covered
the installed version. Skill invocation in a new session after that update
remains to be verified.

The Kiro trials below cover standalone skills. Custom Power activation
in the IDE remains to be verified.

Kiro IDE 1.6.32 listed the copied skills under **Workspace** on macOS 26.6.2
arm64 (December 2026). In that workspace, invoking `project-story-docs`
ran the Python helper and created the five expected files for
`APP-DEMO-001`. A tester using Kiro IDE 1.5.49 reported importing all nine
skills from GitHub at `v0.1.0`. A separate trial on macOS with the workspace
skills from `4df1155` verified the first task handoff and confirmed that a
fresh Kiro chat identified the remaining task from the documents. Global
discovery, updating and removing the copied skills, and Kiro IDE trials on
Linux and Windows remain to be verified.
