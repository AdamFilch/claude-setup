# prflow: a Go harness for the PRD loop, PR labels and auto-merge

## Context

The Dev → Review → Verify → Dev loop is run by Claude today, following prose in the global `CLAUDE.md`. That costs tokens and varies between runs. Labels and merging already run without Claude, in bash (`.github/automerge.sh`, `.github/high-risk-files.sh`, `pr-labels.yml`), but they read Markdown tables that Claude formats.

Goal: Claude only writes, reviews and verifies. One Go program, `prflow`, makes every decision from changed files, GitHub state and small JSON verdicts.

## Decision Log

| # | Decision | Choice | Decided by |
|---|---|---|---|
| D1 | Where the loop runs | Go CLI on the Mac. GitHub Actions runs the same program for labels and merging | User |
| D2 | Home | Engine in `claude-setup/prflow/`, rules in each project | User |
| D3 | Scope | Loop, labels and merge | User |
| D4 | Labels | `high risk`, `needs human`, `needs fixes`, `blocked`, `ready to merge`, plus change type | User |
| D5 | Check order | CI and code review together, then the verifier once both pass | User |
| D6 | Reports | Agents return JSON. Go posts the comment and statuses | User |
| D7 | Agent questions | Asked and answered in the agent's own cmux terminal | User |
| D8 | cmux layout | One sidebar group per PRD, one workspace per agent plus the harness log | User |
| D9 | Parallel work | No cap on developers. Shared resources are queued | User |
| D10 | Agent risk flags | An agent can add `high risk` and stop auto-merge. It can never clear a path rule | User |
| D11 | Green PR falls behind `main` | Update it, rerun CI, reuse verdicts if there is no conflict and no shared file. Otherwise check again | User |
| D12 | Permissions | `--permission-mode auto`; existing deny rules still apply | User |
| D13 | After ⚠️ sign-off | Low-risk PR merges automatically | User |
| D14 | Rollout | Dry-run beside the bash for about 5 PRs, then delete the bash | User |
| D15 | Round limit | 3 fix-up rounds, or an unchanged SHA after a fix-up, then `blocked` (existing rule) | Claude — straightforward |
| D16 | Dependencies | Go standard library only; calls `gh`, `git`, `cmux` and `claude` | Claude — straightforward |
| D17 | Comment format | One PR comment: a one-line summary and human checks written by Go, with the JSON in a collapsed block | Claude — straightforward |
| D18 | PRD dependencies | All PRDs given start at once (D9). `prflow` does not parse "Depends on" prose; the developer reports `blocked` if a dependency is missing | Claude — straightforward |
| D19 | How a run starts | From a Claude chat: `/prd 23`, or "work on PRD 23" | User |
| D20 | Claude's part in a run | It starts the loop and lets go. The loop lives in its own cmux terminal, so it uses no tokens in that chat and survives closing it | Claude — straightforward |

## Starting a run

```
/prd 23  ->  Claude runs `prflow start 23`  ->  replies with the cmux group, done
             Go: Dev -> CI + Review -> Verify -> Classify -> Auto-merge or approval
```

- `claude-setup/commands/prd.md` is a thin command: run `prflow start $ARGUMENTS`, relay its output, and never orchestrate, poll or decide.
- "How is PRD 23 going?" makes Claude run `prflow status 23`.
- Go sends a cmux notification when a run is blocked, needs approval, is ready to merge, or has merged.
- Allow `Bash(prflow start*)` and `Bash(prflow status*)` in `claude-setup/settings.json`.

## Commands

| Command | Runs on | Does |
|---|---|---|
| `prflow start 23 24` | Mac (called by Claude) | Opens a cmux group per PRD, starts `prflow run` in its harness-log workspace, and returns at once |
| `prflow status [23]` | Mac (called by Claude) | Prints step, round, PR, labels and open questions |
| `prflow run 23` | Mac (in the harness-log workspace) | Runs the loop for one PRD until merged, ready to merge, or blocked. Running it again resumes |
| `prflow run --pr 71` | Mac | Joins the loop at CHECK for an existing PR |
| `prflow report <file.json>` | Mac (called by agents) | Validates a verdict, posts comment and status, releases that agent's locks |
| `prflow lock acquire\|release <resource…>` | Mac (called by agents) | Queues for `supabase`, `simulator` |
| `prflow decide <pr> [--dry-run]` | Actions, or by hand | Sets labels, then merges or prints why not |

## Loop

```
DEV      own worktree + cmux workspace -> report {pr, sha}
CHECK    CI + code-reviewer            -> any fault: FIX
VERIFY   verifier                      -> any ❌: FIX
FIX      resume the developer session with CI logs + faults, back to CHECK (max 3)
DONE     Actions `decide` labels and merges; run keeps watching for BEHIND (D11)
```

## Verdict JSON

```json
{"role":"code-review","pr":71,"sha":"<40 hex>","verdict":"ready|needs_fixes|blocked",
 "faults":[{"area":"security","file":"X.swift","line":12,"problem":"","fix":""}],
 "checks":[{"kind":"AC-1","check":"","result":"pass|fail|human","evidence":""}],
 "flags":[{"kind":"data_loss|access|capture_or_push|irreversible","file":"","why":""}],
 "human_checks":[], "questions":[]}
```

`report` rejects unknown fields, a SHA that isn't the PR head, a flag with no file or reason, and a `ready` verdict that has faults or failed checks. The agent gets the error and corrects its file.

## Decision rules (`decide.go`, a pure function)

| Label | When |
|---|---|
| `high risk` | A changed file, or its old name, matches `.github/high-risk-paths.txt`, or an agent flagged it |
| `needs human` | Unapproved `human_checks` |
| `blocked` | Open `questions`, a blocked verdict, or rounds used up |
| `needs fixes` | Faults, a failed check, or red CI |
| `ready to merge` | Everything green, but `high risk` |
| change type | Path map in `prflow.json` |

It merges only when every rule in `automerge.sh` holds: open, not a draft, not a fork, no `hold`, `gate` green, both statuses `success` on the head SHA, not behind, not high risk. It keeps `--match-head-commit`. Verdict comments count only from an owner, member or collaborator. Missing or unreadable data always means "don't merge".

## Work, in three PRs

### PR 1 — `claude-setup`: engine and agents
- `prflow/`: `main.go`, `decide.go`, `github.go`, `report.go`, `run.go`, `cmux.go`, `lock.go`, with table tests. `install.sh` builds it when Go is present (`brew install go`; it isn't installed now).
- Start each agent with `cmux new-workspace --group … --cwd <worktree> --command "claude --agent <role> --session-id <uuid> --permission-mode auto …"`. FIX closes the old terminal and uses `claude --resume <uuid>`. Long prompts go in a file.
- Go creates the worktree for each PRD. State (round, session ids) is saved in `~/.local/state/prflow/`.
- **Locks** record the owning process, and a dead owner's lock is taken over. All resources needed are taken in one all-or-nothing request, so agents can't deadlock. `acquire` returns "still queued" before the Bash tool's 10-minute limit, and the agent calls it again. (Not `flock`: simulator work spans many MCP calls, so no single process holds it.)
- `agents/developer.md`, `code-reviewer.md`, `verifier.md` and `commands/verifier.md`: replace the comment and status steps with "write JSON, run `prflow report`"; add the four flag kinds and lock steps; use the worktree they are given; add `AskUserQuestion` to their `tools`, which they lack today.
- `commands/prd.md` and the two allow rules (see Starting a run).
- `CLAUDE.md`: replace the PRD workflow with "when told to work on a PRD, run `prflow start N` and stop", and say that `--agent` sessions don't load `caveman`.

### PR 2 — `buttercup`: rules and dry run
- `.github/prflow.json`: change-type path map and resource names. Keep `high-risk-paths.txt` as it is.
- `automerge.yml` and `pr-labels.yml`: add a `prflow decide --dry-run` step that logs its decision beside the bash one. Fetch `claude-setup` at a **pinned commit SHA**; both repos are public, so no token is needed.
- `verify.sh` and `.claude/hooks/stop-gate.sh`: take the Supabase lock around reset and tests when `prflow` is installed.
- Until PR 3, `report` also writes the old `verifier-report` marker and numbered grid, because `automerge.sh` still reads them.
- Create the new labels. Update `CLAUDE.md`, including "Private": GitHub reports the repo as public.

### PR 3 — `buttercup`: switch over (after about 5 matching decisions)
- Let `decide` act. Delete `automerge.sh`, `high-risk-files.sh`, the inline label scripts and the old grid format.
- `verifier-signoff.yml`: after approval, wait for the `gate` rerun, then call `decide` directly (D13). Events created with `GITHUB_TOKEN` mostly don't start other workflows.

PRs 2 and 3 touch guardrail files, so Adam approves those edits and merges by hand.

## Prove first (before building the loop)

1. A cmux-launched `claude --agent` session accepts `--session-id`, then `--resume` with a new prompt.
2. A new worktree doesn't stop on Claude's folder-trust prompt. If it does, put worktrees under `.claude/worktrees/`.
3. The MobileBuildMCP tools load in an `--agent` session.
4. `/prd 23` can run `prflow start` in a chat that is in plan mode, which is the global default. If not, the fallback is typing `! prflow start 23`.
5. The loop keeps running after the Claude chat that started it is closed.

If 1 fails, send the fix-up prompt to the open terminal with `cmux send`.

## Verification

- `go test ./...`: one case per label and per merge blocker, plus stale SHA, untrusted comment author, renamed high-risk file, flag-only risk, malformed JSON and dead lock owner.
- `prflow decide <pr> --dry-run` against `DRY_RUN=1 .github/automerge.sh <pr>` on open PRs #70 and #71, plus throwaway canary PRs like those used for [50].
- Two `prflow lock acquire supabase` calls at once: the second waits, then gets the lock after the first is released or killed.
- One small PRD end to end, started with `/prd N` from a Claude chat that is then closed. Check the cmux group, answer one question in the terminal, force one fix-up round, stop `prflow` mid-run and resume it.
- `scripts/checks/hooks-selftest.sh` after the `stop-gate.sh` change.

## Known limits

- The loop stops while the Mac sleeps. Labels and merging don't.
- Verdicts are posted with Adam's GitHub login, as today. `prflow` checks their shape, not whether the agent was right.
- Reused verdicts (D11) rely on CI to catch breakage between PRs that share no files.
- The Supabase and simulator queue limits real parallel speed.
- No token budget: `--max-budget-usd` only works with `claude --print`, and these are interactive sessions. The 3-round limit is the brake.
