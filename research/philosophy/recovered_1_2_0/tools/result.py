"""Write the tool_result text of a tool_use id from a transcript to OUT. usage: result.py TRANSCRIPT ID OUT"""
import json, sys
tr, tid, out = sys.argv[1:4]
with open(tr, encoding="utf-8", errors="replace") as fh:
    for line in fh:
        if tid not in line or "tool_result" not in line:
            continue
        d = json.loads(line)
        for c in (d.get("message") or {}).get("content") or []:
            if isinstance(c, dict) and c.get("type") == "tool_result" and c.get("tool_use_id") == tid:
                body = c.get("content")
                text = body if isinstance(body, str) else "".join(x.get("text", "") for x in body if isinstance(x, dict))
                open(out, "w", encoding="utf-8", newline="").write(text)
                print("ok", len(text), d.get("timestamp"))
                sys.exit(0)
print("not found")
