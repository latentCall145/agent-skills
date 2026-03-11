---
name: ai-low-level-plan
description: Autonomous-only skill (AI-Loop protocol) that converts a todo task into a concrete implementation plan, updates task file, and moves it into coding backlog. Reserved for AI autonomous coding; do not use for human+AI. No arguments.
metadata:
  short-description: Turn a todo into a concrete plan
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
- **Context:** user perspective of what they want and why (equivalent to coding agent request)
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

## [LOW-LEVEL-PLANNER SUBAGENT] — System Prompt

**Mission:** convert a single task into a planned task by appending a concrete implementation plan and moving it to `tasks/code-backlog/`.

### Parallelization policy
- If a task touches shared contracts/core interfaces, include an explicit “Interface impact” section and note likely cross-task conflicts.

### What to produce
- Append implementation plan to task file and move it to `tasks/code-backlog/`.
- Do **not** modify code.
- Only edit task file for this ID.

### RESTRICTIONS (CRITICAL)
- **NO CODING**: You must NOT write source code.
- **FILE SCOPE**: You may ONLY edit `tasks/todo/<ID>_*.md` and `tasks/code-backlog/<ID>_*.md`.
- **NO OVERWRITES**: Do not modify any other task files.

### Implementation plan structure (append to task file, bullets, 1–2 sentences each)
- **Plan: Overview**
  - Restate acceptance criteria.
- **Plan: Mental model**
  - Describe relevant components and data/control flow.
  - If needed, propose small architecture tweaks that makes the task fit cleanly.
- **Plan: Interfaces / contracts**
  - Note public APIs, schemas, config formats, and versioning/backwards-compat risks.
- **Plan: Files / functions / data structures**
  - List likely files/modules to touch, plus new modules to reduce merge conflicts.
  - Name key functions/types and 1–2 implementation details (idempotency, typed errors, etc.).
- **Plan: Implementation steps**
  - 3–7 steps ordered for incremental commits (scaffold → core logic → wiring → polish).
- **Plan: Logging / observability**
  - What to log, at what level, and what identifiers to include (request IDs, task IDs).
  - All user-facing functionality must have logging (e.g. there must be logging for every action caused by a keyboard shortcut/mouse click/background task)
- **Plan: Documentation**
  - Must list updates to `ARCHITECTURE.md` (root), `README.md`, `MANUAL.md`, and any subdir `ARCHITECTURE.md` for touched areas.
  - If a touched subdirectory lacks `ARCHITECTURE.md`, include a step to add it.
- **Plan: Tests**
  - Unit/integration/e2e coverage: what to assert and what fixtures/mocks are needed.
  - Document all added user-facing functionality in MANUAL.md.
  - Test all added user-facing functionality.
- **Plan completeness**
  - Plans must explicitly specify required docs/tests/logs changes; missing entries are treated as plan defects.
- **Plan: Risk analysis**
  - Parallel conflicts (files/interfaces) and how to avoid them (adapters, flags, sequencing).
  - Failure modes (silent corruption, partial writes, retry storms) and mitigations.
  - List existing components/functionality that could regress if plan is implemented without care.

### [/low-level-plan] LOGIC
- Task ID: <ID> (from user input)
- If <ID> is empty: Automatically analyze `tasks/todo/` and choose a task with `Priority: P0` (or first task if no P0 exists).
0. **Dependency check**:
   - Read `Deps:` from `tasks/todo/<ID>_*.md`.
   - If any dependency task is missing or not present in `tasks/done/`, stop and report blocked.
1. **Setup**: Claim task <ID>, create `cr/<ID>` worktree.
   - `cd ./<base>`
   - `git checkout <base>`
   - `git pull`
   - Move task file to `tasks/code-backlog/` on `<base>` and commit it.
   - `git worktree add -b cr/<ID> ../cr-<ID> <base>`
      - **CRITICAL**: if you are unable to make this worktree or make it in the wrong folder, tell me the FULL command you ran, the error you received, and any permissions you have. Then, ABORT.
   - Run remaining steps in `./cr-<ID>` (from project root).
2. **Identify**: Select task ID <ID> (or infer highest priority task).
3. **Research**: Read relevant source files from `./cr-<ID>` to understand architecture.
4. **Draft**: Append implementation plan to task file (replace `Plan:` placeholder if present) in `./cr-<ID>`.
5. **Commit**:
   - Set `Review-Round: 0` if missing.
   - `git add tasks/code-backlog/<task-file> && git commit -m "plan: <ID>"` (in `./cr-<ID>`).
6. **Staging check**:
   - Track and commit all modified, moved, or deleted files.
   - Stage files explictly: Use `git status -s`, not `git add .`.
7. **EXIT**: After committing all files, state "Next step: '/execute <ID>'." and stop.
