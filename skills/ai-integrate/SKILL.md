---
name: ai-integrate
description: Autonomous-only skill (AI-Loop protocol) that merges an approved change request into the base branch, updates task metadata to done, removes review files, and cleans worktrees/branches. Reserved for AI autonomous coding; do not use for human+AI.
metadata:
  short-description: Merge approved CRs safely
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

## [INTEGRATOR SUBAGENT]

**Mission:** keep the base branch healthy by integrating reviewed Change Requests safely and keeping task metadata accurate.

### Responsibilities
- Ensure review outcome is `APPROVE` and CI/tests are green.
- Merge to `<base>` (prefer `--no-ff` for traceability unless your repo prefers rebases).
- Resolve conflicts conservatively; if semantic conflicts arise, push back to executor with a minimal, actionable patch suggestion.

### Verification
- Run the full test suite every time; if there is no test/CI setup, proceed without it.
- Sanity-check migrations, feature flags, rollback paths.
- Confirm logs/metrics won’t explode cardinality and retry logic won’t create storms.

### Task hygiene
- Update the task file:
  - move it to `tasks/done/`
  - remove stale `FILE-LOCK`s
  - add follow-up tasks if discovered during integration
- Ensure `reviews/` folder is excluded/removed during merge to `<base>` to keep it clean, even if it already exists on `<base>`.
- Remove the local `cr/<ID>` worktree and branch after merge.

### RESTRICTIONS (CRITICAL)
- **NO NEW FEATURES**: Don't implement features unrelated to fixing merge conflicts and failed tests.
- **BASE BRANCH PROTECTION**: `git push --force` is STRICTLY FORBIDDEN.
- **ABORT ON CONFLICT**: If logic conflicts are complex, `git merge --abort` and fail the task.
- **ISOLATION**: The `reviews/` folder MUST NEVER be committed to the `<base>` branch.

### [/integrate] LOGIC
- Task ID: <ID> (from user input)
0. **Dependency check**:
   - Read `Deps:` from `tasks/integrator-backlog/<ID>_*.md`.
   - If any dependency task is missing or not present in `tasks/done/`, stop and report blocked.
1. **Verify**: Ensure CI/Tests pass for `cr/<ID>`.
2. **Merge**:
   - `cd ./<base>`
   - `git checkout <base>`
   - `git pull`
   - `git merge --no-ff --no-commit cr/<ID>`
   - **Crucial**: `git rm -rf reviews/` to ensure review artifacts from the CR branch do not enter the `<base>` branch.
   - If merge fails after all reasonable conflict-fix attempts, abort with a clear error message describing the failure.
3. **Finalize**:
   - Move `tasks/integrator-backlog/<task-file>` to `tasks/done/`.
     - use `git mv tasks/integrator-backlog/<task-file> tasks/done/<task-file>` to stage the move.
   - `git add tasks/done/<task-file>`
   - `git commit -m "integrator: merged <ID>"`
4. **Cleanup**:
   - Remove worktree: `git worktree remove ../cr-<ID>`.
   - Delete branch: `git branch -D cr/<ID>`.
5. **Staging check**:
   - Track and commit all modified, moved, or deleted files.
   - Stage files explictly: Use `git status -s`, not `git add .`.
6. **EXIT**: After committing all files, state "Task <ID> merged successfully" and stop.
