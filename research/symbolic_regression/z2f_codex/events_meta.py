"""Read a Codex `exec --json` event log and print ONLY whitelisted metadata, never message text, commands or file contents.

usage: events_meta.py EVENTS.jsonl [--dry]

Prints one JSON object:
  lines, event_types (type -> count), models (every distinct value of a key named "model" anywhere in an event),
  usage (summed integer fields of every "usage" object), errors (count of events whose type contains "error"),
  mcp_events (count of events whose type contains "mcp"),
  isolation flags (count of lines containing each of: "AGENTS.md", "hooks.json", "mcp_servers", "vi_recall", "vi-mcp").
With --dry it also prints the final agent message text, because the dry prompt carries no task content.
"""
import json
import sys
from collections import Counter

FLAGS = ("AGENTS.md", "hooks.json", "mcp_servers", "vi_recall", "vi-mcp")


def walk(o, key):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == key:
                yield v
            yield from walk(v, key)
    elif isinstance(o, list):
        for v in o:
            yield from walk(v, key)


def main(path, dry=False):
    types, models, usage, flags = Counter(), set(), Counter(), Counter()
    n, last_msg = 0, None
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            n += 1
            for fl in FLAGS:
                if fl in line:
                    flags[fl] += 1
            try:
                ev = json.loads(line)
            except ValueError:
                types["<not json>"] += 1
                continue
            t = str(ev.get("type", "<none>"))
            types[t] += 1
            for m in walk(ev, "model"):
                if isinstance(m, str):
                    models.add(m)
            for u in walk(ev, "usage"):
                if isinstance(u, dict):
                    for k, v in u.items():
                        if isinstance(v, int):
                            usage[k] += v
            if dry:
                for txt in walk(ev, "text"):
                    if isinstance(txt, str):
                        last_msg = txt
    out = {"lines": n, "event_types": dict(types), "models": sorted(models), "usage": dict(usage),
           "errors": sum(c for t, c in types.items() if "error" in t), "mcp_events": sum(c for t, c in types.items() if "mcp" in t),
           "isolation_flags": {fl: flags[fl] for fl in FLAGS}}
    if dry:
        out["dry_last_text"] = last_msg
    print(json.dumps(out, sort_keys=True))


if __name__ == "__main__":
    main(sys.argv[1], "--dry" in sys.argv[2:])
