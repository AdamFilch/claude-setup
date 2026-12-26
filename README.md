# claude-setup

My Claude Code configuration: the agents, commands, hooks and skills I use to take a feature from an idea to a reviewed pull request.

## How a feature gets built

1. `/plan-prd` asks questions until the decisions are settled, then writes a numbered spec with acceptance criteria.
2. The `developer` agent builds it on its own branch and opens a pull request.
3. CI, a `code-reviewer` agent and a `verifier` agent check that pull request at the same time. The verifier tests the running app against each acceptance criterion.
4. Failures go back to the developer agent, for at most three rounds. After that I take over.
5. The project's own GitHub workflow decides whether to merge or to wait for me. The agents are not allowed to merge.

## What's in here

| Path | What |
|---|---|
| `CLAUDE.md` | Instructions loaded in every project |
| `agents/` | Architect, designer, delegation, developer, code reviewer and verifier |
| `commands/` | Slash commands for planning, pull requests and saved sessions |
| `hooks/guard-edits.py` | Blocks edits that silence a linter or type checker, and asks before its own guardrails change |
| `settings.json` | Permissions, including a ban on merging and force-pushing |
| `skills/` | Reusable instructions for design, code patterns and reviews |
| `token-usage-brief/` | Measurements of what the workflow costs in tokens, and what I changed because of them |

## Using it

`install.sh` links these files into `~/.claude`. It moves any files it replaces into `~/.claude/backups/`.

Read `settings.json` before you run it. It is written for my machine and includes absolute paths and a local proxy address, so it will not work unchanged on yours.

## Credits

Some skills are third-party work, not mine. The skills by ClaudeKit name their author in their `SKILL.md` files, and `skills/ui-styling/` includes its license.
