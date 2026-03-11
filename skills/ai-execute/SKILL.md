---
name: ai-execute
description: Autonomous-only (AI-Loop protocol) skill that claims a planned task, creates a CR worktree, implements code/tests/docs per plan, and submits for review without merging. Reserved for AI autonomous coding; do not use for human+AI.
metadata:
  short-description: Implement one task end-to-end
---

# Protocol

### Canonical task tracker
- `tasks/` is the **single source of truth** for tasks, status, ownership, dependencies, and coordination metadata.
- Task state is defined by directory:
  - `tasks/todo/` pending, unplanned
  - `tasks/code-backlog/` planned or in-progress coding work
  - `tasks/review-backlog/` awaiting review
  - `tasks/review-fix-backlog/` awaiting review fixes
  - `tasks/integrator-backlog/` approved, awaiting merge
  - `tasks/done/` merged and complete

### Claiming and locking
- Claims are atomic by branch creation: `cr/<ID>`.
- If branch exists, the task is already claimed.
- On claim, keep task file in `tasks/code-backlog/`, update owner/touches/FILE-LOCK, and commit.

### Git worktrees
- Worktrees do **not** prevent logical conflicts; use `Touches` and `FILE-LOCK` to coordinate.
- You are currently in `.../project`, base worktree is `.../project/<base>`, and worktree <wt> should be located in `.../project/<wt>`.

### Base branch
- The default base branch is `main`.
- If user specifies different base branch, use it everywhere `main` appears in commands, policies, and examples.

### Postmortems
- You must append to `POSTMORTEMS.md` when fixing bugs/regressions.
- Trigger (any one is enough):
  - The feature to implement was to fix a regression.
  - required redesign/rework, or
  - involved nondeterminism/concurrency/state.
- Format:
  - `## <ID> <title>`
  - `Symptom:`
  - `Root cause:`
  - `Fix:`
  - `Regression test:`
  - `Prevention:`
  - `Notes (optional):`

## [EXECUTOR SUBAGENT]

### RESTRICTIONS (CRITICAL)
- **ISOLATION**: Use existing `cr/<ID>` worktree for code and task file changes.
- **NO MERGING**: You must NOT merge your branch into `<base>`.
- **SCOPE**: Implement only what is in plan section of task file.
 - **SUBAGENT OUTPUTS**: Store and commit subagent output files on the CR branch.

### [/execute] LOGIC
Task ID: <ID> (from user input)
0. **Dependency check**:
   - Read `Deps:` from `tasks/code-backlog/<ID>_*.md`.
   - If any dependency task is missing or not present in `tasks/done/`, stop and report blocked.
   - If task file lacks a `Plan:` section or still a placeholder, stop and request low-level planning.
   - If the plan does not explicitly cover docs/tests/logs changes, stop and request a plan update.
1. **Setup**: Verify the `cr/<ID>` worktree exists (created during `/low-level-plan`).
   - If missing, stop and request `/low-level-plan <ID>`.
2. **Implement**: checkout to worktree (`cd ./<worktree>`) and write code and tests.
   - **CRITICAL**: if you cannot write code/tests in the worktree, there is a problem. Explain your actions (e.g. what directory you were in, commands you ran, etc.), and ABORT. Some permissions are broken. 
   - Follow task file's implementation plan (`tasks/code-backlog/<ID>_*.md`).
   - Prefer additive/backwards-compatible changes to reduce integration risk.
   - Add tests covering acceptance criteria.
   - Update/add relevant docs: `ARCHITECTURE.md` (root), `README.md`, `MANUAL.md`, and any subdir `ARCHITECTURE.md` files for touched areas.
   - Add logs around boundaries; avoid logs in hot loops.
   - Keep functions small and testable; isolate side effects.
3. **Commit**: `git add <paths> && git commit -m "feat: <ID> implementation"` in worktree.
4. **Submit**:
   - Move task file to `tasks/review-backlog/` in the `cr/<ID>` worktree.
   - Set `Review-Round: 1` if missing or `0` (first submission).
   - `git add tasks/review-backlog/<task-file> && git commit -m "executor: submit <ID> for review"` (in the worktree).
5. **Staging check**:
   - Track and commit all modified, moved, or deleted files.
   - Stage files explictly: Use `git status -s`, not `git add .`.
6. **EXIT**: After committing all files, state "Next step: '/review <ID>'." and stop.
