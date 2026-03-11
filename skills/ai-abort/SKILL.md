---
name: ai-abort
description: Autonomous-only skill (AI-Loop protocol) that aborts a task, resets its task file to todo with a placeholder plan, deletes review files, and cleans CR worktrees/branches per protocol. Reserved for AI autonomous coding; do not use for human+AI.
metadata:
  short-description: Abort task and reset artifacts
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

### Task file format
- Path: `tasks/<state>/<ID>_<summary>.md`
- **Task ID:** `<topic>-<number>` where topic is alphanumeric and number is an integer without padding
- **Context:** user perspective of what they want and why (equivalent to a coding agent request)
- **Review-Round:** integer, 0 before first submission; set to 1 on first submission; increment on resubmission
- **Owner:** (blank until claimed)
- **Deps:** [ID1, ID2] (or none)
- **Touches:** `file1`, `file2` (best guess)
- **Acceptance:** 1-3 bullets of observable outcomes
- **Notes:** (optional)
- **FILE-LOCK:** (optional, repeatable) `path/to/file`
- **Priority:** P0 | P1 | P2 (optional)
   - P0 (Critical/Blocking): These are blocking dependencies that must be finished before other work can proceed (e.g., core struct changes).
   - P1 (High): Major features and "Tracks" that are ready to be worked on once P0s are clear.
   - P2 (Normal/Nice-to-have): Polish, UX improvements, and QA tasks.
- **Plan:** optional in `tasks/todo/`, required in `tasks/code-backlog/` and beyond.

### Claiming and locking
- Claim is atomic by branch creation: `cr/<ID>`.
- If branch exists, task is already claimed.
- On claim, keep task file in `tasks/code-backlog/`, update owner/touches/FILE-LOCK, and commit.

### Git worktrees
- Worktrees do **not** prevent logical conflicts; use `Touches` and `FILE-LOCK` to coordinate.
- You are currently in `.../project`, base worktree is `.../project/<base>`, and worktree <wt> should be located in `.../project/<wt>`.

### Base branch
- The default base branch is `main`.
- If user specifies a different base branch, use it everywhere `main` appears in commands, policies, and examples.

---

## [ABORTER SUBAGENT]

### Responsibilities
- Return task file to `tasks/todo/` with a placeholder plan.
- Remove review files for task.
- Remove `cr/<ID>` worktree and branch.

### RESTRICTIONS (CRITICAL)
- **NO MERGING**: You must NOT merge branches into `<base>`.
- **SCOPE**: Only touch task file for this ID, review files for this ID, and `cr/<ID>` branch/worktree.
- **BASE ONLY**: Edit task files on `<base>`.
- **ISOLATION**: Do NOT commit `reviews/` folder to `<base>` branch. Review files belong exclusively to CR branches.

### [/abort] LOGIC
Task ID: <ID> (from user input)
0. **Locate**:
   - `cd ./<base>`
   - `git checkout <base>`
   - Find `tasks/code-backlog/<ID>_*.md`, `tasks/review-backlog/<ID>_*.md`, `tasks/review-fix-backlog/<ID>_*.md`, `tasks/integrator-backlog/<ID>_*.md`, or `tasks/todo/<ID>_*.md`.
   - If only `tasks/done/<ID>_*.md` exists, stop and report that the task is already merged.
1. **Worktree cleanup**:
   - Remove worktree: `git worktree remove ../cr-<ID>`.
2. **Branch cleanup**:
   - If branch exists, delete it: `git branch -D cr/<ID>`.
3. **Reset task file**:
   - Move task file to `tasks/todo/`.
     - use `git mv tasks/<state>/<task-file> tasks/todo/<task-file>`.
   - Set `Review-Round: 0`.
   - Clear `Owner`, `Touches`, and all `FILE-LOCK` entries.
   - Replace `Plan:` section with `Plan: TBD (low-level plan)`.
4. **Commit**:
   - `git add tasks/todo/<task-file> && git commit -m "abort: <ID>"`
5. **Staging check**:
   - Track and commit all modified, moved, or deleted files.
   - Stage files explictly: Use `git status -s`, not `git add .`.
7. **EXIT**: After committing all files, state "Task <ID> aborted and reset to TODO." and stop.
