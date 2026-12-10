---
name: justify-tokens
description: Measure and justify the token usage of the current Claude Code session and its subagents, find what costs the most, rate efficiency out of 10, and save a dated brief to ~/Projects/claude-setup/token-usage-brief/. Use when the user runs /justify-tokens or asks why a session or agent used so many tokens, what is taking the most tokens, or how to make their setup more token-efficient.
---

# Justify tokens

Explain where this session's tokens went, using measured numbers from the transcripts. Then save the findings as a dated brief.

## Rules

- **Never `Read` or `cat` a transcript `.jsonl`.** They are megabytes long. Only run `scripts/analyze.py` on them, which prints aggregates.
- Use only measured numbers. If you estimate something (for example screenshot token cost), label it as an estimate.
- Don't change any settings, agents or skills. This skill only reports. Offer the fixes at the end.

## Steps

1. **Find the transcripts.** The project folder is `~/.claude/projects/<cwd with / replaced by ->/`. The current session is the most recently modified `*.jsonl` there, and its subagents are in `<session-id>/subagents/agent-*.jsonl`. Each subagent has a `.meta.json` with its type and description. If the user names a different session or agent, use that one instead.

   ```bash
   P=~/.claude/projects/$(pwd | sed 's|/|-|g'); S=$(ls -t "$P"/*.jsonl | head -1); echo "$S"; ls "${S%.jsonl}/subagents/" 2>/dev/null
   ```

2. **Measure.** Run the script on the main transcript and every subagent transcript:

   ```bash
   python3 -I ~/.claude/skills/justify-tokens/scripts/analyze.py "$S" "${S%.jsonl}"/subagents/agent-*.jsonl
   ```

   For each transcript it prints:
   - model, calls, first and peak context, cache reads, cache writes, output and input-equivalent cost (reads ×0.1, writes ×1.25, output ×5)
   - the baseline share of reads
   - cold cache rewrites (idle gaps over the cache TTL)
   - per-run segments (a resumed agent shows several runs)
   - tool schema sizes by MCP server
   - text injected before the first call (skill listing, hooks, instructions)
   - tool calls and tool-result sizes

3. **Attribute.** Read the agent definitions involved (`~/.claude/agents/*.md`: their `model`, `effort`, `tools:` and context-loading steps), plus `~/.claude/settings.json` hooks, to explain *why* each cost exists. Check:
   - **Fixed baseline.** First-call context × calls: tool schemas (which MCP servers did the agent never call?), skill listing, hooks, CLAUDE.md files.
   - **Round trips.** Many small calls, such as simulator taps or polling, each re-read the whole context.
   - **Context growth.** Screenshots and large tool results that stay in context for every later call.
   - **Resumed agents** that carry a long history into a short follow-up.
   - **Duplicated work.** Nested reviews, checks rerun by the reviewer, rebuild loops.
   - **Cold cache rewrites** from idle gaps.
   - **Model and effort fit** for each role.

4. **Rate.** Give an efficiency score out of 10. List what works well and what costs the most for no benefit.

5. **Write the brief** to `~/Projects/claude-setup/token-usage-brief/YYYY-MM-DD_HH-MM.md`, using the local time of execution (`date +%Y-%m-%d_%H-%M`). Create the folder if it's missing, and never overwrite an earlier brief. Use these sections:
   1. **How Claude worked the task.** The orchestration flow as an ASCII diagram: main session, agents, skills, user questions, resumes.
   2. **Where the tokens went.** A table per agent (model, calls, first/peak context, reads, writes, output), weighted cost, then one subsection per cost driver with its numbers.
   3. **Rating.** The score, what works, and what's wasted.
   4. **How to make it more efficient.** A ranked table: change, where (file or setting), expected saving.
   5. **Quick reference.** The two or three rules that matter most.

   Compare with the newest earlier brief in the folder, if there is one, and note what got better or worse.

6. **Reply** with the top cost drivers, the rating, the top fixes and the brief's full path. Offer to apply the fixes.
