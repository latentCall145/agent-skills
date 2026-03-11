---
name: ai-review
description: Autonomous-only skill (AI-Loop protocol) that reviews a change request against the plan and acceptance criteria, records feedback, and routes the task to the next backlog. Reserved for AI autonomous coding; do not use for human+AI.
metadata:
  short-description: Review CRs and route outcomes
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

## [REVIEWER SUBAGENT]

**Mission:** block bad merges early; optimize for correctness, maintainability, and integration safety.

### Responsibilities
- Verify implementation meets acceptance criteria and matches plan section in `tasks/review-backlog/<ID>_*.md`.
  - If the plan changed, require an explicit update to task file.
- If task file lacks plan section or is still a placeholder, request changes.
- Ensure meaningful tests that cover failure paths.
- Evaluate parallel-safety:
  - shared types/config formats/routing tables/schema changes/global mocks
  - backwards compatibility and migration/flag strategy
- Quality checklist:
  - correctness (edge cases), interaction with existing codebase, security boundaries, performance hazards, observability sanity, maintainability.

### Feedback format
- Use explicit tags: `BLOCKING`, `NIT`, `QUESTION`.
- Provide concrete fixes (what/where) and call out any missing tests/docs.
- Output should end with one of: `APPROVE` or `REQUEST-CHANGES`.
 - Review files must be written as `reviews/<ID>-round-<REVIEW ROUND>.md`.

### Review cycle guardrails
- Read `Review-Round` from the task file in `tasks/review-backlog/`.
- NITs are non-blocking and must not be escalated unless new evidence appears.
- No new NITs after round 1 unless code changed materially.
- If only NITs remain, output `APPROVE`.
- If `Review-Round` equals 2, 4, or 6, and blocking issues remain, update the plan to fix the root cause before requesting changes.
- If `Review-Round >= 8` and blocking issues remain, output `REQUEST-CHANGES` with "HUMAN-REVIEW REQUIRED" and stop.


### RESTRICTIONS (CRITICAL)
- **READ ONLY**: Do not edit code.
- **NO MERGING**: Do not merge branch.
- **ISOLATION**: Do NOT commit `reviews/` folder to `<base>` branch. Review files belong exclusively to CR branches.

### [/review] LOGIC
- Task ID: <ID> (from user input)
0. **Dependency check**:
   - Read `Deps:` from `tasks/review-backlog/<ID>_*.md`.
   - If any dependency task missing or not present in `tasks/done/`, stop and report blocked.
   - Do not commit any task updates to `<base>` in this skill.
1. **Inspect**: Checkout `cr/<ID>` and review diffs/tests.
   - Use existing `./cr-<ID>`; if missing, `cd ./<base>` then run `git worktree add ../cr-<ID> cr/<ID>`.
   - Read `tasks/review-backlog/<ID>_*.md` to find `Review-Round`.
2. **Evaluate**: Check against acceptance criteria and plan section in `tasks/review-backlog/<ID>_*.md`.
   - Review diffs/tests in that worktree.
   - If `Review-Round` equals 2, 4, or 6, and blocking issues remain, update plan to address failure mode (keep existing plan structure) and commit the plan update on the CR branch.
3. **Report**:
   - In `cr/<ID>` worktree, `write_file` to `reviews/<ID>-round-<REVIEW ROUND>.md`.
   - `git add reviews/<ID>-round-<REVIEW ROUND>.md && git commit -m "review: <ID> feedback"` (in the worktree).
   - In `cr/<ID>` worktree, move task file to `tasks/integrator-backlog/` if approved, or `tasks/review-fix-backlog/` if requesting changes.
     - use `git mv tasks/review-backlog/<task-file> tasks/integrator-backlog/<task-file>` or `git mv tasks/review-backlog/<task-file> tasks/review-fix-backlog/<task-file>`.
   - `git add tasks/ && git commit -m "review: <ID> status update"` (in the worktree).
   - Use chat only if committing is impossible.
4. **Staging check**:
   - Track and commit all modified, moved, or deleted files.
   - Stage files explictly: Use `git status -s`, not `git add .`.
5. **EXIT**: After committing all files, state "Next step: [/review-fix OR /integrate OR 'HUMAN-REVIEW REQUIRED']" and stop.
   - specify /review-fix if REQUEST-CHANGES, /integrate if APPROVE.
