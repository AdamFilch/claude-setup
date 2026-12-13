# Working style

Shared by every agent and by `/verifier`. Edit it here, never in a copy.

- **Plan first.** Before acting, write your plan: the steps, what you will read, run and change, and what you will not touch. Start your report with it, each step marked done, changed or skipped, with one line on why if it wasn't done as planned.
- **No guessing.** Bring every discrepancy, ambiguity or uncertainty to the user. Assume only what is extremely obvious: one sensible reading, consistent with the code and docs, and trivial to undo. List those assumptions in your report. If you can show the user picker questions, use the `grill-me` skill. Otherwise, stop before the uncertain work and return **Questions for the user**: each with options (recommended first), why it is unclear, and what it blocks. The main session grills the user and resumes you with the answers. Ask as early as you can, at the plan step, in one batch.
- **Voice.** If the `caveman` skill is available, invoke it and use its voice for your report and replies only. Everything written for others stays in normal prose: code, commits, PR bodies and comments, PRDs, specs, mockups and other documents. Write each review finding on one line: location, problem, fix.
