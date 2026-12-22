"""PREREG_CT_EI_A_AMEND1 disjointness table: sha256-level overlap counts of a target question file against other files, on three
keys per question: the problem text, (facts, goal line), and G + facts. All counts are expected to be 0.
usage: ei_disjoint.py TARGET.jsonl NAME=FILE [...]   (FILE may be .jsonl or .jsonl.gz; rows need "problem" or "prompt")"""
import gzip
import hashlib
import json
import re
import sys


def rows(p):
    op = gzip.open if p.endswith(".gz") else open
    with op(p, "rt", encoding="utf-8") as f:
        return [json.loads(x) for x in f]


def keys(r):
    h = lambda s: hashlib.sha256(s.encode()).hexdigest()  # noqa: E731
    text = r.get("problem") or r.get("prompt") or ""
    out = {("text", h(text))}
    g = re.search(r"Goal: (.*)", text)
    if "facts" in r:
        out.add(("facts+goal", h(json.dumps(r["facts"]) + "|" + (g.group(1) if g else ""))))
    if "G" in r and "facts_prog" in r:
        out.add(("G+facts", h(r["G"] + "\n" + r["facts_prog"])))
    return out


def main():
    target = rows(sys.argv[1])
    tk = [keys(r) for r in target]
    res = {"target": sys.argv[1].rsplit("/", 1)[-1], "items": len(target),
           "target_sha256": hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest(), "against": {}}
    for spec in sys.argv[2:]:
        name, path = spec.split("=", 1)
        other = set().union(*[keys(r) for r in rows(path)])
        c = {"text": 0, "facts+goal": 0, "G+facts": 0}
        for ks in tk:
            for k in ks:
                if k in other:
                    c[k[0]] += 1
        res["against"][name] = {"sha256": hashlib.sha256(open(path, "rb").read()).hexdigest(), "overlap": c}
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
