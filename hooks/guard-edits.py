import json
import re
import sys
from pathlib import Path

SUPPRESSIONS = re.compile(
    r"eslint-disable|@ts-ignore|@ts-nocheck|@ts-expect-error|swiftlint:disable|swiftformat:disable"
    r"|#\s*noqa|#\s*type:\s*ignore|deno-lint-ignore|gitleaks:allow|NOLINT|@SuppressWarnings|#\[allow\("
)
SETUP = Path(__file__).resolve().parents[1]
SETUP_GUARDRAILS = ("hooks/", "settings.json", "install.sh")
PROSE = {".md", ".markdown", ".txt", ".rst"}


def decide(decision, reason):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": decision, "permissionDecisionReason": reason}}))
    sys.exit(0)


def repo_root(p):
    return next((d for d in [p, *p.parents] if (d / ".git").exists()), None)


def has_own_guards(root):
    s = root / ".claude" / "settings.json"
    return s.is_file() and "PreToolUse" in s.read_text(errors="ignore")


event = json.load(sys.stdin)
tool = event.get("tool_name", "")
inp = event.get("tool_input") or {}
path = inp.get("file_path") or inp.get("notebook_path") or ""
if not path:
    sys.exit(0)
real = Path(path).expanduser().resolve()
root = repo_root(real)

if root and root != SETUP and has_own_guards(root):
    sys.exit(0)

if tool == "Write":
    pairs = [(real.read_text(errors="ignore") if real.is_file() else "", inp.get("content", ""))]
elif tool == "MultiEdit":
    pairs = [(e.get("old_string", ""), e.get("new_string", "")) for e in inp.get("edits") or []]
elif tool == "NotebookEdit":
    pairs = [("", inp.get("new_source", ""))]
else:
    pairs = [(inp.get("old_string", ""), inp.get("new_string", ""))]

if real.suffix.lower() not in PROSE:
    added = sum(len(SUPPRESSIONS.findall(new)) - len(SUPPRESSIONS.findall(old)) for old, new in pairs)
    if added > 0:
        decide("deny", "Blocked: this edit adds a lint/type suppression comment. Fix the code instead, or report the failure.")

if root == SETUP and str(real.relative_to(SETUP)).startswith(SETUP_GUARDRAILS):
    decide("ask", f"{real.relative_to(SETUP)} is a claude-setup guardrail (hooks, settings or installer) and loads in every project.")
