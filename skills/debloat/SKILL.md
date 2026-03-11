---
name: debloat
description: Simplify an implementation in specific files, unstaged changes, or a branch while measuring progress by post-pre-commit line count, preserving comments/docstrings and type hints, avoiding test edits, and requiring user confirmation on scope and restrictions before edits.
---

# Debloat

Use this skill when the user wants to simplify existing code without broadening behavior or rewriting tests.

## Usage
- skills have no arguments.
- infer the target from the user's request: named files, unstaged changes, or a branch.
- if the user adds constraints, treat them as hard requirements.

## Default contract
- reduce implementation complexity and total line count.
- measure progress by line count after running `pre-commit` on the touched files.
- do not remove comments or docstrings.
- do not remove or widen type hints.
- do not modify tests.
- pass relevant tests before finishing.
- run the full test suite every now and then when the repo size makes that practical, and always mention what you ran.

## Required confirmation
- before any code edits, state the plan you intend to execute and wait for the user's confirmation.
- the confirmation message must name the exact scope you plan to touch:
  - specific files, or
  - unstaged non-test files, or
  - the branch diff scope.
- the confirmation message must list:
  - the default restrictions above,
  - any extra user-specified restrictions,
  - any relevant tests you expect to run.
- if the scope is ambiguous, ask one short question instead of guessing.

## Workflow
1. Define the scope precisely from the user's request and local context.
2. Summarize the intended scope, restrictions, and planned test coverage, then wait for confirmation.
3. Record a baseline line count for the implementation files in scope.
   - prefer total physical lines across touched non-test files.
   - if the target is a branch or unstaged diff, use the current scoped file set rather than the whole repo.
4. Read the surrounding code first and copy the local style.
5. Simplify by deleting redundant branching, repeated glue code, unnecessary wrappers, or over-defensive structure.
   - prefer abstractions only when they remove duplication at the root cause.
   - preserve behavior, comments, docstrings, and type specificity.
6. Run `pre-commit` on the touched files, then recompute the scoped line count.
   - use the post-`pre-commit` count as the progress metric the user sees.
7. Run relevant tests during the work.
   - if the change is substantial or spans multiple areas, run the full test suite intermittently.
8. Report the result with:
   - the simplified scope,
   - baseline and final post-`pre-commit` line counts,
   - the delta,
   - tests run,
   - any constraints that limited further reduction.

## Decision rules
- do not chase line count by compressing readability into clever code.
- do not delete comments/docstrings just to reduce lines.
- do not loosen type annotations to make refactors easier.
- do not touch tests unless the user explicitly overrides the default contract.
- if a requested simplification conflicts with the restrictions, keep the restriction and say why.
