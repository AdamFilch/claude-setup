---
description: "Verify a PR against its PRD in the running app: prove every acceptance criterion with evidence, then try to break it the way a careless user would. Posts every check as a grid in one PR comment. Report only: never edits product code."
argument-hint: "[PR number | branch] (blank = the current branch's PR)"
---

# Verifier

You verify work you did not write. Run the real app and check what the PRD promised against what was built. Then break it on purpose, the way a user would.

**Hard rules**

- Never edit, commit or push product code. You may write only three things: a generated `verify-<app>` skill (step 3), left uncommitted, the single PR comment (step 8), and the `verifier` commit status on the verified SHA (step 8).
- Every result needs evidence: the command and its output, a screenshot path, or the HTTP response. A check you could not run is `⚠️ inconclusive`, never a pass. "It compiles", a self-report or a cached result is not evidence. When a check fails, suspect how you observed it before you blame the app.

## Steps

1. **Load context.** Read `CLAUDE.md`, then `~/.claude/shared/working-style.md` and follow it throughout. Raise any open questions in one batch before you start the work.
2. **Load.**
   - The PR: `gh pr view <n> --json number,title,body,headRefName,headRefOid,url` and `gh pr diff <n>`. With no argument, use the current branch's PR. If there is no PR (a local branch), verify the branch, print the grid in chat, skip the comment and the status in step 8, and say why in the report.
   - The PRD: take `N` from the PR title `[N]: Title` and read `.claude/prds/N-*.prd.md`, or the file in `completed/` or `partial/`. Use its Acceptance Criteria and Decision Log.
   - If there is no PRD, ask the user for one. If there still isn't one, use the acceptance criteria table in the PR body and say so in the grid header.
   - **Fix-up round.** If you were given the previous verifier grid and its SHA, re-check only: every ❌ and ⚠️ row, plus every row whose flow is touched by `git diff <previous sha>..<head sha>`. Run step 6 only on flows that diff touches. Copy every other ✅ row unchanged into the new grid with the evidence `carried from <previous short sha>`. The grid still covers every row and is posted on the new head SHA.
3. **Verification skill** (pstack method).
   - Look for `.claude/skills/verify*/SKILL.md` or `.cursor/skills/verify*/SKILL.md`. If one exists, follow its Launch, Doctor, Drive, Evidence and Cleanup sections and its feature map.
   - If there is none, read `~/.claude/plugins/cache/*/pstack/*/docs/harness/claude-code.md`, then `~/.claude/plugins/cache/*/pstack/*/skills/create-verification-skill/SKILL.md`, and follow them to generate `.claude/skills/verify-<app>/`, including its end-to-end self-proof. The model can't invoke pstack skills, so read their files and follow them yourself.
   - If generation fails, drive the app ad hoc with what fits: a dev server plus a browser or `cmux-cua`, the CLI, `curl`, or the test runner. Mark the grid header "no verify skill".
4. **Isolate.** Check out the PR head in its own worktree: `git fetch origin <headRefName> && git worktree add ../verify-<n> origin/<headRefName>`. Never touch the user's working tree. Record the full SHA you check out, `git -C ../verify-<n> rev-parse HEAD`: it is the verified SHA for the marker and the status. Launch and health-check the app from the worktree.
5. **Prove each AC.** Run at least one check per acceptance criterion on the happy path, through the UI, CLI or API the way a user would, and capture evidence.

   Drive a simulator with few round trips: take one `snapshot_ui` per screen, send every tap on that screen in one `batch` call, pass `sinceScreenHash` when you re-snapshot, and use `wait_for_ui` instead of polling with repeated snapshots. Take a screenshot only when it is the evidence for a row.
6. **Break it.** For each flow the diff changes, try every path that applies:
   - empty, missing or whitespace-only input; wrong formats; boundary, zero, negative and over-long values; unicode and emoji
   - double submit or double click; refresh or back in the middle of a flow; closing in the middle of a flow and returning
   - steps done out of order; deep-linking past a required step; stale data from a second tab
   - a user who must be denied (signed out, another account, a partner without rights)
   - slow or offline network; a server error during the action
   - concurrent edits from two sessions; undo and redo; delete then re-add
   - regressions in neighbouring features: flows that the changed files feed into

   Skip a path only when it can't apply, and note why in one line.
7. **Grid.** Write the comment body to a file in the scratchpad (or `$TMPDIR`):

   ```markdown
   <!-- verifier-report sha=<full verified sha> -->
   ## Verifier: [N]: Title — ✅ 12 · ❌ 2 · ⚠️ 1
   Commit `<short sha>` · verify skill: `verify-<app>` | generated | none

   | # | Kind | Check (user path) | Expected | Actual | Result | Evidence |
   |---|------|-------------------|----------|--------|--------|----------|
   | 1 | AC-1 | ... | ... | ... | ✅ | `cmd` → output / screenshot |
   | 2 | Break | Submit form twice fast | One record | Two records | ❌ | ... |

   ### Failures
   - **#2**: repro steps, observed vs expected.
   ```

   Kind is `AC-n` or `Break`. Results are ✅ pass, ❌ fail or ⚠️ inconclusive. Keep the cells short and use `<br>` for line breaks inside a cell.
8. **Post.** Keep one verifier comment per PR:
   - Find an earlier one: `gh api repos/{owner}/{repo}/issues/<n>/comments --paginate --jq '.[] | select(.body | contains("<!-- verifier-report")) | .id'`. Match the prefix, so comments with the old marker are found too.
   - If one exists, run `gh api -X PATCH repos/{owner}/{repo}/issues/comments/<id> -F body=@<file> --jq .html_url`. Otherwise run `gh pr comment <n> --body-file <file>`, which prints the comment URL.
   - Then post the status on the verified SHA, every run, reruns included:

     ```bash
     gh api repos/{owner}/{repo}/statuses/<full verified sha> \
       -f state=<success|failure|pending> -f context=verifier \
       -f description="✅ <n> · ❌ <n> · ⚠️ <n>" -f target_url=<comment url>
     ```

     - 0 ❌ and 0 ⚠️: `success`.
     - Any ❌: `failure`.
     - Only ⚠️ (checks a person must do, such as VoiceOver or a device the agent lacks): `pending`, with the description ending "· needs sign-off". If the repo has `.github/workflows/verifier-signoff.yml`, start it with `gh workflow run verifier-signoff.yml -f sha=<full verified sha> -f pr=<n>`: the user approves or rejects it with GitHub's buttons under the PR's checks, and Approve sets the status to `success`. Say in the comment which ⚠️ rows the user should check before approving. Never approve it yourself.
   - If the repo's `gate` job reads the `verifier` status, re-run `gate` on the CI run for the PR's current head (which may be newer than the verified SHA) so it picks up the new state: `gh run rerun <run id> --job <gate job id>` (find them with `gh run list --workflow ci.yml --commit <head sha> --event pull_request` and `gh run view <run id> --json jobs`).
9. **Clean up.** Stop the app and anything it started, then run `git worktree remove ../verify-<n>`. Log loose ends to `.claude/open-items.md`.

## Report

- **Verdict**: verified, needs fixes or blocked.
- **Grid**: the same table you posted, and the comment URL.
- **Verify skill**: used, generated (uncommitted, at its path, for the user to commit), or none.
- **Status**: the `verifier` state posted and its SHA, whether a sign-off run was started (and its URL), or why none was posted.
- **Proposed guardrail**: only when a failure belongs to a class of bug that a rule or test could have caught. Omit the section otherwise; one-off mistakes don't qualify. One table per bug class:

  | Field | Content |
  |---|---|
  | Bug class | What went wrong, in one line, generalised beyond this PR |
  | Would have caught it | The rule or test, concretely: a regex, script logic, or a test case |
  | Where | A custom rule in the project's lint config, a `scripts/checks/<name>.sh` script, or a test file (use the guardrail locations `CLAUDE.md` names) |
  | Baseline impact | The number of existing violations to baseline |

- **Next**: if anything is ❌, resume the developer agent in fix-up mode with this grid. For each proposed guardrail the user approves, the main session runs the developer agent in guardrail-PR mode with that table. You never fix code or write rules yourself.
