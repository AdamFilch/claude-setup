# prflow: a Go harness for the PRD loop, PR labels and auto-merge

## Context

The Dev → Review → Verify → Dev loop is run by Claude today, following prose in the global `CLAUDE.md`. That costs tokens and varies between runs. Labels and merging already run without Claude, in bash (`.github/automerge.sh`, `.github/high-risk-files.sh`, `pr-labels.yml`), but they read Markdown tables that Claude formats.

Goal: Claude only writes, reviews and verifies. One Go program, `prflow`, makes every decision from changed files, GitHub state and small JSON verdicts.

## Principle: Go triggers, agents only think

An agent gets a task, does it, writes one result file and stops. It never starts another agent, picks the next step or writes to GitHub.

| Action | Who |
|---|---|
| Start, resume and stop agents | Go |
| Create the branch and worktree | Go |
| Write code and commit locally | Developer agent |
| Push, create the PR, write its title and body | Go |
| File the PRD into `completed/` or `partial/` | Go, from the developer's checks |
| Watch CI and collect failing logs | Go |
| Judge the code, prove the acceptance criteria | Reviewer and verifier agents |
| Post comments and statuses, start the sign-off | Go |
| Label, update the branch, merge | Go |
| Ask Adam a question | Any agent, in its own cmux terminal |

Go starts agents with `--disallowedTools` rules for `git push`, `gh api`, `gh workflow` and every `gh pr` command that writes. These are command patterns, not a sandbox: they stop an agent that drifts, not one that works around them.

## Decision Log

| # | Decision | Choice | Decided by |
|---|---|---|---|
| D1 | Where the loop runs | Go CLI on the Mac. GitHub Actions runs the same program for labels and merging | User |
| D2 | Home | Engine in `claude-setup/prflow/`, rules in each project | User |
| D3 | Scope | Loop, labels and merge | User |
| D4 | Labels | `high risk`, `needs human`, `needs fixes`, `blocked`, `ready to merge`, plus change type | User |
| D5 | Check order | CI and code review together, then the verifier once both pass | User |
| D6 | Reports | Agents write a JSON result file. Go posts the comment and statuses | User |
| D7 | Agent questions | Asked and answered in the agent's own cmux terminal | User |
| D8 | cmux layout | One sidebar group per PRD, one workspace per agent plus the harness log | User |
| D9 | Parallel work | No cap on developers. Shared resources are queued. Built in stage 3 | User |
| D10 | Agent risk flags | An agent can add `high risk` and stop auto-merge. It can never clear a path rule | User |
| D11 | Green PR falls behind `main` | Update it, rerun CI, reuse verdicts if there is no conflict and no shared file. Otherwise check again. Reuse is built in stage 3; until then, always check again | User |
| D12 | Permissions | `--permission-mode auto`; existing deny rules still apply | User |
| D13 | After ⚠️ sign-off | Low-risk PR merges automatically | User |
| D14 | Rollout | Dry-run beside the bash for about 5 PRs, then delete the bash | User |
| D15 | Round limit | 3 fix-up rounds, or an unchanged SHA after a fix-up, then `blocked` (existing rule) | Claude — straightforward |
| D16 | Dependencies | Go standard library only; calls `gh`, `git`, `cmux` and `claude` | Claude — straightforward |
| D17 | PR templates | Keep today's three: the PR body, the code review comment and the verifier comment. Go fills them in, and adds the JSON to each comment in a collapsed block | User |
| D18 | PRD dependencies | PRDs run in the order given until stage 3, then all start at once (D9). `prflow` does not parse "Depends on" prose; the developer reports `blocked` if a dependency is missing | Claude — straightforward |
| D19 | How a run starts | From a Claude chat: `/prd 23`, or "work on PRD 23" | User |
| D20 | Claude's part in a run | It starts the loop and lets go. The loop lives in its own cmux terminal, so it uses no tokens in that chat and survives closing it | Claude — straightforward |
| D21 | Control | Go is the only trigger: next step, PR creation, comments, labels and merge. Agents never write to GitHub | User |
| D22 | Build order | Labels and merging, then the loop for one PRD, then parallel PRDs | User |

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
| `prflow start 23 24` | Mac (called by Claude) | Opens a cmux group per PRD, starts `prflow run` in its harness-log workspace, and returns at once. Until stage 3, later PRDs wait for the earlier ones |
| `prflow status [23]` | Mac (called by Claude) | Prints step, round, PR, labels and open questions |
| `prflow run 23` | Mac (in the harness-log workspace) | Runs the loop for one PRD until merged, ready to merge, or blocked. Running it again resumes |
| `prflow run --pr 71` | Mac | Joins the loop at CHECK for an existing PR |
| `prflow check <file.json>` | Mac (called by agents) | Checks the shape of a result file and prints what to correct. Changes nothing on GitHub |
| `prflow lock acquire\|release <resource…>` | Mac (called by agents) | Stage 3. Queues for `supabase`, `simulator` |
| `prflow decide <pr> [--dry-run]` | Actions, or by hand | Sets labels, then merges or prints why not |

## Loop

```
START    Go: worktree + branch, start the developer
DEV      developer: code, local commits, result file
PUBLISH  Go: push, create or update the PR, file the PRD
CHECK    Go: watch CI, start the code-reviewer        -> any fault: FIX
VERIFY   Go: start the verifier (stage 3: locks first) -> any failed check: FIX
FIX      Go: resume the developer with the CI logs and faults, back to PUBLISH (max 3)
CLASSIFY Actions `decide`: labels, then merge or wait for approval
WATCH    Go: update a PR that falls behind main (D11), until merged or closed
```

A step ends only when its result file exists and is valid. If an agent stops without one, Go resumes it once and asks for the file, then marks the run `blocked`. Go keeps the Mac awake with `caffeinate` while a run is active.

## Verdict JSON

Every result has these fields:

```json
{"role":"developer|code-review|verifier","sha":"<40 hex>","verdict":"ready|needs_fixes|blocked",
 "flags":[{"kind":"data_loss|access|capture_or_push|irreversible","file":"","why":""}],
 "questions":[]}
```

Each role adds the fields its template needs:

| Role | Extra fields |
|---|---|
| `developer` | `summary`, `criteria` (name, result, evidence), `files` (path, purpose), `catalog`, `followups` |
| `code-review` | `areas` (area, result, notes), `faults` (area, file, line, problem, fix), `suggestions` |
| `verifier` | `checks` (kind, check, expected, actual, result `pass`/`fail`/`human`, evidence), `failures` (check number, repro, observed, expected) |

Go gives each session its own result path and expected role, and rejects a result with another role. It also rejects unknown fields, a SHA that isn't the commit under test, a flag with no file or reason, and a `ready` verdict that has faults or failed checks. The agent runs `prflow check` first, so it can correct the file itself.

Go adds the PR number and current round to the JSON it posts on the PR, so `decide` in Actions can tell when the rounds are used up.

## PR templates

The layouts move out of the agent files into `prflow/templates/`, with the same headings, tables and icons as today.

| Template | Moved from | Posted as |
|---|---|---|
| `pr-body.md.tmpl` | `agents/developer.md`, step 8 | The PR description. The title is the PRD heading |
| `code-review.md.tmpl` | `agents/code-reviewer.md`, step 4 | One comment, edited every round |
| `verifier.md.tmpl` | `commands/verifier.md`, step 7 | One comment, edited every round |

- Go counts the ✅, ❌ and ⚠️ totals and numbers the rows. Agents never see the templates.
- Both comments keep their `code-review-report` and `verifier-report` markers, which is how Go finds them to edit.
- Two additions: the collapsed JSON block, and a **High risk** line that appears only when an agent flagged something.
- From stage 2, `decide` reads only the JSON block, so a layout change can't affect a merge.
- Go escapes agent text (`|`, HTML, code fences, `@names`) so it can't break a table or notify someone. The repo is public.
- Go uses `text/template` and `embed` from the standard library.

## Decision rules (`decide.go`, a pure function)

| Label | When |
|---|---|
| `high risk` | A changed file, or its old name, matches `.github/high-risk-paths.txt`, or an agent flagged it |
| `needs human` | Verifier checks with the result `human` that aren't approved yet |
| `blocked` | Open `questions`, a blocked verdict, or rounds used up. Before a PR exists there is nothing to label, so it shows in cmux and `prflow status` only |
| `needs fixes` | Faults, a failed check, or red CI |
| `ready to merge` | Everything green, but `high risk` |
| change type | Path map in `prflow.json` |

It merges only when every rule in `automerge.sh` holds: open, not a draft, not a fork, no `hold`, `gate` green, both statuses `success` on the head SHA, not behind, not high risk. It keeps `--match-head-commit`. Verdict comments count only from an owner, member or collaborator. Missing or unreadable data always means "don't merge".

## Build order

Each stage is useful by itself. Start the next one only when the current one meets its "done when".

### Stage 1: labels and merging

1. **`claude-setup` PR**: `prflow decide` only (`main.go`, `decide.go`, `github.go`, table tests). `install.sh` builds it when Go is present (`brew install go`; it isn't installed now).
2. **`buttercup` PR, dry run**: add `.github/prflow.json` (change-type path map) and the new labels. Add a `prflow decide --dry-run` step to `automerge.yml` and `pr-labels.yml` that logs its decision beside the bash one. Fetch `claude-setup` at a **pinned commit SHA**; both repos are public, so no token is needed. Correct "Private" in `CLAUDE.md`: GitHub reports the repo as public.
3. **`buttercup` PR, switch**: let `decide` act, and delete `automerge.sh`, `high-risk-files.sh` and the inline label scripts. In `verifier-signoff.yml`, wait for the `gate` rerun after approval, then call `decide` directly (D13), because events created with `GITHUB_TOKEN` mostly don't start other workflows.

The agents don't change in this stage, so `decide` reads what they post today: the two commit statuses and the `verifier-report` grid. Agent risk flags (D10) and `blocked` need the JSON results, so they arrive in stage 2.

**Done when** Go and the bash agree on about 5 PRs, any difference is explained by D13 or the new labels, and the bash is deleted.

### Stage 2: the loop, one PRD at a time

1. Run the "Prove first" checks.
2. **`claude-setup` PR**: `run.go`, `cmux.go`, `report.go`, the three templates, and the agent changes.
   - Start each agent with `cmux new-workspace --group … --cwd <worktree> --command "claude --agent <role> --session-id <uuid> --permission-mode auto …"`. FIX closes the old terminal and uses `claude --resume <uuid>`. Long prompts go in a file.
   - Go creates the worktree. State (round, session ids) is saved in `~/.local/state/prflow/`. Only one run is active at a time.
   - `agents/developer.md`, `code-reviewer.md`, `verifier.md` and `commands/verifier.md`: remove every step that branches, pushes, opens a PR, files the PRD, comments or sets a status, and replace them with "write the result file, run `prflow check`, stop". Add the four flag kinds, use the worktree they are given, and add `AskUserQuestion` to their `tools`, which they lack today.
   - `commands/prd.md` and the two allow rules (see Starting a run). Remove the two allow rules that let agents post statuses and edit comments.
   - `CLAUDE.md`: replace the PRD workflow with "when told to work on a PRD, run `prflow start N` and stop", and say that `--agent` sessions don't load `caveman`.
   - `decide` reads the JSON results: agent flags, questions and rounds.
3. **`buttercup` PR**: move the pinned SHA to the new version. Merge it before the first run, so Actions understands the JSON.

**Done when** one small PRD goes from `/prd N` to merged or ready to merge, with a question answered, a fix-up round, and a stop and resume along the way.

### Stage 3: parallel PRDs

1. **`claude-setup` PR**: `lock.go`, and verdict reuse for PRs that fall behind (D11).
   - Locks record the owning process, and a dead owner's lock is taken over. All resources needed are taken in one all-or-nothing request, so agents can't deadlock.
   - `acquire` returns "still queued" before the Bash tool's 10-minute limit, and the agent calls it again. (Not `flock`: simulator work spans many MCP calls, so no single process holds it.)
   - Add the lock steps to the developer agent. Go holds the locks for the verifier.
2. **`buttercup` PR**: `verify.sh` and `.claude/hooks/stop-gate.sh` take the Supabase lock around reset and tests when `prflow` is installed. Move the pinned SHA.

**Done when** two independent PRDs run at once and both finish without disturbing each other's database or simulator.

Every `buttercup` PR here touches guardrail files, so Adam approves those edits and merges by hand.

## Prove first (start of stage 2)

1. A cmux-launched `claude --agent` session accepts `--session-id`, then `--resume` with a new prompt.
2. A new worktree doesn't stop on Claude's folder-trust prompt. If it does, put worktrees under `.claude/worktrees/`.
3. The MobileBuildMCP tools load in an `--agent` session.
4. `/prd 23` can run `prflow start` in a chat that is in plan mode, which is the global default. If not, the fallback is typing `! prflow start 23`.
5. The loop keeps running after the Claude chat that started it is closed.

If 1 fails, send the fix-up prompt to the open terminal with `cmux send`.

## Verification

**Stage 1**
- `go test ./...`: one case per label and per merge blocker, plus stale SHA, untrusted comment author, renamed high-risk file and unreadable data.
- `prflow decide <pr> --dry-run` against `DRY_RUN=1 .github/automerge.sh <pr>` on open PRs, plus throwaway canary PRs like those used for [50].

**Stage 2**
- `go test ./...`: flag-only risk, malformed JSON, wrong role, missing result file and used-up rounds. Each template is compared with a saved example, including one with hostile agent text.
- In an agent session, `git push`, `gh pr create` and `gh pr comment` are refused.
- One small PRD end to end, started with `/prd N` from a Claude chat that is then closed. Check the cmux group, answer one question in the terminal, force one fix-up round, stop `prflow` mid-run and resume it.

**Stage 3**
- `go test ./...`: dead lock owner, and reuse against re-check when `main` moves.
- Two `prflow lock acquire supabase` calls at once: the second waits, then gets the lock after the first is released or killed.
- `scripts/checks/hooks-selftest.sh` after the `stop-gate.sh` change.
- Two independent PRDs at once.

## Known limits

- A run is unattended until it needs a person: an agent question, a check only a human can do, a high-risk merge, or 3 used-up rounds.
- `caffeinate` stops idle sleep, but closing the lid can still pause the loop. Labels and merging keep working.
- Verdicts are posted with Adam's GitHub login, as today. `prflow` checks their shape, not whether the agent was right.
- Reused verdicts (D11) rely on CI to catch breakage between PRs that share no files.
- From stage 3, the Supabase and simulator queue limits real parallel speed.
- No token budget: `--max-budget-usd` only works with `claude --print`, and these are interactive sessions. The 3-round limit is the brake.
