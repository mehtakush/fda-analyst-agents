# Changelog

Every release of the team agent template, newest first. `new-project.bat` reads the
version from the top-most `## [x.y.z] - YYYY-MM-DD` heading and records it in each new
project's `.template-version.json`, so add a new heading above the previous one for every
release.

## [2.0.1] - 2026-12-08

Event DIF Patch 12 update replacing `The Royal Queensland Show` (EKKA) product subsets
with `all` products across its 32 kept QLD stores.

### Changed

- Event DIF Patch 12 (2026-12-08) in `template/data/manual/dif_knowledge.json`, regenerated
  `template/data/library/dif_*.csv`, `template/data/README.md`, and
  `template/.github/instructions/dif-event-knowledge.instructions.md`: consolidated
  `The Royal Queensland Show` (EKKA, 2023–2027) across its 32 explicit Brisbane-area QLD
  stores from its previous `ACG` (`0010`) and `SCG` (60 nodes) product subsets to `all`
  products (node `00`), preserving all dates, `store` footprint, and
  `EKKAWED_QLD1`–`EKKAWED_QLD3` DIF ids, pruning the unreferenced EKKA product sets,
  renumbering subsequent product sets and records, and documenting the delete-before-add
  upload order and zero-overlap analysis.

## [2.0.0] - 2026-12-07

Single-entry `Orchestrator` workflow (no manual agent switching), independent per-project
local Git checkpointing with graceful non-Git fallback, and Event DIF Patch 11 updates.

### Added

- `template/.github/agents/orchestrator.agent.md`: single user-invocable `Orchestrator`
  agent (`Claude Opus 5.5 (copilot)`) that clarifies requests into a frozen `spec.md`,
  manages local project Git checkpoints, invokes hidden `Developer` and `Validator`
  subagents automatically (resuming unfinished runs and halting after two unchanged
  checkpoints), presents round reviews for the user's decision, freezes cumulative
  `spec-r<n>.md`, and closes with `PROMPT_LOG.md` plus a local commit.
- Independent per-project local Git initialization in `new-project.bat`: when `git` is
  available on `PATH`, creates a fresh local-only `.git` repository (no remote pointing to
  GitHub) with an initial baseline commit including `.template-version.json`, configuring
  repo-local fallback `user.name`/`user.email` inside that project's `.git/config` only
  when unset; skips cleanly with a notice when `git` is not installed.
- Automatic local project Git checkpoints (`Orchestrator` at task intake and default
  `Agent` before its first file change) and local closing commits with post-commit
  `data/library/` CSV row-count verification (`Orchestrator` after user acceptance),
  strictly isolated to each generated project's local repository while keeping
  `fda-analyst-agents` on GitHub strictly download-only.
- Event DIF Patch 11 (2026-12-02) additions in `template/data/manual/dif_knowledge.json`,
  regenerated `template/data/library/dif_*.csv`, `template/data/README.md`, and
  `template/.github/instructions/dif-event-knowledge.instructions.md`: eleven new
  store-level events (`DALBYSHOW`, `EINBUNPIN`, `GYMPIESHOW` with `GYMPIESHOW2`–`3`
  pending SAP creation, `MACKAYSHOW`, `PARKESELVIS`, `RELISHFOODWINE`, `ROCKHAMPTONSHOW`,
  `STKILDAFEST`, `SUNSHINECOASTSHOW`, `TOWNSVILLESHOW`, `WINTERMAGIC`), `G146` added to
  `Toowoomba Show Holiday`, and `G119` and `G155` added to `Gold Coast Show` (with
  accepted `Father's Day` overlaps).

### Changed

- `template/.github/agents/developer.agent.md` and `validator.agent.md`: made `Developer`
  a hidden subagent (`user-invocable: false`, `agents: []`, `Gemini 4 Neon (copilot)`, no
  `agent` tool) and updated `Validator` (`GPT-6.2 Sol (copilot)`) to be invoked directly
  by `Orchestrator`, compare changes/deletions against the local baseline via read-only
  Git when available, and complete full validation normally when Git is absent or waived.
- `template/.github/instructions/handover-protocol.instructions.md` and
  `template/.agent-workspace/` (`README.md` and all four blank forms): streamlined rounds
  to a 2-step `Developer` → `Validator` → `Orchestrator` review pass (removing
  post-validation Developer `§Round close` and `final:`), updated transition quotes
  (`T1`–`T7`, `T2a`, `T4a`, `H`), and kept the mandatory user decision gate after every
  round.
- `template/.github/copilot-instructions.md`,
  `template/.github/instructions/workspace-workflow.instructions.md`,
  `template/.github/instructions/knowledge-harness.instructions.md`,
  `template/.github/skills/summarize-knowledge/SKILL.md`,
  `template/.github/MAINTAINER.md`, `template/.github/prompts/README.md`, `README.md`, and
  `template/README.md`: updated onboarding, escalation cues, mirrored agent model table,
  Useful Prompts, FAQ, and local-Git vs download-only GitHub rules for `Orchestrator`
  (including an explicit guard against running `git init` or automatic checkpoints inside
  `template/`).
- `template/.github/instructions/business-context.instructions.md`: corrected `acg`
  expansion from `Article Commodity Group` to `ALDI Commodity Group`.
- Event DIF Patch 11 EKKA trim: narrowed `The Royal Queensland Show` (2023–2027) from
  `state: ["QLD"]` to 32 explicit Brisbane-area QLD stores (including deleting unrelated
  `G644` rows) across `dif_knowledge.json`, `dif_*.csv`, and
  `dif-event-knowledge.instructions.md`.

### Removed

- `template/.github/agents/coordinator.agent.md`: replaced by single-entry
  `template/.github/agents/orchestrator.agent.md`.

## [1.1.0] - 2026-11-27

Beginner-friendly onboarding, streamlined project creation, clearer agent handoffs, and a
binding download-only rule for the shared GitHub template repository.

### Added

- `template/.github/MAINTAINER.md`: consolidated maintainer and technical guide (opening
  `template/` for maintenance, context-loading architecture, agent model mirror table,
  reviewing `/summarize-knowledge` submissions, and release procedure).
- Binding download-only guardrail for the shared GitHub template repository
  (`https://github.com/shaochen-yu_aldisued/fda-analyst-agents.git`) in
  `template/.github/copilot-instructions.md`,
  `template/.github/instructions/workspace-workflow.instructions.md`, and
  `template/.github/agents/coordinator.agent.md` — teammate agents may help download
  updates locally but never commit, push, or open PRs back to GitHub.
- Copy-pasteable **Useful Prompts** cheat sheet in `README.md` (and summary in
  `template/README.md`) covering AI-assisted download-only template updates, checking
  template version, simple tasks, complex tasks with `Coordinator`, `/summarize-knowledge`,
  and refreshing shared datasets.

### Changed

- `README.md`: rewritten as a complete zero-experience onboarding and end-to-end workflow
  guide with GitHub ZIP download first, optional Git clone/pull using the real repository
  URL, VS Code & Copilot setup, simple vs complex task matrix, step-by-step agent-switching
  walkthrough, and beginner FAQ.
- `template/README.md`: refocused into a concise in-project quick-reference card, with
  technical harness and maintainer documentation moved to `template/.github/MAINTAINER.md`.
- `new-project.bat`: opens a Windows folder-picker dialog to choose the target parent
  folder directly (defaulting beside `template/` if cancelled or left blank), validates
  against creating inside `template/` or overwriting existing folders, and offers to open
  the new project in VS Code right away (showing manual `File > Open Folder` instructions
  if `code` is unavailable).
- `template/.github/copilot-instructions.md` and
  `template/.github/instructions/workspace-workflow.instructions.md`: upgraded Coordinator
  escalation prompts with explicit step-by-step Agent-picker switching cues for beginners.
- `template/.github/agents/coordinator.agent.md` and `developer.agent.md`: made
  user-facing handoff messages (`T1`, `T5`, `T6a`) clearer and friendlier while keeping all
  roles, models, boundaries, and protocol transition quotes intact.
- `template/.github/instructions/knowledge-harness.instructions.md`: updated references to
  account for `.github/MAINTAINER.md` (including the mirrored agent model table).
- Simplified the five project subfolder `README.md` files (`input/`, `work/`,
  `output/result/`, `output/upload/`, `knowledge-submissions/`) to concise plain-English
  cues.

## [1.0.0] - 2026-11-26

First packaged release of the team agent template.

### Added

- `template/`: the complete VS Code agent workspace — the `.github/` knowledge harness and
  the Coordinator, Developer and Validator agents, the `data/` library with its `scripts/`,
  `.agent-workspace/` forms, `.vscode/` settings and a blank `PROMPT_LOG.md`.
- Project folders inside the template, each with a `README.md`: `input/`,
  `output/result/`, `output/upload/`, `work/` and `knowledge-submissions/`.
- The `summarize-knowledge` skill (`/summarize-knowledge`): turns what a project learned
  into redacted knowledge cards for the template maintainer.
- `new-project.bat`: creates a clean, version-tagged project copy of `template/`.
- This changelog and the teammate quick-start `README.md`.

### Changed

- Deliverable folders moved from the former root `upload/` and `result/` to
  `output/upload/` and `output/result/`.
