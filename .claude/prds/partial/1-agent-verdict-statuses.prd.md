# [1]: Agent Verdict Statuses

The review agents start leaving machine-readable verdicts, and they start turning the bugs they find into new rules. `/verifier` and the `code-reviewer` agent each post a GitHub commit status on the exact head SHA they checked: `verifier` and `code-review`, `success` or `failure`. The verifier's PR comment now carries the full SHA in its marker, so automation can tell which commit was verified. When either agent finds a class of bug a rule or test could have caught, it adds a **Proposed guardrail** to its report. The main session then hands each approved proposal to the developer agent, which opens one guardrail PR per rule. A new pre-flight step and new hard rules in the developer agent stop it from weakening any check to make its own work pass.

This is the agent side of the guardrails work. buttercup [50] reads these statuses to auto-merge, and `/harden` ([2]) generates the repo side for other projects.

## Summary
What changes: `commands/verifier.md`, `agents/code-reviewer.md`, `agents/developer.md`, plus one deny rule in the global `settings.json`. What stays the same: the verifier and reviewer remain report-only on product code. The only new writes they make are a commit status and, for the verifier, the comment it already posts.

## Users
- **Primary**: the review agents and the developer agent across all of Adam's repos, and the auto-merge workflow that reads their verdicts.
- **Not for**: repos without GitHub PRs. There, the agents skip the status step and say so.

## Problem
Agent verdicts today are prose in a chat or a comment. No automation can act on them, nothing ties them to the commit that was checked, and the bugs they find are fixed once and then repeated, because no rule captures the lesson.

## Evidence
- `/verifier` posts a grid comment with a short SHA and no machine-readable status (`commands/verifier.md` step 7).
- `code-reviewer.md` hard rule: "Never edit, commit, push, comment, approve or merge". It has no way to signal a verdict to GitHub.
- `/verifier` looks only for `verify-*` skills, but buttercup's skill is `.claude/skills/verify/` (D33).

## Hypothesis
We believe **SHA-bound statuses plus a lesson→rule loop** will **let auto-merge trust agent verdicts and stop repeat bugs**.
We'll know we're right when **buttercup [50] auto-merges on these statuses, and each guardrail proposal becomes a rule PR that would have caught its bug**.

## Scope
**MVP**
- Statuses and the SHA marker (verifier), and the status (code-reviewer).
- A Proposed guardrail section in both reports.
- Developer guardrail-PR mode and the no-weakening rules.
- The `/verifier` skill lookup fix.
- A global deny on agent merges.

**Out of scope**
- The auto-merge workflow: buttercup [50].
- Running these agents in CI (D9 kept them local).

---

## Table of Contents
1. [Decision Log](#decision-log)
2. [Overview](#overview)
3. [End-to-End Flows](#end-to-end-flows)
4. [Blast Radius](#blast-radius)
5. [File Reference](#file-reference)
6. [Acceptance Criteria](#acceptance-criteria)
7. [Required Changes](#required-changes)
8. [Risks](#risks)

---

## Decision Log
| #  | Decision | Choice | Why | Decided by |
|----|----------|--------|-----|------------|
| D4 | Agent editing guardrails | Blocked: Claude hook, and CI fails on new disable comments; CODEOWNERS for visibility (revised by D22) | Stops an agent loosening a rule to pass | User |
| D9 | Trusting agent verdicts | verifier and code-reviewer post a commit status on the head SHA; CI requires the verifier comment for that SHA with zero ❌; new pushes make them stale | Tied to the SHA and auditable; still self-reported | User |
| D12 | Conventions | Prose rules become custom checks; bug classes found later become new rules | Machine-checked, not advice | User |
| D16 | Lesson→rule | One PR per rule | Fastest path to enforcement | User |
| D17 | Who opens a rule PR | Reviewer and verifier write a rule spec; the main session runs the developer agent to open the PR; the PR is high-risk (D10) and the hook asks (D15) | Read-only agents stay read-only | Claude — straightforward |
| D18 | New rule vs existing code | A new rule's existing violations go into the baseline in the same PR | Same mechanism as D3 | Claude — straightforward |
| D22 | Holding high-risk PRs | Auto-merge refuses high-risk paths; Claude deny rules block agent merges; CODEOWNERS for visibility only | One account can't approve its own PRs | User |
| D33 | Verify skill lookup | `/verifier` also finds `.claude/skills/verify/` | buttercup's skill isn't named `verify-*` | Claude — straightforward |
| D34 | Status names | `verifier` and `code-review`, posted with `gh api .../statuses/<sha>` | Commit statuses on the head SHA | Claude — straightforward |
| D41 | ⚠️ inconclusive | Gives a `failure` status, the same as ❌ | An unproven check isn't a pass | Claude — straightforward |

## Overview
| Agent | New behaviour |
|---|---|
| `/verifier` | The marker becomes `<!-- verifier-report sha=<full head sha> -->`. After posting the comment, it posts status `verifier` on that SHA: `success` only when there are 0 ❌ and 0 ⚠️, otherwise `failure`, with the counts in the description and `target_url` pointing to the comment. It looks for skills at `.claude/skills/verify*/SKILL.md` and `.cursor/skills/verify*/SKILL.md`. Its report gets a **Proposed guardrail** section. |
| `code-reviewer` | Its hard rule gains one exception: it may post status `code-review` on the reviewed head SHA (`success` for "ready", `failure` for "needs fixes" or "blocked"). Nothing else. Its report gets **Proposed guardrail**. |
| `developer` | New **guardrail-PR mode**: given one approved rule spec, it opens one PR on its own branch that adds the rule (lint rule, `scripts/checks` script or test), runs it, adds existing violations to the baseline (D18), shows the rule failing on a canary, and titles the PR `Guardrail: <rule>`. New hard rules in every mode: never add suppression comments, never edit guardrail files outside guardrail-PR mode, never weaken, skip or delete a failing check or test to get green. Report the failure instead. |
| Global `settings.json` | `permissions.deny` gains `Bash(gh pr merge*)` and `Bash(gh api *pulls/*/merge*)` (D22) |

Proposed guardrail format (shared by both reports):

| Field | Content |
|---|---|
| Bug class | What went wrong, in one line, generalised beyond this PR |
| Would have caught it | The rule or test, concretely (regex, script logic, or test case) |
| Where | `.swiftlint.yml` custom rule, `scripts/checks/<name>.sh`, or a test file |
| Baseline impact | The number of existing violations to baseline |

Non-obvious design decisions:
1. **The reviewers propose and the developer builds** (D17). Read-only agents stay read-only, and the rule PR touches guardrail files, so the guard hook prompts Adam and auto-merge never takes it.
2. **A status is a narrow, auditable write.** It names a SHA and a verdict, and is still self-reported (D9), so high-risk paths never rely on it alone.

## End-to-End Flows
### Happy path: verify, review, and a lesson learned
```
/verifier 52 → comment sha=abc (0 ❌) → status verifier=success on abc
code-reviewer 52 → finds an unguarded optional chain pattern
  ├─ status code-review=failure on abc
  └─ Proposed guardrail: SwiftLint rule …
main session → Adam approves → developer guardrail-PR mode → PR "Guardrail: …"
```

### Edge case: no GitHub PR
```
/verifier on a local branch with no PR → grid printed in chat, no status, report says why
```

## Blast Radius
| Change | What breaks |
|---|---|
| The marker gains `sha=` | Anything matching the old exact marker `<!-- verifier-report -->` still matches by prefix. Keep `contains("<!-- verifier-report")`. |
| The code-reviewer can write statuses | Its tool list is unchanged (Bash already allowed); only the hard rule text changes. |
| The global merge deny | Claude can't merge in any repo, even when asked in chat. That's intended (D22). |

## File Reference
| File | Role |
|---|---|
| [commands/verifier.md](commands/verifier.md) | Marker, status, lookup glob, Proposed guardrail |
| [agents/code-reviewer.md](agents/code-reviewer.md) | Status exception, Proposed guardrail |
| [agents/developer.md](agents/developer.md) | Guardrail-PR mode, no-weakening rules |
| [settings.json](settings.json) | Deny rules |

---

## Acceptance Criteria
- [ ] AC1: `/verifier` on a buttercup PR finds `.claude/skills/verify/`, posts a comment with `<!-- verifier-report sha=<full sha> -->`, and posts status `verifier` on that SHA. The status is `failure` when the grid has any ❌ or ⚠️.
- [ ] AC2: A rerun on the same PR edits the same comment (same comment id) and re-posts the status.
- [ ] AC3: `code-reviewer` posts status `code-review` on the reviewed SHA, matching its verdict, and makes no other GitHub writes.
- [x] AC4: Both reports include a Proposed guardrail section in the shared format when they found a bug class, and omit it otherwise.
- [ ] AC5: Given one rule spec, the developer agent in guardrail-PR mode opens one PR that adds the rule, baselines existing violations, and shows the rule failing on a canary.
- [x] AC6: The developer agent's instructions forbid suppression comments, guardrail edits outside guardrail-PR mode, and weakening checks.
- [x] AC7: `gh pr merge` is denied in any repo session.
- [ ] AC8: buttercup [50]'s auto-merge reads these statuses and the comment marker unchanged (cross-checked against its Overview).

## Required Changes
- **verifier**: steps 3, 7 and 8, and the report (see [Overview](#overview)).
- **code-reviewer**: the hard rule exception, a status step after the review, and the report section.
- **developer**: guardrail-PR mode and the hard rules.
- **settings.json**: the deny entries.

## Features Catalog
- **Extends**: none (agent setup)
- **Closes known gaps**: `/verifier` couldn't find buttercup's `verify` skill

## Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| An agent posts `success` without real evidence | Medium | Medium | The verifier status is derived from grid counts; auto-merge also parses the comment (D9); high-risk paths are excluded |
| Too many guardrail proposals | Medium | Low | Only bug classes, not one-offs; Adam approves each |

---
*Status: PARTIAL — PR #<number>*

## Implementation Status
| AC | Status | Evidence / notes |
|---|---|---|
| AC1 | ⚠️ unverified | Lookup glob `verify*`, `sha=` marker and `verifier` status are in `commands/verifier.md`; no buttercup PR run yet |
| AC2 | ⚠️ unverified | Prefix match `contains("<!-- verifier-report")` finds both old and new markers (jq check); live rerun not done |
| AC3 | ⚠️ unverified | Step 4 and the hard-rule exception are in `agents/code-reviewer.md`; not run on a PR |
| AC4 | ✅ done | Proposed guardrail section, shared 4-field table, omitted when none: both reports |
| AC5 | ⚠️ unverified | Guardrail-PR mode is in `agents/developer.md`; not run on a rule spec |
| AC6 | ✅ done | "Hard rules (every mode)" block at the top of `agents/developer.md` |
| AC7 | ✅ done | `gh pr merge --help` → "Permission to use Bash … has been denied" |
| AC8 | ⚠️ unverified | buttercup [50] is not in this repo to cross-check |

### Needs attention
- Run `/verifier` and code-reviewer on a buttercup PR (open-items #3, #4).
- Run developer guardrail-PR mode on one approved proposal.
- Cross-check buttercup [50]'s Overview against the `verifier`/`code-review` contexts and the `sha=` marker.
