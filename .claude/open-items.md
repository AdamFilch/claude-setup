# Open items

Everything still open in claude-setup: unanswered questions, spikes, TBDs and parked work. Each row links to where the full context lives. When an item is settled, delete its row and record the answer where it belongs.

| # | Item | Kind | Source | Blocks |
|---|---|---|---|---|
| 1 | Run the `/harden` buttercup replay (AC2) on a fork or a throwaway repo? | Question (Adam) | [2] Open Questions | [2] AC2 |
| 2 | Python pack: promote the generic fallback once it has proved itself on a Python repo | Parked | [2] Scope, D35 | — |
| 3 | `/verifier` hasn't been dry-run on a real PR yet | TBD | commands/verifier.md | [1] AC1 |
| 4 | Dry-run code-reviewer status and developer guardrail-PR mode on a buttercup PR; cross-check buttercup [50] reads the statuses and marker | TBD | [1] Implementation Status | [1] AC2, AC3, AC5, AC8 |
| 5 | `/plan-prd` for [3] Company workspaces + generic agents. Settled so far: gitignored `repos/<repo-name>/` here (claude-setup is public: add a leak guard); folder = company repo; remote owner ≠ AdamFilch counts as company; two agent sets (developer, code-reviewer, verifier, planning agents); personal agents stop in company repos; opt-ins, settings format and layout still open | Parked | Grilling during [1], 2026-12-11 | — |
| 6 | `guard-edits.py` checks Edit/Write only, and skips repos with their own PreToolUse guards: a suppression added through Bash (`sed -i`, heredoc) gets past it. Add a Bash check if this happens | Parked | hooks/guard-edits.py | — |
| 7 | Dropped skills (react/frontend/backend-patterns, search-first, council, continuous-learning-v2, find-skills, caveman-stats) are in `~/.claude/backups/unused-skills-2026-12-13/`. Delete the backup once nothing is missed | TBD | Config cleanup, 2026-12-13 | — |
| 8 | The PRD workflow loop hasn't been dry-run end to end on a real PRD (developer → CI → verifier → code-reviewer → fix-up loop → automerge) | TBD | CLAUDE.md (PRD workflow) | — |
| 9 | code-reviewer now posts one PR comment (`<!-- code-review-report` marker) with Security/Logic/Edge cases/Performance/Readability and Requested changes. Dry-run with #4: comment upserts on rerun, status `target_url` links it, developer fix-up reads it | TBD | agents/code-reviewer.md step 4 | — |
