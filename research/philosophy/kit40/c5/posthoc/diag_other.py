"""descriptive: for split F1/F3 items that are not 'dup-only', compare with the same item's unsplit kit40 reader answer"""
import sys
from collections import Counter
sys.path.insert(0, sys.argv[1] + "/research/philosophy/kit40")
import score_k40 as K
S = K.S
base = list(S.load(sys.argv[2])); c5 = list(S.load(sys.argv[3]))
for name in sys.argv[6:]:
    a5 = {r["id"]: r for r in S.load(f"{sys.argv[4]}/answers_c5_reader_{name}.jsonl")}
    a40 = {r["id"]: r for r in S.load(f"{sys.argv[5]}/answers_reader_{name}.jsonl")}
    tally = Counter()
    for it in c5:
        x = next(b for b in base if b["meta"]["facts"] == it["meta"]["facts"] and b["meta"]["family"] == it["meta"]["family"])
        if x["meta"]["family"] not in ("F1", "F3"):
            continue
        w = Counter(S.gold_atoms(x["meta"]["facts"]))
        g5 = Counter(S.atoms_of(a5[it["id"]].get("tuned", "")))
        g40 = Counter(S.atoms_of(a40[x["id"]].get("tuned", "")))
        if g5 == w or (not (w - g5) and set(g5) <= set(w)):
            continue
        dedup5 = set(g5) == set(w)
        tally[(x["meta"]["family"], "unsplit exact" if g40 == w else "unsplit also wrong", "split set==gold" if dedup5 else "split set!=gold",
               "split set==unsplit set" if set(g5) == set(g40) else "split set differs from unsplit")] += 1
    print(name, dict(tally))
