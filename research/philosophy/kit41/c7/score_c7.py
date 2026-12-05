"""kit41 C7 scorer (PREREG_kit41_c7): C7 seeds vs their kit40 controls on M (H1, H2), T (no-harm) and kit40 F2/F4 H (descriptive).

usage: score_c7.py SEED_PKG EVAL_M.jsonl EVAL_T.jsonl EVAL_KIT40.jsonl \
           SEED=C7_M,CTRL_M,C7_T,CTRL_T,C7_K40,CTRL_K40 [...]   -> JSON on stdout (reader answers, phil_answers_k40.py format)

H1 (primary): arm 2 (score_k40.arm2, unchanged) on M, per seed exact McNemar paired by item; per seed holds / reverse / no effect
    / not decided (< 10 discordant); over seeds: holds (>= 2 hold, none reverse), seed-dependent (exactly 1, none reverse), does not
    hold (0 hold with >= 2 decided, or any reverse), otherwise not decided.
H2 (secondary, decides nothing beyond the reading table): omissions per original sentence on M (gold atoms of the sentence that are
    not on its line, as a multiset difference; score_c5's definition), d_i = control omissions - C7 omissions per item; exact
    two-sided sign-flip test on sum(d_i) over the items with d_i != 0 (the exact distribution by enumeration of sums); per seed
    holds (sum > 0, p < 0.05, >= 10 nonzero items) / reverse (sum < 0, p < 0.05, >= 10) / no effect / not decided (< 10); the
    same rule over seeds as H1.
No-harm (decides): arm 2 on T, per seed exact McNemar, Holm over the seeds; harm = C7 worse with Holm p < 0.05 in any seed.
Descriptive: on M strict facts_exact, facts_exact_dedup and dup_atoms (dedupe_c7), omissions by facts per sentence; kit40 F2/F4 H
    arm 2 with McNemar. A missing answer is wrong in arm 2, counts every gold atom as omitted, and is counted.
Refusals: exit 2 if clingo cannot be imported; exit 3 if every item of one arm of one set of one seed is a solver error; exit 4 if
a gold holds an atom twice (dedupe_c7.GoldDuplicate). The output has no timings."""
import json
import sys
from collections import Counter
from pathlib import Path

try:
    import clingo  # noqa: F401
except ImportError:
    sys.stderr.write("refused: clingo cannot be imported\n")
    sys.exit(2)

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(HERE.parents[1] / "kit40"))
import dedupe_c7 as D  # noqa: E402
import score_k40 as K  # noqa: E402

S = K.S
MIN_DISCORDANT = 10


def omissions(item, text):
    """[(facts in the sentence, omitted)] per original sentence; the sentence's atoms are those on its own line(s)"""
    own, pred = D.owners(item), {}
    for raw in text.split("Statements:")[0].splitlines():
        m = D.LINE.match(raw)
        if m and int(m.group(1)) in own:
            pred.setdefault(own[int(m.group(1))], Counter()).update(
                f"{a.group(1)}({D.norm(a.group(2))})" for a in S.ATOM.finditer(m.group(2)))
    out = []
    for i, s in enumerate(item["meta"]["sentences"], 1):
        g = Counter(D.norm(f) for f in s["facts"])
        out.append((len(s["facts"]), sum((g - pred.get(i, Counter())).values())))
    return out


def sign_flip(d):
    """exact two-sided sign-flip p for sum(d) over the nonzero integer d"""
    a = [abs(x) for x in d if x]
    dist = {0: 1}
    for x in a:
        nxt = Counter()
        for s, c in dist.items():
            nxt[s + x] += c
            nxt[s - x] += c
        dist = nxt
    t = abs(sum(d))
    return 1.0 if not a else sum(c for s, c in dist.items() if abs(s) >= t) / 2 ** len(a)


def verdict(n_nonzero, better, worse, p):
    if n_nonzero < MIN_DISCORDANT:
        return "not decided"
    return "holds" if better and p < K.ALPHA else ("reverse" if worse and p < K.ALPHA else "no effect")


def overall(vs):
    c = Counter(vs)
    if c["reverse"]:
        return "does not hold"
    if c["holds"] >= 2:
        return "holds"
    if c["holds"] == 1:
        return "seed-dependent"
    return "does not hold" if len(vs) - c["not decided"] >= 2 else "not decided"


def arm(pkg, items, answers, tag, seed):
    recs, err = {}, 0
    for x in items:
        a = answers.get(x["id"])
        right, e, _ = K.arm2(pkg, x["meta"]["gold"], a) if a else (False, False, 0.0)
        err += e
        recs[x["id"]] = {"right": right, "missing": a is None, "text": (a or {}).get("tuned", "")}
    if items and err == len(items):
        sys.stderr.write(f"refused: every item of {tag} of {seed} is a solver error\n")
        sys.exit(3)
    return recs, err


def paired(items, c7, ctrl):
    b = sum(ctrl[x["id"]]["right"] and not c7[x["id"]]["right"] for x in items)
    c = sum(c7[x["id"]]["right"] and not ctrl[x["id"]]["right"] for x in items)
    p = K.mcnemar(b, c)
    return {"n": len(items), "c7_right": sum(c7[x["id"]]["right"] for x in items),
            "control_right": sum(ctrl[x["id"]]["right"] for x in items), "control_only": b, "c7_only": c, "p": p,
            "verdict": verdict(b + c, c > b, b > c, p)}


def reading(items, recs):
    exact = dd = dup = 0
    by_k = {}
    for x in items:
        text = recs[x["id"]]["text"]
        s, e, n = D.dedup(x, text)
        exact, dd, dup = exact + s, dd + e, dup + n
        for k, o in omissions(x, text):
            v = by_k.setdefault(str(k), {"gold_facts": 0, "omitted": 0})
            v["gold_facts"] += k
            v["omitted"] += o
    return {"facts_exact": exact, "facts_exact_dedup": dd, "dup_atoms": dup, "omissions_by_k": dict(sorted(by_k.items()))}


def main():
    pkg = S.K36.load_pkg(sys.argv[1])
    M, T = list(S.load(sys.argv[2])), list(S.load(sys.argv[3]))
    F = [x for x in S.load(sys.argv[4]) if x["meta"]["subset"] == "H" and x["meta"]["family"] in ("F2", "F4")]
    seeds, t_p = {}, []
    try:
        for arg in sys.argv[5:]:
            name, paths = arg.split("=", 1)
            p = paths.split(",")
            ld = [{r["id"]: r for r in S.load(q)} for q in p]
            m7, e1 = arm(pkg, M, ld[0], "M/C7", name)
            mc, e2 = arm(pkg, M, ld[1], "M/control", name)
            t7, e3 = arm(pkg, T, ld[2], "T/C7", name)
            tc, e4 = arm(pkg, T, ld[3], "T/control", name)
            f7, e5 = arm(pkg, F, ld[4], "F2F4/C7", name)
            fc, e6 = arm(pkg, F, ld[5], "F2F4/control", name)
            o7 = [sum(o for _, o in omissions(x, m7[x["id"]]["text"])) for x in M]
            oc = [sum(o for _, o in omissions(x, mc[x["id"]]["text"])) for x in M]
            d = [c - s for c, s in zip(oc, o7)]
            nz, tot = sum(1 for v in d if v), sum(d)
            p2 = sign_flip(d)
            tt = paired(T, t7, tc)
            t_p.append(tt["p"])
            seeds[name] = {
                "H1_M_arm2": paired(M, m7, mc),
                "H2_M_omissions": {"c7_omitted": sum(o7), "control_omitted": sum(oc), "sum_d": tot, "nonzero_items": nz,
                                   "p": p2, "verdict": verdict(nz, tot > 0, tot < 0, p2)},
                "noharm_T_arm2": tt,
                "M_reading": {"c7": reading(M, m7), "control": reading(M, mc)},
                "F2F4_arm2": paired(F, f7, fc),
                "missing": {k: sum(r["missing"] for r in v.values()) for k, v in
                            (("M_c7", m7), ("M_control", mc), ("T_c7", t7), ("T_control", tc), ("F2F4_c7", f7), ("F2F4_control", fc))},
                "solver_errors": {"M_c7": e1, "M_control": e2, "T_c7": e3, "T_control": e4, "F2F4_c7": e5, "F2F4_control": e6},
            }
    except D.GoldDuplicate as e:
        sys.stderr.write(f"refused: {e}\n")
        sys.exit(4)
    for (name, s), ph in zip(seeds.items(), K.holm(t_p)):
        tt = s["noharm_T_arm2"]
        tt["p_holm"] = ph
        tt["harm"] = tt["control_only"] > tt["c7_only"] and ph < K.ALPHA
    out = {"seeds": seeds, "H1": overall([s["H1_M_arm2"]["verdict"] for s in seeds.values()]),
           "H2": overall([s["H2_M_omissions"]["verdict"] for s in seeds.values()]),
           "no_harm": "holds" if not any(s["noharm_T_arm2"]["harm"] for s in seeds.values()) else "harm"}
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
