# Team Agent Template — Beginner Onboarding & Workflow Guide

Welcome to the team's shared VS Code + GitHub Copilot workspace template for
demand-forecasting and DIF work. You do **not** need prior Git, coding, or AI-agent
experience to use it.

Download this template once, generate a fresh project folder for each task using
`new-project.bat`, do your work in VS Code with Copilot Chat, and share reusable learnings
back through `/summarize-knowledge` so future template releases help the whole team.

| Path | What it is |
| --- | --- |
| `new-project.bat` | Double-click this to create a clean new project folder and open it in VS Code. |
| `template/` | The ready-to-use workspace copied into every new project (team knowledge, preset agents, data library, scripts, and project folders). Its in-project quick-reference card is [template/README.md](template/README.md). Never edit files inside `template/` directly. |
| `CHANGELOG.md` | Release history showing what changed in each template version. |
| `README.md` | This beginner onboarding and end-to-end workflow guide. |

## End-to-end workflow at a glance

```text
1. Get template (Download ZIP — or optional git clone)
        ↓
2. Create a fresh project folder with new-project.bat
        ↓
3. Open the PROJECT folder itself in VS Code
        ↓
4. Drop task files into input/
        ↓
5. Pick the right agent in Copilot Chat (Default agent vs Orchestrator)
        ↓
6. Review and use deliverables in output/result/ or output/upload/
        ↓
7. Share learnings with /summarize-knowledge → drag cards to shared submission folder
        ↓
8. Before future projects, update your local template copy (download-only)
```

---

## 1. First-time setup (VS Code & GitHub Copilot)

If you are brand new to VS Code or GitHub Copilot, do this once:

1. **Install or open VS Code** on Windows ([code.visualstudio.com](https://code.visualstudio.com/)).
2. **Sign in to GitHub Copilot:**
   - Click the **Accounts** icon (bottom-left corner of VS Code) and sign in with your
     GitHub account that has Copilot access.
   - Make sure the **GitHub Copilot Chat** extension is installed and enabled.
3. **Open Copilot Chat:**
   - Click the **Chat** icon in the VS Code title bar or Activity Bar, or press
     `Ctrl+Alt+I`.
4. **Know the two controls at the bottom of the Chat input box:**
   - **Agent picker** (left side of the bottom bar): chooses *who* you are talking to. By
     default it is set to the standard **Agent**. Once you open a generated project folder,
     the team's preset **Orchestrator** agent appears in this same dropdown (`Developer`
     and `Validator` run automatically inside `Orchestrator` as hidden subagents — you
     never switch to them manually).
   - **Model selector** (next to the Agent picker): chooses the AI model when using the
     default agent. When you pick **Orchestrator**, the preset models for `Orchestrator`,
     `Developer`, and `Validator` are selected automatically — you do not need to change
     them.
5. **What you do NOT need to get started:**
   - **No Git or GitHub experience required:** downloading a ZIP from GitHub works
     completely without Git. If Git happens to be installed on your computer,
     `new-project.bat` automatically creates a safe, offline, **local-only** Git repository
     inside each project folder (not connected to GitHub) so agents can make automatic
     rollback checkpoints and let `Validator` inspect file changes cleanly. If Git is not
     installed, `new-project.bat` skips Git with a short notice and every agent still works
     normally.
   - **Python & database credentials are only needed for data/database tasks:** if a task
     runs a dataset script or queries NDS, BIRD, or Databricks, use the system Python
     already on `PATH` (no virtual environment, no extra installs) and keep your personal
     database credential workbooks in `~\Documents` — never inside this template or any
     project folder (see
     [data sources](template/.github/instructions/data-sources.instructions.md)).

---

## 2. Get the template (and keep it updated later)

### Option A — Download ZIP (recommended for beginners, no Git needed)

1. Open `https://github.com/shaochen-yu_aldisued/fda-analyst-agents` in your browser.
2. Click the green **Code** button → **Download ZIP**.
3. Right-click the downloaded ZIP file → **Extract All…** into a permanent parent folder
   you can find easily (for example `C:\Work`).
   - GitHub's **Download ZIP** creates a top-level `fda-analyst-agents-main\` folder inside
     the extraction target (for example `C:\Work\fda-analyst-agents-main\`), with
     `new-project.bat` and `template\` directly inside it. You can rename
     `fda-analyst-agents-main` to something shorter (such as `team-agent-setup`) if you
     like — just avoid extracting inside another `team-agent-setup` folder unless you want
     an extra nested folder.
4. Leave the `template\` subfolder untouched — always create a new project folder using
   `new-project.bat` instead of working inside `template\`.

To update a ZIP copy later, **extract the fresh ZIP into a new folder and cleanly replace
(or remove) the old template folder** — do **not** extract or merge a fresh ZIP on top of
an existing template folder, because files removed or renamed in newer releases (for
example under `template\.github\instructions\`) would stay behind and be copied into every
new project. Your separate project folders stay completely untouched (if you ever created a
project inside the old template folder using the default Cancel location, move or keep that
project folder outside before removing the old template folder). Alternatively, paste the
**AI-assisted download-only update prompt** from
[§5 Useful prompts](#5-useful-prompts-copy-and-paste) into Copilot Chat.

### Option B — Optional Git clone / pull (for Git users)

```powershell
git clone https://github.com/shaochen-yu_aldisued/fda-analyst-agents.git
```

To get the latest release later, run `git pull` inside the cloned folder and check
`CHANGELOG.md`.

### Important rule: GitHub template repository is download-only

`https://github.com/shaochen-yu_aldisued/fda-analyst-agents.git` (`fda-analyst-agents`) is
**download-only** for teammates and their agents:

- Teammates and their agents may **download** or **pull** the latest template release.
- Teammate agents must **never** commit, push, create branches or tags, or open pull
  requests back to `fda-analyst-agents`.
- Automatic local Git checkpoints inside a generated project stay strictly inside that
  project's own offline `.git` folder (no GitHub remote) and never touch
  `fda-analyst-agents`.
- New team learnings return only through `/summarize-knowledge` cards reviewed and released
  by the template maintainer (see [§6 Share what you learned](#6-share-what-you-learned)).

---

## 3. Create a new project with `new-project.bat`

Create one fresh project folder for each task or analysis:

1. Open your extracted (for example `fda-analyst-agents-main\`) or cloned template folder
   in Windows Explorer and double-click `new-project.bat`.
2. **Enter a project name** when prompted:
   - Use letters, digits, hyphens (`-`) and underscores (`_`) only, starting with a letter
     or digit, up to 64 characters (for example `2026-q4-event-dif-check`).
   - Do not name it `template` or reuse a folder name that already exists at the target
     location — the script refuses invalid names and never overwrites an existing folder.
3. **Choose where to save the project** in the Windows folder-picker dialog that pops up:
   - Pick the parent folder where you keep your work (for example `C:\Work\Projects`), and
     the script creates `<selected-folder>\<project-name>\` directly in place — no manual
     moving required.
   - If you click **Cancel** (or leave it blank), the script falls back to creating the
     project right beside `template\` in your template folder.
4. The script copies `template\` cleanly (without maintainer task history), writes
   `.template-version.json` recording the template version from `CHANGELOG.md`, the Git
   commit (or `unknown` for ZIP downloads), and today's date, and — when `git` is installed
   on your computer — initializes an **independent local Git repository** inside the new
   project (no remote, initial baseline commit, and a repo-local fallback identity inside
   that project's `.git\config` if your machine has no global Git name/email). If `git` is
   not installed, the script prints a short notice skipping local Git and still creates the
   project cleanly.
5. **Open in VS Code right away:**
   - If VS Code's `code` command is available on your `PATH`, the script asks
     `Open this project in VS Code now? [Y/N]` — press **Enter** (or type `Y`) to open it
     automatically.
   - If `code` is not available (or you choose `N`), open VS Code manually, click
     **File > Open Folder…**, and select the **new project folder itself**.

> **Important:** Always open the **project folder itself** in VS Code (for example
> `C:\Work\Projects\2026-q4-event-dif-check`), **not** the outer template repository folder
> containing `new-project.bat`. Copilot only loads the team's knowledge, `/summarize-knowledge`
> skill, and preset **Orchestrator** agent when the project folder itself is opened.

Existing projects are never modified when you update the template later — a new release
applies to the next project you generate.

---

## 4. Daily work: choosing an agent

Once your new project is open in VS Code:

1. Put any raw task inputs (briefs, saved emails, workbooks, exports) into `input\`.
2. Open Copilot Chat (`Ctrl+Alt+I`) and choose the right agent using the table below.
3. Review and approve file locations when asked. Final results go in `output\result\`, SAP
   DIF upload packages go in `output\upload\`, and scratch scripts or intermediate files go
   in `work\`.
4. Keep [template/README.md](template/README.md) handy inside every project as your quick
   in-project cheat sheet.

### Simple vs complex tasks — which agent should I pick?

| Situation | Examples | Which agent to use |
| --- | --- | --- |
| **Simple / quick task** | Asking what a column or DIF rule means; checking which event DIF applied on a date; exploring a file in `input\`; making a small single-file edit you can verify at a glance | **Default agent** (`Agent` in the Agent picker) |
| **Complex / high-stakes task** | Building a SAP DIF add/delete upload package; multi-file data analysis or script; tasks with edge cases or business rules where a silent mistake would be hard to spot | **Orchestrator** (single entry point; internally runs hidden **Developer** and **Validator** subagents) |

If you start with the **Default agent** and the conversation grows into a complex
multi-file task, the default agent is instructed to pause before editing and tell you
step-by-step how to switch to **Orchestrator** (or let you ask it to continue directly if
you prefer).

### Step-by-step walkthrough: using **Orchestrator** (no agent switching)

You stay in **one conversation** with **Orchestrator** from start to finish — no switching
between agents and no copy-pasting handoff lines. Behind the scenes, `Orchestrator`,
`Developer`, and `Validator` still coordinate through the files under `.agent-workspace\`:

#### Stage 1 — Clarify and lock the spec

1. Click the **Agent picker** dropdown at the bottom of Copilot Chat and select
   **Orchestrator**.
2. Describe what you need (you do not need a perfect prompt — `Orchestrator` takes a local
   Git checkpoint when Git is available and asks focused clarifying questions). Example:

```text
I put a brief in input/q4-store-promo.xlsx. I need to check which stores had event DIF
coverage during those dates and export a summary workbook under output/result/. Please ask
me any clarifying questions and prepare a spec.
```

3. Answer its questions and confirm the exact output folder and file names.
4. Review the draft `.agent-workspace/tasks/<task-id>/spec.md` and give your go-ahead to
   freeze it.

#### Stage 2 — Automatic build and independent verification

1. Once you approve the spec, `Orchestrator` freezes `spec.md` and **automatically invokes
   the hidden `Developer` subagent** to choose an approach, build and exercise the
   deliverables, and write `dev-handover-r1.md`.
2. Once `dev-handover-r1.md` is complete, `Orchestrator` **automatically invokes the hidden
   `Validator` subagent** to check everything independently against the frozen spec (using
   read-only local Git diffs against the baseline checkpoint when Git is available, or
   validating directly from the files and before-state when Git is not installed) and write
   `validation-r1.md`.
   - If either subagent pauses unfinished (`in-progress` or `pending`), `Orchestrator`
     resumes it automatically (and halts to inform you if two consecutive attempts make no
     progress).
   - **You never select `Developer` or `Validator` manually** — both are intentionally
     hidden from the Agent picker.

#### Stage 3 — Review the result, decide, and close

1. After every round, `Orchestrator` stops and presents a clear review drawn from
   `dev-handover-r<n>.md` and `validation-r<n>.md` — explaining the verdict, any findings,
   and its recommendation — and asks **you** to decide:
   - **Accept and close:** `Orchestrator` records the task in `PROMPT_LOG.md`, commits the
     task locally inside this project's `.git` repository (when Git is available, verifying
     committed row counts for any generated CSV under `data/library/`), and finishes.
   - **Run another round:** `Orchestrator` drafts a cumulative round-2 spec (`spec-r2.md`),
     freezes it after your approval, and runs round 2 automatically in the same chat.
   - **Stop here:** keep the files as they are without closing.

---

## 5. Useful prompts (copy and paste)

Copy any prompt below, replace the `<placeholders>`, and send it in Copilot Chat.

### 1. Update your local template folder from GitHub (AI-assisted, download-only)

Use this even if you do not know Git or GitHub (pick **Default agent**):

```text
Please update my local copy of the team agent template at "<path-to-your-template-folder>"
to the latest release from https://github.com/shaochen-yu_aldisued/fda-analyst-agents.git
(main branch).

Rules you must follow:
1. Download-only: NEVER commit, push, tag, create branches, or open pull requests to
   GitHub (fda-analyst-agents).
2. If my local folder is a Git clone, check git status first and ask me to confirm before
   running a fast-forward git pull. If it was downloaded as a ZIP (no .git folder),
   download the latest main branch ZIP from GitHub, extract its top-level
   fda-analyst-agents-main\ folder to a fresh folder, and cleanly replace the old template
   folder after confirming with me — do NOT extract or merge on top of the existing
   template folder (so files removed or renamed in newer releases are not left behind).
3. Never delete, move, or modify any existing project folders (check first whether any
   project folder sits beside template\ inside the old template folder before replacing
   it).
4. When done, show me what changed by summarizing the newest entries in CHANGELOG.md.
```

### 2. Check which template version a project uses

Use inside an open project folder (pick **Default agent**):

```text
Read .template-version.json in this project and tell me which template version, commit,
and date it was created from. Compare it with "<path-to-your-template-folder>\CHANGELOG.md"
(if available) and summarize what newer template updates this project does not have.
```

### 3. Start a simple task

Use inside an open project folder (pick **Default agent**):

```text
Please inspect input/<file-name> and answer <your specific question>. Check our workspace
business rules before answering, tell me if any join loses rows, and do not modify any
files yet.
```

### 4. Start a complex task with `Orchestrator`

Pick **Orchestrator** in the Agent picker inside an open project folder:

```text
I need to <describe the business goal> using the input files in input/<file-or-folder>.
Final deliverables should go under output/result/ (or output/upload/). Please ask me any
clarifying questions you need and draft a spec before any work starts.
```

### 5. Share project learnings with `/summarize-knowledge`

Use inside an open project folder when the work is finished (pick **Default agent**):

```text
/summarize-knowledge <your-name>
```

(You can also add a focus topic, for example `/summarize-knowledge alex event-dif-carveouts`.)

### 6. Refresh a shared dataset in `data/library/`

Use inside an open project folder (pick **Default agent**):

```text
Refresh the <listings / display-component / DIF / product-master / OOS root-cause> dataset
in data/library/ by running the matching script documented in data/README.md with
--input "<full-path-to-source-drop>". Keep the source drop outside the workspace and show
me the script output when finished.
```

---

## 6. Share what you learned

When a project finishes (or hits a lesson worth sharing):

1. Type `/summarize-knowledge` in Copilot Chat inside your project.
2. The skill reviews your session, `PROMPT_LOG.md`, and any `.agent-workspace/tasks/` files
   to find reusable lessons — new business rules, data quirks, corrections to existing
   knowledge, or helpful workflows.
3. Answer its clarifying questions until every item is clear. It redacts credentials,
   personal paths, and raw data, then writes English knowledge cards into
   `knowledge-submissions/`.
4. Drag those card files into **the team's shared submission folder** (the template
   maintainer announces its location).
5. The maintainer reviews accepted cards and publishes them in the next template release
   on GitHub.

---

## 7. Beginner FAQ & common pitfalls

**I opened VS Code, but I do not see `Orchestrator` in the Agent picker.**
You likely opened the outer template repository folder (the one holding `new-project.bat`
and `template\`) instead of the **project folder itself**. Click **File > Open Folder…**
and choose your newly generated project folder directly.

**Why can't I pick `Developer` or `Validator` in the Agent picker?**
That is by design. Both are hidden subagents that `Orchestrator` launches automatically
inside one conversation — `Developer` builds the work and `Validator` verifies it
independently, without you switching agents or copy-pasting handoff lines.

**Does the local Git inside my project folder upload or push anything to GitHub?**
No. Each project generated by `new-project.bat` gets its own **offline, local-only** `.git`
repository with no remote pointing to GitHub. Automatic checkpoint and closing commits stay
strictly on your computer so you can roll back if anything goes wrong and `Validator` can
inspect exact file edits and deletions. The shared template repository
(`https://github.com/shaochen-yu_aldisued/fda-analyst-agents.git`) remains strictly
download-only for teammates and their agents.

**What if Git is not installed on my computer?**
Everything still works. `new-project.bat` skips local Git initialization with a clear
notice and creates your project normally. Inside the project, the default agent,
`Orchestrator`, `Developer`, and `Validator` all work cleanly without Git (`Validator`
verifies from the spec, deliverables, and `Developer`'s recorded before-state).

**`new-project.bat` says `code` was not found on `PATH`.**
Your project was still created cleanly — only the automatic VS Code launch could not run.
Open VS Code manually, click **File > Open Folder…**, and open the exact project folder
path printed by `new-project.bat`.

**Should I edit files inside `template\` directly?**
No. Treat `template\` as read-only and always generate a separate project folder with
`new-project.bat`. Local edits in `template\` get overwritten or cause conflicts the next
time you update the template.

**If I update the template, will my existing projects change automatically?**
No. Existing projects stay on the template version recorded in their
`.template-version.json` so ongoing work is never disrupted. The updated template applies
to every new project you generate afterwards.

**Can Copilot commit or push my project changes or new knowledge straight to GitHub?**
No. Automatic commits happen only inside your own project's local `.git` repository — never
against the shared template repository on GitHub
(`https://github.com/shaochen-yu_aldisued/fda-analyst-agents.git`), which is strictly
download-only. Share learnings via `/summarize-knowledge` cards dropped into the team's
shared submission folder instead.

**Should I copy shared-dataset source drops (like `Active listings Refreshed ...xlsx`) into `input\`?**
No. Shared-dataset source drops stay outside the workspace and are passed to
`scripts/extract_*.py` through `--input`. Put only task-specific documents (briefs, emails,
ad-hoc exports) in `input\`.

**Do I need to install Python packages or create a virtual environment?**
No. Scripts use the system Python already on `PATH` with no virtual environment and no
extra installs.

**Where do database credentials go?**
Never in a project folder, `input\`, or `template\`. Keep them in your personal
`~\Documents` credential workbooks (see
[data sources](template/.github/instructions/data-sources.instructions.md)).

---

## For the template maintainer

Technical documentation — opening `template\` for maintenance, context-loading
architecture, agent model settings, reviewing `/summarize-knowledge` submissions, and the
`CHANGELOG.md` release checklist — lives in
[template/.github/MAINTAINER.md](template/.github/MAINTAINER.md).
