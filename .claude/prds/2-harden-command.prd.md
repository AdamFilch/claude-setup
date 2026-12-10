# [2]: Harden Command

**Depends on:** buttercup [46]–[50] merged and [1]: Agent Verdict Statuses merged. The Swift and Supabase packs are distilled from what those tickets proved.

`/harden` gives any repo the guardrails buttercup got, in one reviewed PR. Run it in a project and it does the following:
1. Inspects the repo to work out its stacks.
2. Picks a pack for each stack: Swift, Supabase or Node/TS. A stack with no pack gets a generic fallback built from that ecosystem's standard tools.
3. On a new branch, writes the CI workflow with one required `gate` job, strict lint plus baseline, type checks, tests, gitleaks and CodeQL, Claude Code hooks, deny rules, CODEOWNERS and the high-risk path list.
4. Proves its own work: pushes, waits for CI to go green, then pushes one canary commit per gate and confirms each turns CI red on the expected job.
5. Fixes errors in what it generated until the run is clean. Problems in the product code are put in the baseline (lint) or turned into numbered fix PRDs, never fixed by `/harden` itself.
6. Opens the PR. Branch protection is applied only after Adam merges it.

## Summary
What changes: a new skill at `skills/harden/` with packs, symlinked into `~/.claude/skills/` the same way `justify-tokens` and `grill-me` are. What stays the same: `/harden` never edits product code and never merges.

## Users
- **Primary**: Adam, starting or adopting any project (8 Node, 2 Swift, 2 Python and 1 Supabase repos under `~/Projects` today).
- **Not for**: repos not on GitHub. `/harden` stops and says CI needs GitHub Actions.

## Problem
Buttercup's hardening took five tickets. Without a generator, every other project stays unguarded, and its agents' self-verification can't be trusted.

## Evidence
- `~/Projects` scan: Node/TS is the most common stack, and none of the Node repos were checked for CI (TBD — needs validation per repo).

## Hypothesis
We believe **a self-proving `/harden`** will **bring any repo to buttercup's guardrail level in one PR**.
We'll know we're right when **`/harden` on a Node repo and on buttercup's history produces a green PR whose canaries all fail as expected**.

## Scope
**MVP**
- The skill, with three packs (Swift, Supabase, Node/TS) plus the generic fallback.
- The self-proof loop, with self-fix and PRDs for product issues.

**Out of scope**
- A Python pack, until the generic fallback has proved itself on a Python repo (D35).
- Auto-merge setup, which is opt-in: `/harden` adds the `automerge.yml` from buttercup [50] only when Adam asks.

---

## Table of Contents
1. [Decision Log](#decision-log)
2. [Overview](#overview)
3. [End-to-End Flows](#end-to-end-flows)
4. [Blast Radius](#blast-radius)
5. [File Reference](#file-reference)
6. [Acceptance Criteria](#acceptance-criteria)
7. [Required Changes](#required-changes)
8. [Open Questions](#open-questions)
9. [Risks](#risks)

---

## Decision Log
| #  | Decision | Choice | Why | Decided by |
|----|----------|--------|-----|------------|
| D1 | Scope | Global kit in claude-setup, proven on buttercup first | Every future project starts hardened | User |
| D2 | Final gate | GitHub Actions CI plus branch protection on `main` | The agent's local setup can't skip it | User |
| D3 | Strictness | Strict rules now, with a baseline that can only shrink | No big-bang cleanup, and never worse | User |
| D4 | Agent editing guardrails | Blocked: Claude hook, and CI fails on new disable comments; CODEOWNERS for visibility (revised by D22) | Stops an agent loosening a rule | User |
| D7 | Local feedback | PostToolUse lint per edit; the Stop hook blocks finishing while red | Seconds-long feedback | User |
| D10 | Never auto-merged | Data/RLS, auth, config and secrets, guardrail files | The trust boundary | User |
| D13 | Stop-gate scope | Fast checks only; skipped on turns with no edits | Fast turns | User / Claude |
| D14 | Kit shape | `/harden` inspects the repo, writes the files on a branch, opens a PR | Reusable | User |
| D15 | Guard hook | `ask` for guardrail files | No silent loosening | User |
| D18 | New rule vs existing code | Existing violations go into the baseline | Same as D3 | Claude — straightforward |
| D19 | SAST tool | CodeQL, plus gitleaks | Free on public repos | Claude — straightforward |
| D20 | CI cost | One always-run required `gate` job; heavy jobs path-filtered | Skipped required checks block merges | Claude — straightforward |
| D22 | Holding high-risk PRs | Deny agent merges; CODEOWNERS for visibility only | One account can't approve its own PRs | User |
| D24 | Admin bypass | `enforce_admins` on | Agents act as Adam | User |
| D25 | Stop-gate loop | Up to 3 blocks per session, then allow with a flag | Hard ceiling | User |
| D28 | v1 packs | Swift, Supabase, Node/TS | Proven stacks plus the most common one | User |
| D35 | Stacks with no pack | Generic fallback: the ecosystem's standard tools, same layers, PR labelled "unproven pack" with each tool choice listed; a fallback that works out becomes a pack | Works on anything, with less-tested output flagged | User |
| D36 | Self-proof | A green CI run, then one canary commit per gate that must turn CI red on the expected job; canaries reverted | A gate never seen failing proves nothing | User |
| D37 | On errors | Fix its own generated setup until green; product problems → baseline (lint) or a numbered fix PRD; never edits product code | Prevents over-steering the app | User |
| D43 | Skill home | `skills/harden/` with `packs/*.md` and templates, symlinked into `~/.claude/skills/` | Multi-file, like `justify-tokens` | Claude — straightforward |

## Overview
```
skills/harden/
  SKILL.md                 the procedure below
  packs/swift.md           SwiftLint/SwiftFormat + baseline, warnings-as-errors, xcodebuild test, CodeQL swift, macOS job, high-risk globs
  packs/supabase.md        supabase start/test db/db lint/db advisors, migrations-immutable, policy-needs-denial-test, functions + tests
  packs/node-ts.md         ESLint strict (typescript-eslint strict-type-checked) + baseline, tsc --noEmit, the repo's test runner, CodeQL js-ts
  packs/generic.md         how to pick the ecosystem's standard linter, type checker and test runner, and how to label the result
  templates/               ci.yml skeleton with gate, hook scripts, settings.json, no-new-suppressions.sh, CODEOWNERS
```

Procedure:
1. **Inspect.** Detect stacks from manifests (`*.xcodeproj` or `Package.swift`, `supabase/config.toml`, `package.json` + `tsconfig.json`, other ecosystems' manifests). Read CLAUDE.md for the commands and prose conventions. Read existing CI, hooks and lint configs so it extends them rather than duplicating them.
2. **Plan.** Show the stacks, the packs (marking any generic fallback as unproven), the proposed convention checks taken from CLAUDE.md, and the high-risk paths. Questions go through `grill-me` in one batch.
3. **Generate.** On branch `harden/<date>` in a worktree, write the files. Every job feeds `gate`. Generate baselines from the default branch.
4. **Prove (D36).** Push, open a draft PR, run `gh run watch`. Once green, push one canary commit per gate, confirm the expected job fails, and revert it. Record each canary as a row in the PR body: gate | canary | expected job | run link | result.
5. **Fix or file (D37).** If what it generated fails (a workflow, a tool flag, a missing service), fix it and rerun. If the product fails (a test, a real secret, missing RLS, warnings), don't touch it: baseline it if it's lint, otherwise write `.claude/prds/{N}-fix-<issue>.prd.md` using the `/plan-prd` template and link it in the PR. A real leaked secret is also raised to Adam immediately.
6. **Hand over.** Mark the PR ready. In the body: what each gate does, the canary table, the baselines, fix PRDs, unproven tool choices, and the branch protection command to run after merge (`required: gate`, `enforce_admins: true`). Never merge it, and never apply protection before the merge.

## End-to-End Flows
### Happy path: a Node/TS repo
```
/harden in ~/Projects/osiris
  ├─ inspect: node-ts
  ├─ generate: ci.yml (lint, typecheck, test, secrets, codeql, gate), hooks, baseline
  ├─ prove: green ✅; canaries: lint ❌ tsc ❌ test ❌ secret ❌ suppression ❌ (all as expected), reverted
  └─ PR ready + protection command for after merge
```

### Edge case: unknown stack (Python)
```
inspect: python → generic fallback: ruff, mypy --strict, pytest
  └─ PR labelled "unproven pack", tool choices listed for Adam to confirm
```

### Edge case: product failure during the proof
```
green run fails: 3 pytest failures on the default branch
  └─ not fixed by /harden → PRD "fix-failing-tests" written and linked; gate jobs stay as they are; PR notes CI is red because of the product, not the harness
```

## Blast Radius
| Change | What breaks |
|---|---|
| Canary commits on the PR branch | The PR history includes canaries and their reverts. Squash or keep them; they're evidence. |
| Hooks in the target repo's committed settings | Every Claude session there runs them. Tools must be installed, and the hooks fail open with a hint (as in buttercup [49]). |
| A pack drifts from buttercup | buttercup and new repos diverge. When buttercup's guardrails change, update `packs/swift.md` and `packs/supabase.md`. |

## File Reference
| File | Role |
|---|---|
| `skills/harden/SKILL.md` | **new** |
| `skills/harden/packs/{swift,supabase,node-ts,generic}.md` | **new** |
| `skills/harden/templates/*` | **new**, distilled from buttercup [46]–[50] |
| `~/.claude/skills/harden` | **new** symlink to `skills/harden` |

---

## Acceptance Criteria
- [ ] AC1: `/harden` in a Node/TS repo detects the stack, shows the plan, and opens a PR whose CI is green, with a canary table showing every gate failing on its canary.
- [ ] AC2: `/harden` replayed on a copy of buttercup from before [46] produces gates equivalent to [46]–[49] (same job set, same convention checks) and passes its canaries.
- [ ] AC3: In a repo with no pack (e.g. `hiring-agent`, Python), it uses the generic fallback, labels the PR "unproven pack", and lists every tool choice.
- [ ] AC4: When the product fails a check, `/harden` makes no product-code change, baselines lint, writes a numbered fix PRD for anything else, and links it in the PR.
- [ ] AC5: `/harden` never merges and never applies branch protection. The PR body gives the protection command to run after merge.
- [ ] AC6: The skill is reachable as `/harden` through the symlink.

## Required Changes
- **Skill and packs**: as in [Overview](#overview). Distil the templates from buttercup's merged files, not from these PRDs.
- **Symlink**: create it the same way as the existing skills.
- **Proof**: AC1–AC3 runs, with PR links in this ticket's PR body.

## Features Catalog
- **Extends**: none (agent setup)
- **Closes known gaps**: none

## Open Questions
- [ ] For AC2, should the replay run on a fork or on a throwaway repo, so canary PRs don't clutter buttercup? (TBD — needs Adam's call at implementation.)

## Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Generic fallback picks the wrong tools | Medium | Medium | Labelled unproven; Adam confirms every tool choice |
| The proof loop burns CI minutes or tokens | Medium | Low | Canaries are one small commit each, and the loop stops at the first green plus canaries |
| Canaries get left behind | Low | Medium | Revert each canary before handover; AC1 checks the final diff has no canary |

---
*Status: READY — ticket [2]*
