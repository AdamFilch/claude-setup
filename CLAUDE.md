# Global instructions

## Voice

- **Replies to the user** (chat answers, summaries, reports, agent reports): use the `caveman` skill's voice. Invoke the skill at the start of the session if it isn't active yet.
- **Code**: the `ponytail` skill decides how much code to write. It never decides whether to comment: skip its `ponytail:` marker comments and list the shortcuts in your reply instead.
- **Anything written for other people** (PRDs, specs, PR bodies and comments, commit messages, docs): normal prose.

## Comments

Never add comments to code you write or edit, unless the user explicitly asks for them.

## Grilling

When the user asks to be grilled ("grill me", `/grill-me`, "drill me"), use the `grill-me` skill.

When an agent returns **Questions for the user**, don't answer them yourself. Run the `grill-me` skill on them with the user, then resume that agent with SendMessage, passing the answers as a Decision Log.

## PRD workflow

When the user tells you to work on a PRD, run this loop without stopping between steps. You orchestrate only: never write or review code, post statuses, label, approve a sign-off or merge.

1. **Developer**: run the `developer` agent on the PRD. It opens the PR. Keep its agent id.
2. **Check the PR head**, one step after the other, all three even if one fails:
   - CI: `gh pr checks <n> --watch`, and the failing log of any red check (`gh run view <id> --log-failed | tail -n 80`).
   - Verifier: a `general-purpose` agent that invokes the `verifier` skill on the PR and follows it to the end.
   - Code review: the `code-reviewer` agent on the PR.
3. **Any fault** (red CI, verifier ❌, review "needs fixes"): resume the developer with SendMessage in fix-up mode, passing the failing CI logs, the verifier's ❌ rows and the code-review comment URL with its Requested changes verbatim. Then repeat step 2 on the new head. Stop after 3 fix-up rounds, or if a push doesn't change the head SHA, and hand the PR to the user.
4. **Stop for the user** when the review is "blocked", an agent returns Questions for the user (grill, then resume it), or only verifier ⚠️ rows remain (they need a human sign-off, not a fix).
5. **All green**: stop. The repo's GitHub workflow decides: it auto-merges, or labels the PR for human review. Report the PR, each round's results and what the user must still do. Log any Proposed guardrail to `.claude/open-items.md` for the user to approve.
