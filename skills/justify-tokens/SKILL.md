---
name: justify-tokens
description: Measure and justify token usage, either for one Claude Code session and its subagents, or across the whole agentic workflow (every agent role, skill and project over a time window), find what costs the most, rate efficiency out of 10, and save a dated brief to ~/Projects/claude-setup/token-usage-brief/. Use when the user runs /justify-tokens (optionally with `workflow`, a number of days or a project name), asks why a session or agent used so many tokens, how their agents and workflow use tokens, or how to make their setup more token-efficient.
---

# Justify tokens

Explain where this session's tokens went, using measured numbers from the transcripts. Then save the findings as a dated brief.

## Rules

- **Never `Read` or `cat` a transcript `.jsonl`.** They are megabytes long. Only run `scripts/analyze.py` on them, which prints aggregates.
- Use only measured numbers. If you estimate something (for example screenshot token cost), label it as an estimate.
- Don't change any settings, agents or skills. This skill only reports. Offer the fixes at the end.

## Modes

- **Session** (default): the current session and its subagents. Follow Steps below.
- **Workflow**: when the user says `workflow`, gives a number of days or a project, or asks about their agents or workflow in general. Follow Workflow mode below.

## Steps

1. **Measure.** One command finds the current session (the newest `*.jsonl` for this folder) and its subagents, and prints aggregates for each:

   ```bash
   python3 -I ~/.claude/skills/justify-tokens/scripts/analyze.py
   ```

   If the user names another session or agent, pass its `.jsonl` paths as arguments instead. For each transcript it prints the model, calls, first and peak context, cache reads and writes, output, and an input-equivalent cost (reads ×0.1, writes ×1.25 at the 5-minute TTL or ×2 at the 1-hour TTL, output ×5). It also prints the baseline share of reads, cold cache rewrites, per-run segments, tool schema sizes by MCP server, text injected before the first call, tool calls and tool-result sizes.

2. **Attribute.** Explain *why* the top three cost drivers exist, and read only what explains them. For an agent's model and effort, grep its frontmatter (`grep -m3 -E '^(model|effort|tools):' ~/.claude/agents/<name>.md`) instead of reading the whole file. Check, in this order:
   - **Fixed baseline.** First-call context × calls: tool schemas (MCP servers the agent never called), skill listing, hooks, CLAUDE.md.
   - **Round trips.** Many small calls (simulator taps, polling), each re-reading the whole context.
   - **Context growth.** Screenshots and large tool results that stay for every later call.
   - **Resumed agents** carrying a long history into a short follow-up.
   - **Duplicated work.** Nested reviews, checks rerun by the reviewer, rebuild loops.
   - **Cold cache rewrites** from idle gaps.
   - **Model and effort fit** for each role.

3. **Compare.** If an earlier brief exists, read only its rating and its cost table: `f=$(ls -t ~/Projects/claude-setup/token-usage-brief/*.md | head -1); sed -n '/^## 2/,/^## 4/p' "$f"`.

4. **Rate.** Give an efficiency score out of 10. List what works well and what costs the most for no benefit.

5. **Write the brief** to `~/Projects/claude-setup/token-usage-brief/YYYY-MM-DD_HH-MM.md`, using the local time of execution (`date +%Y-%m-%d_%H-%M`). Create the folder if it's missing, and never overwrite an earlier brief. Use these sections:
   1. **How Claude worked the task.** The orchestration flow as an ASCII diagram: main session, agents, skills, user questions, resumes.
   2. **Where the tokens went.** A table per agent (model, calls, first/peak context, reads, writes, output), weighted cost, then one subsection per cost driver with its numbers.
   3. **Rating.** The score, what works, and what's wasted.
   4. **How to make it more efficient.** A ranked table: change, where (file or setting), expected saving.
   5. **Quick reference.** The two or three rules that matter most.

   Note what got better or worse since the brief from step 3.

6. **Reply** with the top cost drivers, the rating, the top fixes and the brief's full path. Offer to apply the fixes.

## Workflow mode

An audit of the whole agentic workflow, reported like a prompt audit: findings with a location, evidence and a proposed fix.

1. **Measure.** `python3 -I ~/.claude/skills/justify-tokens/scripts/analyze.py --workflow <days, default 14> [project name part]`. It prints, per agent role: runs, calls per run, average first and peak context, input-equivalent cost and share, cold cache rewrites and output per run. It also prints cost by project, the agent sequences each session ran (for example `developer > code-reviewer`), the top tools per role and the slash commands used.
2. **Describe the workflow.** An ASCII diagram of how the work flows (commands, agents in their usual order, skills, user questions), drawn from the agent sequences, with each role's share of cost on it.
3. **Audit.** For each of the top cost drivers, find the line that causes it: the agent's frontmatter (`model`, `effort`, `tools`), its context-loading steps, the skill or hook it loads, or the setting. Check the same causes as session mode step 2, plus:
   - a role whose calls per run or peak context grow far beyond the others
   - a role run more often than the workflow needs (repeated reviews, re-runs)
   - tools a role calls many times in a row (taps, screenshots, polling)
   - roles whose model or effort doesn't fit what the numbers show they do
4. **Report** each finding as a row: `file:line` (or setting), what costs, the evidence (numbers from step 1), why it costs, confidence (high, medium, low) and the fix. Rank by expected saving. Then give the fixes as a proposed diff. Don't apply it unless the user asks.
5. **Write the brief** to `~/Projects/claude-setup/token-usage-brief/YYYY-MM-DD_HH-MM_workflow.md` with these sections: How the workflow runs (the diagram), Where the tokens went (the role table and project split), Findings (the table), Rating (score out of 10, what works, what's wasted), Proposed diff. Note what changed since the newest earlier `*_workflow.md` brief, reading only its Findings and Rating.
6. **Reply** with the diagram, the top three findings, the rating and the brief's full path. Offer to apply the diff.
