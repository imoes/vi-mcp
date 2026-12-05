"""List every tool call in a Claude Code transcript (and subagent transcripts) that writes a target file: Write/Edit/MultiEdit by
file_path, and Bash commands naming the file. Prints one line per event: timestamp, uuid, tool, path, size; nothing of the content."""
import json, sys, re, glob, os
targets = re.compile(sys.argv[1])
files = [sys.argv[2]] + sorted(glob.glob(os.path.join(sys.argv[3], "**", "*.jsonl"), recursive=True))
for fn in files:
    with open(fn, encoding="utf-8", errors="replace") as fh:
        for ln, line in enumerate(fh):
            if "tool_use" not in line or not targets.search(line):
                continue
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            msg = d.get("message") or {}
            for c in msg.get("content") or []:
                if not isinstance(c, dict) or c.get("type") != "tool_use":
                    continue
                inp, name = c.get("input") or {}, c.get("name")
                path = inp.get("file_path") or inp.get("notebook_path") or ""
                if name in ("Write", "Edit", "MultiEdit") and targets.search(path):
                    size = len(inp.get("content") or "") if name == "Write" else len(json.dumps(inp.get("edits") or [inp.get("old_string"), inp.get("new_string")]))
                    print(d.get("timestamp"), c.get("id"), name, path, size, os.path.basename(fn), ln)
                elif name == "Bash" and targets.search(inp.get("command", "")):
                    cmd = inp.get("command", "")
                    kind = "heredoc" if "<<" in cmd else ("cp/mv" if re.search(r"\b(cp|mv|cat >|tee)\b", cmd) else "other")
                    print(d.get("timestamp"), c.get("id"), "Bash", kind, len(cmd), os.path.basename(fn), ln)
