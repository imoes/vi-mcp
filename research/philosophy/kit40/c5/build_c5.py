"""kit40 C5 builder (PREREG_kit40_c5): the H items with every situation sentence split mechanically into clauses.

usage: build_c5.py EVAL_KIT40.jsonl OUT_EVAL_C5.jsonl   -> summary JSON on stdout

Splitter (no understanding): a sentence is split at "; " and at ", and ". Each piece is trimmed, its first letter upper-cased and
a final "." added if it has none. A topic header ("On statement s1:") stays on the first piece. The situation is renumbered
[1]..[n'] over the pieces; the system text, the question line and the gold are unchanged.
Only items whose prompt changes are written (id kit40c5:H:N, meta.orig_id = the kit40 id); every other H item is answered by its
stored kit40 reader answer, and the summary counts them."""
import json
import re
import sys
from collections import Counter

SEP = re.compile(r"; |, and ")
LINE = re.compile(r"^\[(\d+)\] (.*)$")


def split(text):
    out = []
    for p in SEP.split(text):
        p = p.strip()
        if not p:
            continue
        p = p[0].upper() + p[1:]
        out.append(p if p.endswith(".") else p + ".")
    return out


def main():
    src, dst = sys.argv[1], sys.argv[2]
    summary = Counter()
    by_family = Counter()
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        for line in open(src, encoding="utf-8"):
            x = json.loads(line)
            m = x["meta"]
            if m["subset"] != "H":
                continue
            pieces = [{"text": p, "orig": i} for i, s in enumerate(m["sentences"], 1) for p in split(s["text"])]
            if len(pieces) == len(m["sentences"]):
                summary["unchanged_items"] += 1
                by_family[f"{m['family']}:unchanged"] += 1
                continue
            summary["changed_items"] += 1
            by_family[f"{m['family']}:changed"] += 1
            summary["pieces_from_split_sentences"] += sum(1 for p in pieces) - len(m["sentences"])
            msgs = json.loads(json.dumps(x["messages"]))
            user = msgs[-1]
            assert user["role"] == "user"
            lines = user["content"].split("\n")
            idx = [k for k, ln in enumerate(lines) if LINE.match(ln)]
            old = [LINE.match(lines[k]).group(2) for k in idx]
            assert old == [s["text"] for s in m["sentences"]], x["id"]
            assert idx == list(range(idx[0], idx[0] + len(idx))), x["id"]
            new = [f"[{j}] {p['text']}" for j, p in enumerate(pieces, 1)]
            user["content"] = "\n".join(lines[:idx[0]] + new + lines[idx[-1] + 1:])
            meta = dict(m, orig_id=x["id"], pieces=pieces)
            f.write(json.dumps({"id": x["id"].replace("kit40:", "kit40c5:"), "set": "kit40c5_H", "messages": msgs, "meta": meta},
                               ensure_ascii=False) + "\n")
    summary.update(by_family)
    print(json.dumps(dict(sorted(summary.items())), indent=1))


if __name__ == "__main__":
    main()
