---
name: clickable-mockup
description: Build a clickable app mockup as one private artifact page, with a phone to tap through at the top and a board of every screen and state below, both drawn by the same code. Use when the user asks for a clickable mockup, a tappable prototype, full mockups of an app or feature, or a board of all screens, and after a design direction is approved. Not for choosing a visual direction, a single still frame, or app code.
---

# Clickable mockup

One page, two views of the same screen functions:

- **The phone**: real state, so a tap changes what later screens show.
- **The board**: every screen and state, grouped. Tapping a name opens that state in the phone.

Because both come from one function per screen, the board never drifts from the phone.

## Before building

1. **The look is settled.** Use the project's design system or approved direction. If there is none, run `design-workflow` first and get a direction approved.
2. **The behaviour is known.** Read the project's product and feature docs. Where they conflict with the request, or a flow has a gap, run `grill-me` before drawing.
3. **List the screens.** For each feature: default, empty, loading, offline or error, long text, large text, each role, and every sheet and confirmation. This list becomes the board.

## Build

1. Copy `template/` to the project's mockup folder (`.claude/design/mockups/<slug>/`). If the project has no such folder, use the scratchpad.
2. Put the look in `app.css`: tokens in `:root`, then the components. Leave `kit.css` and `kit.js` alone unless the kit itself is wrong.
3. Replace the sample app in `app.js`. It fills one object, `MOCK`:

| Key | Holds |
|---|---|
| `fresh()` | A new copy of the starting state. Plain JSON only |
| `tabs` | `{route: label}` for the tab bar |
| `screens` | `{route: (S, arg) => html}` |
| `sheets` | `{name: (S, ...args) => html}`. Needs a heading with `id="sht"` |
| `actions` | `{name: (S, kit, ...args) => {}}`. Change `S`, and the kit redraws |
| `other(S)` | `[[label, fn]]`: what other people can do next |
| `flows` | `{label: fn}`: shortcuts to the start of each main flow |
| `roles` | `{key: label}`, or leave out |
| `board` | `[[group, [frame, ...]]]`, where a frame is `{title, n, a, set, sheet, fix, k}` |

In markup, `data-a="name:arg"` runs an action and `data-f="field"` binds an input to `S.form.field`. Built-in actions: `go`, `tab`, `back`, `sheet`, `close`, `toast`.

## Rules that came from real bugs

- Escape everything typed or loaded with `esc()`.
- Derive status from the records, and never store it twice. Lists, badges and counts then agree on their own.
- Any flow with a second person needs an entry in `other`, or the viewer gets stuck halfway.
- Check that sample data is possible: nobody reviews their own item, limits hold, weekdays match their dates.
- Toasts sit at the top and ignore taps. At the bottom they cover sheet buttons.
- Sticky headers inside a padded scroller need a negative `top` equal to the padding.
- Give plain controls a 44px target. If one cannot be that large, say so and offer another route.
- Status needs words as well as colour. Motion stops under reduced motion.
- Invent members and content. Use 555 phone numbers. Draw covers, photos and logos rather than copying them.

## Check

Run these side by side from the mockup folder, in one tool call. They need `uv` and Chrome.

```bash
S=~/.claude/skills/clickable-mockup/scripts
uv run -q --no-project --with playwright python $S/check.py . 360 > /tmp/mock360 2>&1 &
uv run -q --no-project --with playwright python $S/check.py . 390 > /tmp/mock390 2>&1 &
uv run -q --no-project --with playwright python $S/check.py . shots <out-dir> > /tmp/mockshots 2>&1 &
wait; cat /tmp/mock360 /tmp/mock390 /tmp/mockshots
```

- The width runs open every board screen in the phone and report script errors, sideways overflow, clipped labels and small targets.
- `shots` saves one picture per board group. **Look at every picture**, fix what is wrong, and run again.
- Write a short Playwright script that taps through each main flow from start to end, with one process per flow. A mockup whose flows were not tapped is not finished. Keep these scripts in the scratchpad.

## Publish and hand over

1. Read the artifact server's `guide` topic `pages` once per session. Publish `index.html`, `kit.css`, `app.css`, `kit.js` and `app.js` with `publish_files`. It starts private.
2. For later changes, publish to the same slug so the link stays the same.
3. If the project keeps `.claude/design/mockups.md`, add or update the row: link, source, states, status, date.
4. Tell the user what is clickable, what was tested and what was not, and every place where you departed from their notes.

Stop there. Specs and PRDs wait for approval of the mockup.
