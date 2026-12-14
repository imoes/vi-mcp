"""Print the input of tool calls by id from a transcript (and subagent dir): for Write the file content to OUT_DIR/<name>, for Bash the
command to stdout. usage: extract.py TRANSCRIPT SUBAGENT_DIR OUT_DIR ID [ID ...]"""
import json, sys, glob, os
tr, sub, out, ids = sys.argv[1], sys.argv[2], sys.argv[3], set(sys.argv[4:])
files = [tr] + sorted(glob.glob(os.path.join(sub, "**", "*.jsonl"), recursive=True))
seen = set()
for fn in files:
    with open(fn, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if not any(i in line for i in ids):
                continue
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            for c in (d.get("message") or {}).get("content") or []:
                if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("id") in ids and c["id"] not in seen:
                    seen.add(c["id"])
                    inp = c["input"]
                    if c["name"] == "Write":
                        p = os.path.join(out, os.path.basename(inp["file_path"]))
                        open(p, "w", encoding="utf-8", newline="").write(inp["content"])
                        print(f"== {c['id']} Write -> {p} ({len(inp['content'])} chars)")
                    else:
                        q = os.path.join(out, c["id"] + ".cmd"); open(q, "w", encoding="utf-8", newline="").write(inp.get("command", json.dumps(inp))); print(f"== {c['id']} {c['name']} ({d.get('timestamp')}) -> {q}")
print("found", len(seen), "of", len(ids))
