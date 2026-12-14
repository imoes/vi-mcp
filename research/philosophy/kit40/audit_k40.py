"""Kit 40 procedure tools (PREREG_kit40 "independent sampler" step 3 and "blind check"); written after the freeze, before any item
exists, and hashed in PREREG_kit40_ITEMS.md.

usage:
  audit_k40.py transcript AGENT.jsonl ALLOWED_DIR
      every tool call of an agent transcript (Claude Code JSONL): the tool, and each path or command it names. Reports the calls
      that name a path outside ALLOWED_DIR (Read/Write/Edit/Glob/Grep paths, and absolute paths inside Bash commands), the
      calls of tools other than file and shell tools, and the hook-injected context the agent received ("VI memory" hint lines
      and other system additions), which could carry project knowledge it was not meant to see. JSON on stdout.
  audit_k40.py code DIR
      the imports and absolute paths in DIR/*.py: anything other than the Python standard library, and any path outside DIR.
  audit_k40.py blind CHECKER.json BLIND_SAMPLE.jsonl
      CHECKER.json is {item_id: [[facts of sentence 1], [facts of sentence 2], ...]} in the spec's notation. Per item and sentence,
      the checker's set is compared with the sampler's claimed set. Lists every difference; it never decides who is right."""
import json
import re
import sys
from pathlib import Path

FILE_TOOLS = {"Read", "Write", "Edit", "Glob", "Grep", "NotebookEdit"}
ABS = re.compile(r"(?<![\w.])(/[A-Za-z0-9_.\-/]+)")


def transcript(path, allowed):
    allowed = str(Path(allowed).resolve())
    calls, outside, other_tools, injected = [], [], [], []
    for line in open(path, encoding="utf-8"):
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        msg = d.get("message") or {}
        content = msg.get("content") if isinstance(msg.get("content"), list) else []
        for c in content:
            if c.get("type") == "tool_use":
                name, inp = c.get("name"), c.get("input") or {}
                names = [v for k, v in inp.items() if k in ("file_path", "path", "notebook_path") and isinstance(v, str)]
                if name == "Bash":
                    names += ABS.findall(inp.get("command", ""))
                calls.append({"tool": name, "names": names})
                for p in names:
                    rp = str(Path(p).resolve()) if p.startswith("/") else None
                    if rp and not (rp == allowed or rp.startswith(allowed + "/")) and not rp.startswith(("/usr/bin/python", "/dev/null")):
                        outside.append({"tool": name, "path": p})
                if name not in FILE_TOOLS | {"Bash"}:
                    other_tools.append(name)
            if c.get("type") == "tool_result":
                text = json.dumps(c.get("content"))
                if "VI memory" in text or "system-reminder" in text:
                    injected.append(text[:300])
        if d.get("type") in ("attachment", "system") or "hookAdditionalContext" in line or "additional context" in line:
            if "VI memory" in line:
                injected.append(line[:300])
    print(json.dumps({"tool_calls": len(calls), "by_tool": {t: sum(c["tool"] == t for c in calls) for t in sorted({c["tool"] for c in calls})},
                      "outside_allowed_dir": outside, "other_tools": other_tools, "injected_context_count": len(injected),
                      "injected_context_samples": injected[:10]}, indent=1))


def code(d):
    d = Path(d).resolve()
    std = set(sys.stdlib_module_names)
    out = {"non_stdlib_imports": [], "paths_outside": []}
    for p in sorted(d.glob("*.py")):
        t = p.read_text(encoding="utf-8")
        for m in re.finditer(r"^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w., ]+))", t, re.M):
            for mod in (m.group(1) or m.group(2)).split(","):
                top = mod.strip().split(".")[0].split(" ")[0]
                if top and top not in std:
                    out["non_stdlib_imports"].append(f"{p.name}: {top}")
        for q in ABS.findall(t):
            if not str(Path(q)).startswith(str(d)) and len(q) > 1:
                out["paths_outside"].append(f"{p.name}: {q}")
    print(json.dumps(out, indent=1))


def blind(checker, sample):
    got = json.load(open(checker, encoding="utf-8"))
    diffs, n_items, n_sent = [], 0, 0
    for line in open(sample, encoding="utf-8"):
        x = json.loads(line)
        n_items += 1
        claim = [sorted(re.sub(r"\s", "", f) for f in s) for s in x["claimed_per_sentence"]]
        read = [sorted(re.sub(r"\s", "", f) for f in s) for s in got.get(x["id"], [])]
        if len(read) != len(claim):
            diffs.append({"id": x["id"], "sentence": None, "claimed": len(claim), "read": len(read), "note": "sentence count differs"})
            continue
        for k, (c, r) in enumerate(zip(claim, read), 1):
            n_sent += 1
            if c != r:
                diffs.append({"id": x["id"], "sentence": k, "claimed": c, "read": r})
    print(json.dumps({"items": n_items, "sentences_compared": n_sent, "differences": diffs}, indent=1))


if __name__ == "__main__":
    {"transcript": lambda a: transcript(*a), "code": lambda a: code(*a), "blind": lambda a: blind(*a)}[sys.argv[1]](sys.argv[2:])
