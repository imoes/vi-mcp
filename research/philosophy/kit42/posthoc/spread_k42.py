"""kit42, post hoc, descriptive, decides nothing: how far apart are runs of the SAME recipe, on the measures C11 draft 8 decides with?

usage: spread_k42.py KIT42_DATA C8_ANSWERS_DIR KIT40_SCORES_DIR      -> JSON on stdout, no timings
Two groups of same-recipe runs: "kit35" (run35, run35s43, s44, s45, s46, and r2s44 = s44 trained again) and "R" (k42s44, k42s45,
k42s46, and k42r2s44 = k42s44 trained again). Every pair inside a group has the same recipe, so a significant difference in it is a
difference between runs, not between recipes.
  fe_X   facts_exact on set X (score_k37): T, V, VT (V and T), L and H (kit40), N. Pair test: exact McNemar, labels as score_kit42.
         N: totals and discordant counts only; no sentence of N is read out or classified.
  pos_X  misread positive line/source sentences on T and VT. Pair test: exact two-sided sign-flip, clustered by item.
Per group and measure: each run's number, mean and sample SD; and per pair the counts, p and whether p < 0.05.
"three_seed_null": all ways to split six kit35 runs into three "treatment" and three "control" runs paired by position (720), scored
with C7's three-seed rule (facts_exact) and with draft 8's harm rule (Holm over three, a significant loss in any seed).
run35 and run35s43 were trained on RTX 3070s, all other runs on the RTX 3060 (PREREG_kit35_S43), so "same_gpu_false_harm" repeats the
harm tests on the 3060's four kit35 runs alone: of the 12 ordered pairs, how many would call the first run harmful in one seed (Holm's
first step, p < 0.05 / 3), on kit40 L, on T's positive sentences, and on either.
"wordings": on T, per masked negative wording, how many sentences two same-seed runs read right (counts per wording, sorted)."""
import json
import statistics
import sys
from collections import Counter
from itertools import combinations, permutations
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / "kit41" / "c8" / "posthoc"))
import score_kit42 as Q  # noqa: E402
import diag_c8_wordings as W  # noqa: E402

S, P = Q.S, W.P
D, C8, K40 = (Path(a) for a in sys.argv[1:4])
ITEMS = HERE.parents[1] / "kit41" / "items"
NEW, PRE = (D / "score/in/results" / n for n in ("kit42-reader-3060", "kit42-pre-3060"))
EV = {"T": list(S.load(ITEMS / "eval_c8_T.jsonl")), "V": list(S.load(ITEMS / "eval_c8_V.jsonl")),
      "N": list(S.load(D / "task/kit42/eval_kit42_N.jsonl"))}
k40 = list(S.load(D / "task/kit42/eval_kit40.jsonl"))
EV["L"], EV["H"] = ([x for x in k40 if x["meta"]["subset"] == s] for s in "LH")
GROUPS = {"kit35": ["run35", "run35s43", "s44", "s45", "s46", "r2s44"], "R": ["k42s44", "k42r2s44", "k42s45", "k42s46"]}


def path(run, s):
    kit40 = s in "LH"
    if run.startswith("k42"):
        return NEW / f"answers_{'kit40' if kit40 else s}_{run}.jsonl" if s != "V" else None
    if run == "r2s44":
        return PRE / f"answers_{'kit40' if kit40 else s}_{run}.jsonl" if s != "V" else None
    if kit40:
        return K40 / f"answers_reader_{run}.jsonl"
    if s == "N":
        return PRE / f"answers_N_{run}.jsonl" if run in ("s44", "s45", "s46") else None
    return C8 / f"answers_c8_{s}_{run}.jsonl"


def polar(row):
    (g,) = row["gold"].elements()
    pp = W.pred_pol(g)
    return pp.split(":")[1] if ":" in pp else None


fe, pos, neg_by = {}, {}, {}
for run in GROUPS["kit35"] + GROUPS["R"]:
    for s in EV:
        p = path(run, s)
        if p is None:
            continue
        ans = {r["id"]: r for r in S.load(p)}
        assert all(x["id"] in ans for x in EV[s]), (run, s)
        fe[run, s] = {x["id"]: S.atoms_of(ans[x["id"]].get("tuned", "")) == S.gold_atoms(x["meta"]["facts"]) for x in EV[s]}
        if s in "VT":
            pos[run, s], c = {}, Counter()
            for x in EV[s]:
                rows, _ = P.sentence_rows(x, ans[x["id"]].get("tuned", ""))
                pos[run, s][x["id"]] = sum(polar(r) == "pos" and r["pred"] != r["gold"] for r in rows)
                for r in rows:
                    if polar(r) == "neg":
                        c[W.tpl(r["text"])] += r["pred"] == r["gold"]
            neg_by[run, s] = c
for d in (fe, pos):
    for run in GROUPS["kit35"]:
        if (run, "V") in d:
            d[run, "VT"] = d[run, "V"] | d[run, "T"]


def flip(diffs):
    """exact two-sided sign-flip test of the sum of integer differences"""
    diffs = [abs(x) for x in diffs if x], sum(diffs)
    dist = {0: 1}
    for x in diffs[0]:
        nxt = Counter()
        for k, v in dist.items():
            nxt[k + x] += v
            nxt[k - x] += v
        dist = nxt
    return sum(v for k, v in dist.items() if abs(k) >= abs(diffs[1])) / 2 ** len(diffs[0])


def pair(kind, a, b, s):
    """(better, worse, p) of run a against run b"""
    if kind == "fe":
        x, y = fe[a, s], fe[b, s]
        u, v = sum(x[i] and not y[i] for i in x), sum(y[i] and not x[i] for i in x)
        return u, v, Q.K.mcnemar(u, v)
    x, y = pos[a, s], pos[b, s]
    d = [y[i] - x[i] for i in x]
    return sum(max(v, 0) for v in d), sum(max(-v, 0) for v in d), flip(d)


out = {"groups": {}, "three_seed_null": {}, "wordings": {}}
for g, runs in GROUPS.items():
    for kind, sets in (("fe", ("T", "V", "VT", "L", "H", "N")), ("pos", ("T", "VT"))):
        for s in sets:
            have = [r for r in runs if (r, s) in (fe if kind == "fe" else pos)]
            if len(have) < 2:
                continue
            tot = {r: sum((fe if kind == "fe" else pos)[r, s].values()) for r in have}
            prs = {f"{a} vs {b}": pair(kind, a, b, s) for a, b in combinations(have, 2)}
            out["groups"][f"{g} {kind}_{s}"] = {
                "runs": tot, "mean": round(statistics.mean(tot.values()), 1), "sd": round(statistics.stdev(tot.values()), 1),
                "pairs": len(prs), "pairs_p_below_0.05": sum(p < .05 for *_, p in prs.values()),
                "detail": {k: f"{u}:{v} p={p:.2g}" for k, (u, v, p) in prs.items()}}


def harm(ps):
    adj = S.holm({str(i): p for i, (_, _, p) in enumerate(ps)})
    return any(v > u and adj[str(i)] < .05 for i, (u, v, _) in enumerate(ps))


for s in ("T", "L"):
    lab, hm = Counter(), 0
    cache = {(a, b): pair("fe", a, b, s) for a, b in permutations(GROUPS["kit35"], 2)}
    for q in permutations(GROUPS["kit35"], 6):
        ps = [cache[q[i], q[i + 3]] for i in range(3)]
        lab[Q.over_seeds([Q.label(*x) for x in ps])] += 1
        hm += harm(ps)
    out["three_seed_null"][f"fe_{s}"] = {"assignments": sum(lab.values()), "labels": dict(lab), "harm_by_draft8_rule": hm}
cache = {(a, b): pair("pos", a, b, "T") for a, b in permutations(GROUPS["kit35"], 2)}
hp = hl = both = 0
L = {(a, b): pair("fe", a, b, "L") for a, b in permutations(GROUPS["kit35"], 2)}
for q in permutations(GROUPS["kit35"], 6):
    h1, h2 = harm([cache[q[i], q[i + 3]] for i in range(3)]), harm([L[q[i], q[i + 3]] for i in range(3)])
    hp, hl, both = hp + h1, hl + h2, both + (h1 or h2)
out["three_seed_null"]["harm, positive sentences on T only"] = hp
out["three_seed_null"]["harm, either test (kit40 L, positive on T)"] = both
gpu = [(a, b) for a, b in permutations(("s44", "s45", "s46", "r2s44"), 2)]
bad = {k: {q for q in gpu if d[q][1] > d[q][0] and d[q][2] < .05 / 3} for k, d in (("kit40 L", L), ("positive on T", cache))}
out["same_gpu_false_harm"] = {"ordered_pairs": len(gpu), **{k: len(v) for k, v in bad.items()}, "either": len(set().union(*bad.values()))}
n_of = Counter(W.tpl(r["text"]) for x in EV["T"] for r in P.sentence_rows(x, "")[0] if polar(r) == "neg")
for a, b in (("k42s44", "k42r2s44"), ("s44", "r2s44")):
    out["wordings"][f"{a} / {b}, right of n per negative wording on T"] = sorted(
        ([neg_by[a, "T"][t], neg_by[b, "T"][t], n] for t, n in n_of.items()), key=lambda z: -abs(z[0] - z[1]))
print(json.dumps(out, indent=1))
