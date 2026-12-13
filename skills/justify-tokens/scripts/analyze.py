import collections
import json
import sys
from pathlib import Path

READ, WRITE_5M, WRITE_1H, OUT = 0.1, 1.25, 2.0, 5.0


def load(path):
    for line in open(path):
        try:
            yield json.loads(line)
        except json.JSONDecodeError:
            continue


def tool_label(c):
    n = c["name"]
    if n == "Bash":
        words = c["input"].get("command", "").split()
        return "Bash:" + (words[0][:30] if words else "")
    if n == "Skill":
        return "Skill:" + c["input"].get("skill", "")
    return n


def analyze(path):
    seen, calls, ids = set(), [], {}
    tools, res_chars, res_n = collections.Counter(), collections.Counter(), collections.Counter()
    injected, shape, models, meta = collections.Counter(), None, set(), {}
    before_first_call = True
    meta_path = Path(str(path).replace(".jsonl", ".meta.json"))
    if meta_path.exists():
        meta = json.load(open(meta_path))
    for e in load(path):
        m = e.get("message") or {}
        t = e.get("type")
        if t == "attachment" and before_first_call:
            a = e.get("attachment") or {}
            injected[a.get("type", "?")] += len(json.dumps(a))
        if t == "api-request-shape" and shape is None:
            shape = e.get("shape") or {}
        if t == "user" and isinstance(m.get("content"), str):
            calls.append(None)
        if t == "user" and isinstance(m.get("content"), list):
            for c in m["content"]:
                if isinstance(c, dict) and c.get("type") == "tool_result":
                    cc = c.get("content")
                    n = ids.get(c.get("tool_use_id"), "?")
                    res_chars[n] += len(cc) if isinstance(cc, str) else len(json.dumps(cc))
                    res_n[n] += 1
        if t == "assistant":
            u = m.get("usage")
            if u and m.get("id") not in seen:
                seen.add(m.get("id"))
                before_first_call = False
                models.add(m.get("model"))
                r, w, i, o = (u.get(k, 0) or 0 for k in
                              ("cache_read_input_tokens", "cache_creation_input_tokens", "input_tokens", "output_tokens"))
                w1h = (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens", 0) or 0
                calls.append((e.get("timestamp", "")[:19], r + w + i, r, w, o, w1h))
            for c in m.get("content") or []:
                if isinstance(c, dict) and c.get("type") == "tool_use":
                    ids[c["id"]] = tool_label(c)
                    tools[ids[c["id"]]] += 1

    real = [c for c in calls if c]
    if not real:
        return
    reads = sum(c[2] for c in real)
    writes = sum(c[3] for c in real)
    out = sum(c[4] for c in real)
    w1h = sum(c[5] for c in real)
    base = real[0][1]
    print(f"\n== {Path(path).name}  {meta.get('agentType', 'main')}  {meta.get('description', '')}")
    print(f"model {sorted(filter(None, models))}  calls {len(real)}  first_ctx {base}  peak_ctx {max(c[1] for c in real)}")
    cost = reads * READ + (writes - w1h) * WRITE_5M + w1h * WRITE_1H + out * OUT
    print(f"cache_read {reads}  cache_write {writes} (1h {w1h})  output {out}  input_equiv {round(cost)}")
    print(f"baseline share of reads: {round(100 * min(base * len(real), reads) / max(reads, 1))}%")
    cold = [c for c in real if c[2] == 0 and c[3] > 20000]
    print(f"cold cache rewrites: {len(cold)} ({sum(c[3] for c in cold)} tokens) at {[c[0] for c in cold]}")

    seg, cur = [], []
    for c in calls:
        if c is None:
            if cur:
                seg.append(cur)
            cur = []
        else:
            cur.append(c)
    seg.append(cur)
    for k, s in enumerate(x for x in seg if x):
        print(f"  run {k}: calls {len(s)} ctx {s[0][1]}->{s[-1][1]} reads {sum(x[2] for x in s)} out {sum(x[4] for x in s)}")

    if shape:
        by, n = collections.Counter(), collections.Counter()
        for x in shape.get("tools") or []:
            name = x.get("name", "?") if isinstance(x, dict) else str(x)
            group = name.split("__")[1] if name.startswith("mcp__") else "builtin"
            by[group] += len(json.dumps(x))
            n[group] += 1
        print(f"tool schemas: {sum(n.values())} tools, {sum(by.values())} chars;",
              [(g, n[g], c) for g, c in by.most_common()])
        print(f"system prompt chars: {len(json.dumps(shape.get('system')))}")
    print("injected before first call (chars):", injected.most_common(10))
    print("tool calls:", tools.most_common(12))
    print("tool result chars:", [(k, v, res_n[k]) for k, v in res_chars.most_common(10)])


def current_session():
    proj = Path.home() / ".claude/projects" / str(Path.cwd()).replace("/", "-")
    main = max(proj.glob("*.jsonl"), key=lambda f: f.stat().st_mtime)
    return [main, *sorted(main.with_suffix("").glob("subagents/agent-*.jsonl"))]


def summarize(path):
    meta = Path(str(path).replace(".jsonl", ".meta.json"))
    role = json.load(open(meta)).get("agentType", "?") if meta.exists() else "main"
    seen, calls, tools, cmds = set(), [], collections.Counter(), collections.Counter()
    for e in load(path):
        m = e.get("message") or {}
        if e.get("type") == "user" and isinstance(m.get("content"), str) and "<command-name>" in m["content"]:
            cmds[m["content"].split("<command-name>")[1].split("<")[0]] += 1
        if e.get("type") != "assistant":
            continue
        u = m.get("usage")
        if u and m.get("id") not in seen:
            seen.add(m.get("id"))
            r, w, i, o = (u.get(k, 0) or 0 for k in
                          ("cache_read_input_tokens", "cache_creation_input_tokens", "input_tokens", "output_tokens"))
            w1h = (u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens", 0) or 0
            calls.append((e.get("timestamp", ""), r + w + i, r, w, o, w1h))
        for c in m.get("content") or []:
            if isinstance(c, dict) and c.get("type") == "tool_use":
                tools[tool_label(c)] += 1
    if not calls:
        return None
    cost = sum(c[2] * READ + (c[3] - c[5]) * WRITE_5M + c[5] * WRITE_1H + c[4] * OUT for c in calls)
    return {"role": role, "start": calls[0][0], "calls": len(calls), "first": calls[0][1],
            "peak": max(c[1] for c in calls), "cost": cost, "out": sum(c[4] for c in calls),
            "cold": sum(1 for c in calls if c[2] == 0 and c[3] > 20000), "tools": tools, "cmds": cmds}


def workflow(days, project):
    import time
    cutoff = time.time() - days * 86400
    roles, projects, flows = collections.defaultdict(list), collections.Counter(), collections.Counter()
    for main in (Path.home() / ".claude/projects").glob("*/*.jsonl"):
        if main.stat().st_mtime < cutoff or project.lower() not in main.parent.name.lower():
            continue
        runs = [summarize(f) for f in [main, *main.with_suffix("").glob("subagents/agent-*.jsonl")]]
        runs = [r for r in runs if r]
        for r in runs:
            roles[r["role"]].append(r)
            projects[main.parent.name.split("-Projects-")[-1]] += r["cost"]
        flow = [r["role"] for r in sorted(runs[1:], key=lambda r: r["start"])]
        if flow:
            flows[" > ".join(flow)] += 1
    total = sum(projects.values()) or 1
    print(f"window {days}d  project filter {project or '(all)'}  input_equiv total {round(total)}")
    print("\nrole | runs | calls/run | first_ctx avg | peak avg | input_equiv | share | cold rewrites | output/run")
    for role, rs in sorted(roles.items(), key=lambda kv: -sum(r["cost"] for r in kv[1])):
        n, c = len(rs), sum(r["cost"] for r in rs)
        print(f"{role} | {n} | {sum(r['calls'] for r in rs) // n} | {sum(r['first'] for r in rs) // n} | "
              f"{sum(r['peak'] for r in rs) // n} | {round(c)} | {round(100 * c / total)}% | "
              f"{sum(r['cold'] for r in rs)} | {sum(r['out'] for r in rs) // n}")
    print("\nby project:", [(k, round(v)) for k, v in projects.most_common(8)])
    print("agent flows per session:", flows.most_common(8))
    for role, rs in roles.items():
        t = sum((r["tools"] for r in rs), collections.Counter())
        print(f"{role} tools:", t.most_common(8))
    print("slash commands:", sum((r["cmds"] for r in roles.get("main", [])), collections.Counter()).most_common(12))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--workflow"]:
        workflow(int(a[1]) if len(a) > 1 else 14, a[2] if len(a) > 2 else "")
    else:
        for p in a or current_session():
            analyze(p)
