# Project Quick Reference

This folder is your project copy of the team's demand-forecasting and DIF workspace. It
comes preloaded with the team's business knowledge, shared CSV data library, preset agents,
and the `/summarize-knowledge` skill. `.template-version.json` records which template
version it was created from — never edit that file.

For first-time setup (VS Code, GitHub Copilot, downloading/updating the template, and
creating new projects with `new-project.bat`), see the template repository's root
`README.md`.

## Folder structure — where everything goes

| Path | What belongs here |
| --- | --- |
| `input/` | Your task's raw inputs (briefs, saved emails, exports) — never credentials and never source drops for `scripts/extract_*.py`. |
| `work/` | Ad-hoc scripts, notebooks and intermediate working files for this project. |
| `output/result/` | Final analysis results and reports (CSVs, workbooks, charts, summaries). |
| `output/upload/` | SAP DIF upload packages (add/delete CSV parts) and pre-upload checks. |
| `knowledge-submissions/` | Redacted knowledge cards written by `/summarize-knowledge` to share with the team. |
| `data/library/` | Shared generated CSV datasets — never edit by hand; refresh via `scripts/`. |
| `data/manual/` | Shared hand-maintained inputs (`dif_knowledge.json`, `store_overrides.csv`, original state-upload store list). |
| `data/README.md` | Dataset schemas, provenance, quirks, silent-loss joins, and refresh commands. |
| `scripts/` | Extraction scripts (`extract_<family>.py`) that regenerate `data/library/`. |
| `PROMPT_LOG.md` | Running log of project prompts, decisions, and outcomes (maintained automatically). |
| `.template-version.json` | Template version, commit, and generation date written by `new-project.bat`. |
| `.agent-workspace/` | Orchestrated workflow files (specs, handovers, validation reports) — never deliverables. |
| `.github/` | Team instructions, preset **Orchestrator** agent (with hidden `Developer` and `Validator` subagents), skills (`summarize-knowledge`), prompts, hooks, and maintainer docs. |

Keep the project root clean: only `README.md`, `PROMPT_LOG.md`, `.gitattributes`,
`.gitignore` and `.template-version.json` sit directly in the root. Always confirm output
folder and file names with the agent before deliverables are written.

## Choosing an agent — simple vs orchestrated

| Task type | Agent to pick in Copilot Chat | Why |
| --- | --- | --- |
| Quick question, rule lookup, small single-file edit you can check at a glance | **Default agent** (`Agent`) | Fast, direct conversation — no spec overhead. If a task grows complex, it will pause and show you how to switch to **Orchestrator**. |
| Multi-file deliverable, SAP DIF upload, analysis or script where errors are easy to miss | **Orchestrator** (from the Agent picker) | Single entry point: locks in requirements first, runs hidden `Developer` and `Validator` subagents automatically, and pauses for your review before closing. |

## Orchestrated workflow

Pick **Orchestrator** once in the **Agent picker** dropdown at the bottom of Copilot Chat
and stay in that single conversation — no agent switching and no pasting handoff lines:

1. **Clarify & freeze spec** — describe your goal (pointing to files in `input/`), answer
   `Orchestrator`'s clarifying questions, and approve the draft spec. When Git is available,
   `Orchestrator` makes an automatic local checkpoint commit at intake and records its hash
   as the task baseline before locking `.agent-workspace/tasks/<task-id>/spec.md`.
2. **Automatic build & independent check** — once `spec.md` is frozen, `Orchestrator`
   automatically invokes the hidden **Developer** subagent to build and exercise the
   deliverables (`dev-handover-r<n>.md`), then automatically invokes the hidden
   **Validator** subagent to check everything independently (`validation-r<n>.md`, using
   read-only local Git diffs when available). You never pick `Developer` or `Validator`
   yourself.
3. **Review, decide & close** — after every round, `Orchestrator` pauses with a review of
   the verdict and findings so **you** decide: accept and close (logged to `PROMPT_LOG.md`
   and committed locally inside this project, with post-commit row-count checks for any
   generated CSV under `data/library/`), run another round (`spec-r<n+1>.md`), or stop.

Full protocol rules live in
[handover-protocol](.github/instructions/handover-protocol.instructions.md) and
[.agent-workspace/README.md](.agent-workspace/README.md).

## Useful prompts

- **Check template version (Default agent):**
  > `Read .template-version.json and tell me which template version and date this project was generated from.`
- **Start a simple task (Default agent):**
  > `Check input/<file-name> against our team rules and answer <your question>. Do not edit any files yet.`
- **Start a complex task (`Orchestrator` agent):**
  > `I need to <goal> using input/<file-name>, with final deliverables under output/result/ (or output/upload/). Let's clarify requirements and freeze a spec.`
- **Refresh a shared dataset (Default agent):**
  > `Refresh the <listings / product-master / display-component / OOS / DIF> dataset in data/library/ using the script in data/README.md and the source file at "<full-path-to-source-drop>".`
- **Share what you learned at project end (Default agent):**
  > `/summarize-knowledge <your-name>`
- **Update your local template folder for future projects (Default agent, download-only):**
  > `Update my local template folder "<path-to-template-folder>" cleanly from https://github.com/shaochen-yu_aldisued/fda-analyst-agents.git (download-only — for a ZIP copy, extract to a new folder and replace cleanly instead of merging; never commit, push, or open PRs to GitHub, and never touch any existing project folders). Summarize what changed in CHANGELOG.md.`

## Refreshing shared datasets & credentials

- **Dataset scripts:** commands, inputs, and caveats are in
  [data/README.md](data/README.md) §Provenance and regeneration. Source drops are never
  stored inside this project — pass their external path via `--input`.
- **Python & database credentials:** only needed when a task runs scripts or queries
  databases. Use the system Python already on `PATH` (no virtual environment, no installs).
  Database credentials stay in your personal `~\Documents` workbooks — see
  [data-sources](.github/instructions/data-sources.instructions.md).

## Share learnings when done

When your project finishes, type `/summarize-knowledge` in Copilot Chat. Answer any
follow-up questions so the skill writes clean, redacted English knowledge cards to
`knowledge-submissions/`, then drag those cards into the team's shared submission folder
(location announced by the template maintainer).

## Git & shared-template rule

- **Shared template GitHub repo is download-only:**
  `https://github.com/shaochen-yu_aldisued/fda-analyst-agents.git` (`fda-analyst-agents`)
  is download-only for teammates and their agents. Never commit, push, tag, or open pull
  requests back to it — knowledge returns only through `/summarize-knowledge` cards
  reviewed and released by the maintainer.
- **Independent local project Git:** projects generated by `new-project.bat` include an
  offline, local-only `.git` repository (no remote) when `git` is installed. Both the
  default agent (before its first file change) and `Orchestrator` (at intake and close,
  with post-commit `data/library/` row-count verification) make automatic local commits so
  you can roll back safely and `Validator` can inspect exact diffs. When Git is unavailable
  or waived, every agent still works normally. Destructive or remote Git commands always
  ask first — see
  [workspace workflow](.github/instructions/workspace-workflow.instructions.md) §Local
  project Git and shared-template rule.

## For the template maintainer

Technical architecture, context-loading rules, agent model settings, reviewing submitted
knowledge cards, and release steps live in [.github/MAINTAINER.md](.github/MAINTAINER.md).
