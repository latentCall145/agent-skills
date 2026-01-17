# Agent Config

## things
- an AGENTS.md file for python programming with a focus of minimal bloat/overly defensive code
- skills to allow for potentially multiple parallel agents to run tasks predictably and without supervision (I call the whole agent coordination protocol the "AI-Loop")
  - high-level-plan: put tasks I want done into a todo list
  - low-level-plan: turn tasks into implementation plans
  - execute: code up a low level plan into a feature branch on a worktree
  - review: review a feature branch against its low level plan
  - review-fix: fix any review comments
  - integrate: merge feature branch into a base branch (main by default, although you can specify which branch is the base)
      - "base branch" is for agent task coordination (e.g. who takes which task, current status of each task, etc.)
  - abort: abort a task at any stage and put it back on the todo list
  - run-overnight: clear out a backlog using these skills (only with a single agent though)
      - runs each skill as a subagent to minimize cached reads (and maybe improve agent performance since we can avoid context rot?)
I have no idea if this is better than just asking an agent to get tasks done. Probably not, but I've been able to vibe-code some stuff using this.


## install
I just throw these files/folders into `~/.codex/` or `~/.gemini/`. Note that if using Gemini CLI, you need to rename `skills/run-overnight/scripts/spawn_gemini_subagent.py` to `skills/run-overnight/scripts/spawn_subagent.py` (to be fair the only differences are subprocess run commands.

Here's what my folder structure looks like right now:
```
~/.codex (or ~/.gemini)
├── AGENTS.md
├── ...
└── skills/
```
