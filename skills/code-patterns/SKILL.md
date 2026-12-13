---
name: code-patterns
description: Stack-specific coding patterns, loaded one reference at a time. Use when writing or reviewing code in a stack listed in its index (React and Next.js frontends, Node.js backends), to load only that stack's patterns.
---

# Code patterns

Load only the reference that matches the code you are touching. Never load more than one unless the task spans both stacks. If no row matches, don't load anything.

| Stack | Load when the code is | Reference |
|---|---|---|
| React / Next.js frontend | React components, hooks, client state, Next.js pages and render performance | `references/react-nextjs-frontend.md` |
| Node.js backend | Node.js, Express or Next.js API routes, server-side data access, API design | `references/node-backend.md` |

The project's `CLAUDE.md` and the surrounding code override these patterns.

## Adding a stack

1. Write `references/<stack>.md` with that stack's patterns only.
2. Add one row to the table above.
3. Add the stack's name to the `description` list, so the skill triggers for it.
