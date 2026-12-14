"""kit40 post-hoc, BEYOND PREREG_kit40_posthoc (written after its run 1 was read; descriptive, decides nothing).

usage: posthoc_k40_extra.py EVAL_KIT40.jsonl NAME=FULL_ANSWERS.jsonl [...]   -> JSON on stdout

X1  stray atoms (on block lines whose index has no sentence) per item, for the F2 and F4 items: how many items carry them, the
    largest count in one item, and those items' tuned_finish. Question: are C2's large block inventions in run35s43 and s45 a few
    runaway items or a spread?
X2  direction of the C3 'substituted' polarity errors on L (argument position 1 of line/source): gold polarity -> read polarity,
    per sentence template. Question: does a seed flip 'opposes' to pos, or flip both ways?"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import posthoc_k40 as P  # noqa: E402  (frozen analysis: sentence_rows, classify, template)

S = P.S


def x1(items, full, family):
    per = []
    for x in items:
        if x["meta"]["family"] != family:
            continue
        a = full.get(x["id"], {})
        _, stray = P.sentence_rows(x, a.get("tuned", ""))
        n = sum(stray.values())
        if n:
            per.append((n, x["id"], a.get("tuned_finish")))
    per.sort(key=lambda t: (-t[0], t[1]))
    return {"items_with_stray": len(per), "stray_total": sum(n for n, _, _ in per),
            "top": [{"id": i, "stray": n, "finish": f} for n, i, f in per[:5]],
            "finish_of_items_with_stray": dict(sorted(Counter(str(f) for _, _, f in per).items()))}


def x2(items, full):
    out = Counter()
    for x in items:
        if x["meta"]["subset"] != "L":
            continue
        rows, _ = P.sentence_rows(x, full.get(x["id"], {}).get("tuned", ""))
        for row in rows:
            cls, pos = P.classify(row)
            if cls == "substituted" and pos == [1]:
                (g,) = list(row["gold"].elements())
                (p,) = list(row["pred"].elements())
                gp, pp = g[g.index("(") + 1:-1].split(",")[1], p[p.index("(") + 1:-1].split(",")[1]
                out[f"{gp}->{pp} | {P.template(row['text'])}"] += 1
    return dict(sorted(out.items()))


def main():
    items = S.load(sys.argv[1])
    res = {}
    for arg in sys.argv[2:]:
        name, fp = arg.split("=", 1)
        full = {r["id"]: r for r in S.load(fp)}
        res[name] = {"X1_F2": x1(items, full, "F2"), "X1_F4": x1(items, full, "F4"), "X2": x2(items, full)}
    print(json.dumps(res, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
