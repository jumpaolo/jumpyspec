# Your first story: create and resume

This walkthrough uses a synthetic example to create a story, start a task,
stop, and resume the work in a later session. It uses the current JumpySpec
skills unchanged and adds no methodology of its own. The example project is
a throwaway folder; nothing in it needs to be real code.

The story is `APP-DEMO-001`: add case-insensitive text search to a sample
product catalogue, in two tasks.

## Choose how to try it

You do not have to install the plugin permanently to try JumpySpec.

| Route | What you need | What it shows |
| --- | --- | --- |
| [Session-only plugin](#session-only-plugin) | Claude Code and a Git clone | The full experience, without a persistent installation |
| [Kiro workspace](#kiro-workspace) | Kiro IDE and a Git clone | Skill discovery and the workflow in a sample workspace |
| [Agent without the plugin](#agent-without-the-plugin) | Any agent that can read files and run commands, and a Git clone | The skills' workflow, without the host's plugin manager |
| [Helpers only](#run-the-helpers-yourself) | Python 3.12+ and a Git clone | The documents and state changes the skills manage, without an agent |
| [Installed plugin](../README.md#install-the-plugin) | A supported agent | Normal use |

Every route needs Python 3.12 or newer. See the
[prerequisites](installation.md#prerequisites). For Kiro, follow the
[workspace setup](#kiro-workspace). For the other routes, get the repository
and create the sample project as separate folders:

```sh
git clone https://github.com/jumpaolo/jumpyspec.git
mkdir catalogue-demo
```

Use a revision containing `plugin.json` and `skills/`. A Git repository in
`catalogue-demo` is optional for this walkthrough.

### Session-only plugin

Claude Code can load the clone for one session. Open a terminal in
`catalogue-demo` and run:

```sh
claude --plugin-dir "/absolute/path/to/jumpyspec"
```

Nothing stays installed after the session. Use the same command again
for the second session below.

### Kiro workspace

Follow the [release copy example](installation.md#copy-from-a-local-checkout-or-release)
to put all nine skills in `catalogue-demo/.kiro/skills/`. Open `catalogue-demo`
in Kiro IDE and look for `project-story-docs`, `project-story-planning`, and
`project-story-delivery` under **Workspace** in **Agent Steering & Skills**.
In a new chat with Kiro's default agent, use the Session 1 prompt below. You
can select `/project-story-docs` from the slash command list and paste the
prompt with it. When you reach Session 2, open a new chat in the same folder.

### Agent without the plugin

Open your agent in `catalogue-demo` and add this line at the start of each
prompt below:

```text
The JumpySpec skills are in /absolute/path/to/jumpyspec/skills. Read the SKILL.md of each skill I name there and follow it. Write project documents only in this project.
```

The skills do not appear in the host's skill picker on this route. The
agent must be allowed to read the clone and run Python. This route has not
yet been tested in the supported hosts.

## Session 1: create the story

Ask the agent:

```text
Use JumpySpec's project-story-docs skill for APP-DEMO-001 in this repository.
Use English for the generated documents.
Create a small Python catalogue search. Implement search_titles(titles, query) in search.py.
Match substrings in product titles without regard to case. Strip leading and trailing spaces from the query.
Return matching original titles in input order. Return an empty list for a blank query or no matches.
Use the Python standard library. No database or UI is needed.
Plan two tasks. F01T01 implements the function. F01T02 adds unittest coverage for blank and mixed-case queries.
Register the story with project-story-planning when the documents are ready.
Read the project instructions. Stop after creating and registering the story.
```

If the agent needs more detail, use this sample. For titles `Coffee Mug`,
`Tea Cup`, and `Travel Mug`, the query ` mUG ` returns `Coffee Mug` and
`Travel Mug` in that order. A blank query returns an empty list. The story
documentation and test data can be written in the sample project.

Then check the project:

- `_docs/APP-DEMO/APP-DEMO-001/` contains `00_overview.md`, `01_analysis.md`,
  `02_tasklist.md`, `03_decision.md`, and `README.md`. `04_design.md` appears
  only if the agent judged a design useful.
- The overview's **Objective** describes the search goal.
- The tasklist contains `F01T01` and `F01T02`, both `[ ]`.
- `_docs/APP-DEMO/planning.md` lists the story:

  ```markdown
  | [ ] | APP-DEMO-001 | Add case-insensitive text search to the sample product catalogue. | - |
  ```

- Nothing was written inside the JumpySpec clone.

## Start the first task

Ask:

```text
Use project-story-delivery to start F01T01 of APP-DEMO-001.
Show me the plan before changing any code.
```

The agent presents its plan and marks `F01T01` as `[~]`. After the planning
sync, the story row also shows `[~]`. Stop the session here, before or after
approving the plan. The progress is in the files, not in the conversation.

## Session 2: resume the story

Start a new session in `catalogue-demo`, then ask:

```text
Resume APP-DEMO-001 with JumpySpec.
Read the planning and the story tasklist, tell me where we stopped, and continue the task in progress.
```

The agent should report from the documents that `F01T01` is in progress.
It continues that task. It marks a task `[x]` only after verifying the
work, and it hands over to you before any commit. When both tasks are done
and the planning is synchronized, the story row shows `[x]`. Commits and
pushes happen only when you ask; `project-commit-helper` can prepare them.

## Run the helpers yourself

The skills' helper scripts manage the document structure and states. On
this route you edit the prose yourself. Set the two paths, then run the
commands from any directory:

```sh
JUMPYSPEC="/absolute/path/to/jumpyspec"
PROJECT="/absolute/path/to/catalogue-demo"
```

Create the story documents:

```sh
python3 "$JUMPYSPEC/skills/project-story-docs/scripts/scaffold_story_docs.py" APP-DEMO-001 --project-root "$PROJECT" --language en
```

Edit `$PROJECT/_docs/APP-DEMO/APP-DEMO-001/00_overview.md`: replace the
placeholder under **Objective** with the search goal. In `02_tasklist.md`,
replace the placeholder task row with:

```markdown
| [ ] | F01T01 | Implement the catalogue search function. | - | - |
| [ ] | F01T02 | Add tests for empty and mixed-case queries. | F01T01 | - |
```

Register the story, then start the first task and synchronize the planning:

```sh
python3 "$JUMPYSPEC/skills/project-story-planning/scripts/update_planning.py" APP-DEMO --project-root "$PROJECT" --language en
python3 "$JUMPYSPEC/skills/project-story-delivery/scripts/update_tasklist_status.py" "$PROJECT/_docs/APP-DEMO/APP-DEMO-001/02_tasklist.md" F01T01 --status in_progress
python3 "$JUMPYSPEC/skills/project-story-planning/scripts/update_planning.py" APP-DEMO --project-root "$PROJECT"
```

The story row is now `[~]`. To resume, complete the tasks and check whether
the planning still matches the tasklist:

```sh
python3 "$JUMPYSPEC/skills/project-story-delivery/scripts/update_tasklist_status.py" "$PROJECT/_docs/APP-DEMO/APP-DEMO-001/02_tasklist.md" F01T01 --status done
python3 "$JUMPYSPEC/skills/project-story-delivery/scripts/update_tasklist_status.py" "$PROJECT/_docs/APP-DEMO/APP-DEMO-001/02_tasklist.md" F01T02 --status done
python3 "$JUMPYSPEC/skills/project-story-planning/scripts/update_planning.py" APP-DEMO --project-root "$PROJECT" --check
```

`--check` writes nothing. It prints `changes required` and exits with 1,
because the story is now complete. Run the same command without `--check`
to update the row to `[x]`.

On native Windows, use the interpreter that reports 3.12 or newer and
PowerShell variables, for example:

```powershell
$JUMPYSPEC = "C:\path\to\jumpyspec"
$PROJECT = "C:\path\to\catalogue-demo"
py -3 "$JUMPYSPEC\skills\project-story-docs\scripts\scaffold_story_docs.py" APP-DEMO-001 --project-root "$PROJECT" --language en
```

The other commands follow the same pattern. Windows execution has not yet
been verified.

## Limits

- The example is synthetic. It shows the documentation workflow, not a
  working catalogue.
- Skills are instructions to the agent. Results depend on the host and
  model; installation and invocation tests in the supported hosts are
  still pending. See the [verification status](installation.md#verification-status).
- The helper scripts manage structure and states only. Requirements,
  analysis, and decisions are written by the agent or by you.
- The planning keeps a story's short description once written. If the
  story was registered before its objective was filled in, edit that cell
  in `planning.md`; later syncs preserve it.
- Neither the skills nor the scripts commit or push.

## Diagnosis

| Message or symptom | Meaning | What to do |
| --- | --- | --- |
| `error: Invalid story code. Expected the project code, a hyphen and 3 or 4 digits, for example APP-DEMO-001.` | The story code is not valid. | Use uppercase segments and a number of 3 or 4 digits, for example `APP-DEMO-001`, or let `--next` choose the number. |
| `Invalid language code 'IT': use an ISO 639-1 code of two lowercase letters, such as en or it` | `--language` is not a two-letter lowercase code. | Pass the language of the document text as an ISO 639-1 code, for example `--language en`, or omit it to keep the project's language (English by default). |
| `skip` lines when creating a story | Those files already exist and were preserved. | Nothing, unless you intend to overwrite them with `--force`. |
| `error: task F01T03 not found in ...` | The task code is not in that tasklist. | Check the task code and the tasklist path. |
| `changes required` from `--check`, exit code 1 | The planning does not match the tasklists. | Run the same command without `--check`. |
| The planning shows `Describe the expected outcome.` | The story was registered before its objective was written. | Edit the description in `planning.md`. |
| `_docs` appears inside the JumpySpec clone | The clone was used as the project root. | Pass the sample project as `--project-root`, or open the agent in it. |
| The agent does not find the skill | The plugin is not loaded, or the path in the prompt is wrong. | See [troubleshooting](installation.md#troubleshooting) and check the path. |

When you report a problem, include the details listed in the
[README](../README.md#feedback-and-contributions).
