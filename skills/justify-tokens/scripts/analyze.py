import collections
import json
import sys
from pathlib import Path

READ, WRITE, OUT = 0.1, 1.25, 5.0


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
                calls.append((e.get("timestamp", "")[:19], r + w + i, r, w, o))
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
    base = real[0][1]
    print(f"\n== {Path(path).name}  {meta.get('agentType', 'main')}  {meta.get('description', '')}")
    print(f"model {sorted(filter(None, models))}  calls {len(real)}  first_ctx {base}  peak_ctx {max(c[1] for c in real)}")
    print(f"cache_read {reads}  cache_write {writes}  output {out}  input_equiv {round(reads*READ + writes*WRITE + out*OUT)}")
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


if __name__ == "__main__":
    for p in sys.argv[1:]:
        analyze(p)
