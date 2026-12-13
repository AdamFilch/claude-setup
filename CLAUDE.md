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
