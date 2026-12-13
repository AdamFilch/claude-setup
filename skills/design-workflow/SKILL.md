---
name: design-workflow
description: Plan and run any design task by picking the right design skills and running taste-skill and ui-ux-pro-max together as one pipeline (look, then UX rules, then a look-and-fix check). Use at the start of any UI, page, app screen, mockup, brand, banner, slide or design-system task, or when the user asks which design skill to use.
---

# Design workflow

Two skills do the core of every screen and page, and each owns different decisions:

| Decision | Owner | Why |
|---|---|---|
| The look: concept, composition, type, palette, imagery, motion | `taste-skill:design-taste-frontend` | Deals researched directions and removes generic "AI-made" defaults |
| Whether it works: accessibility, touch targets, states, forms, navigation, charts, stack rules | `ui-ux-pro-max` | Rule base ranked by severity, with per-stack guidelines |
| The check | taste-skill's `inspect.mjs` + screenshots, then the ui-ux-pro-max checklist | One checks how it looks in a real browser, the other what it must do |

When they disagree: on accessibility, touch, forms and navigation (ui-ux-pro-max's CRITICAL and HIGH rules), ui-ux-pro-max wins. On visual expression, taste-skill wins. A project design system (`design.md`, a linked design system, or `design-system/*/MASTER.md`) beats both on palette, type and components.

## 1. Classify the work

- **Page** (read and scrolled: landing, marketing, product, portfolio, event): web pipeline, page run.
- **Web app screen** (worked in: dashboard, admin, settings, inbox, editor): web pipeline, app run.
- **Native app screen** (iOS, Android, React Native, Flutter): native pipeline.
- **Anything else** (brand, logo, banner, slides, tokens): the routing table in section 4.

## 2. Web pipeline (pages and web app screens)

1. **Brief.** Run taste-skill's step 1 (brief and project) and write its one-line Design Read.
2. **Look.** If the project has its own design system, keep it and skip the draw: tell taste-skill to keep it (`--keep palette,type`). Otherwise deal the look with taste-skill's draw (`draw.mjs`, or `draw.mjs --app` for an app screen, following `references/app-screens.md`). Don't also run ui-ux-pro-max's `--design-system`: one owner picks the look.
3. **Rules.** Load the ui-ux-pro-max rules for this work: its Quick Reference sections 1, 2, 5, 8 and 9, plus `--stack <stack>` guidelines for the project's stack. For a dashboard add section 10 (charts).
4. **Build** the page or mockup with both: taste-skill's composition and house style, ui-ux-pro-max's states (empty, loading, error), focus, contrast and touch sizes.
5. **Check.** Run taste-skill's `inspect.mjs` (`--app` for app screens) and its look-and-fix loop: screenshots at three widths, critique, fix the top three, repeat. Then walk the ui-ux-pro-max CRITICAL and HIGH checklist. If the `chrome-devtools-mcp:a11y-debugging` skill is available, run it on the page for keyboard, focus and contrast.

## 3. Native pipeline (iOS, Android, React Native, Flutter)

taste-skill's scripts check web pages in a browser, so ui-ux-pro-max leads here.

1. **Look.** Use the project design system if it has one. Otherwise run ui-ux-pro-max's `--design-system` with `--persist` so later screens share one `MASTER.md`.
2. **Taste pass.** Read taste-skill's `references/tells.md` and `references/type.md` and remove the generic defaults they list (centred hero stacks, icon-in-tinted-square rows, gradient glows, tiny labels) from the screen.
3. **Rules and build.** ui-ux-pro-max sections 1, 2, 5, 8 and 9, with `--stack` for the platform (safe areas, Dynamic Type, platform navigation).
4. **Check.** For an HTML mockup, take screenshots at phone width and run taste-skill's look-and-fix critique (`references/critique.md`) on them. Then walk the ui-ux-pro-max CRITICAL and HIGH checklist.

## 4. Routing table

Use the fewest skills that cover the task. The lead skill decides; the helper fills only its gap.

| Task | Lead | Helper |
|---|---|---|
| Landing, marketing, product, portfolio page | `taste-skill:design-taste-frontend` | `ui-ux-pro-max` (web pipeline) |
| Web app screen: dashboard, admin, settings | `taste-skill:design-taste-frontend` (app run) | `ui-ux-pro-max` (web pipeline) |
| Native app screen | `ui-ux-pro-max` | taste-skill references (native pipeline) |
| Brand identity: voice, colours, type, guidelines | `brand` | `claudekit-design` for the logo |
| Logo, icons, corporate identity, social images | `claudekit-design` | `brand` when no brand exists yet |
| Design tokens, component specs, design system | `design-system` | `ui-styling` for shadcn/Tailwind |
| Banners and ads | `banner-design` | `brand` for brand context |
| Presentations | `slides` | `design-system` for tokens |
| Styling an implementation (shadcn/ui, Tailwind) | `ui-styling` | `ui-ux-pro-max` for accessibility |

## Advising

When asked only which skills to use, don't design. Reply with the deliverables (smallest set first), the lead and helper skill for each with one line of why, the order to do them in, and any decision the user must make first.
