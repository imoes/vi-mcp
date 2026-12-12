"""Z1 plan B through the pipeline: the tables of PLAN_Z1_askpipe.md. usage: ask_pipeline_score.py SAFE_WRONG.txt DEV.json OUT1.json [OUT2.json ...]"""
import collections
import json
import sys

n = lambda s: " ".join(s.split())  # noqa: E731
bad = {n(x) for x in open(sys.argv[1]) if x.strip()}
noisy = {q["_id"] for q in json.load(open(sys.argv[2])) if n(q["question"]) in bad}
sets = [json.load(open(p)) for p in sys.argv[3:]]


def table(qs, title):
    print(f"\n{title}: {len(qs)} questions")
    out = {}
    for c in ("L", "S", "A", "L+b", "A+b"):
        r = sum(q[c][1] for q in qs); w = sum(not q[c][1] and bool(q[c][0]) for q in qs)
        g = sum(q[c][1] and not q["L"][1] for q in qs); lo = sum(q["L"][1] and not q[c][1] for q in qs)
        out[c] = (g, lo)
        print(f"  {c:4} right {r} ({100 * r / len(qs):.2f} %), wrong {w}, no answer {len(qs) - r - w}; gained {g}, lost {lo} (to a wrong answer {sum(q['L'][1] and not q[c][1] and bool(q[c][0]) for q in qs)})")
    return out


allq = [q for s in sets for q in s["questions"]]
for s in sets:
    table(s["questions"], s["set"])
    print("  ", json.dumps(s["conf"]))
g, lo = table(allq, "ALL")["A"]
for t in sorted({q["type"] for q in allq}):
    table([q for q in allq if q["type"] == t], t)
table([q for q in allq if q["id"] not in noisy], "ALL without SAFE's noisy questions")
base = sum(q["L"][1] for q in allq)
est = base + 1.25 * g - 0.5 * lo
print(f"\nestimate for a trained reader: {base} + 1.25 x {g} - 0.5 x {lo} = {est:.1f} of {len(allq)} = {100 * est / len(allq):.2f} %",
      "-> PROPOSE" if est >= 0.80 * len(allq) else "-> ADVISE AGAINST" if est < 0.77 * len(allq) else "-> MIDDLE")
for q in allq:
    if q["A"][1] != q["L"][1]:
        print("GAIN" if q["A"][1] else "LOSS", q["type"], "| gold", q["gold"], "| L", repr(q["L"][0]), "| S", repr(q["S"][0]), "| A", repr(q["A"][0]))
