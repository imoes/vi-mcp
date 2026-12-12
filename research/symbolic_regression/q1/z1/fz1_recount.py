"""Independent recount of fz1_fresh.json from its per-question lines (not from its 'lines' summary)."""
import json
import random
import sys
from collections import Counter
from math import comb

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from audit_draw import em  # noqa: E402

R = json.load(open(sys.argv[1]))
S8 = json.load(open(sys.argv[2]))
qs = R["questions"]
LINES = ["S", "C", "C-rand", "F-ens", "C|none", "C|dropped"]
CHAIN = ("compositional", "inference")


def p1(b, c):
    n = b + c
    return sum(comb(n, k) for k in range(b, n + 1)) / 2 ** n if n else 1.0


# 1. stored right flags agree with a fresh EM on the stored prediction and gold
mism = sum(int(em(q[k][0], q["gold"])) != q[k][1] for q in qs for k in LINES)
right = {k: {q["id"]: q[k][1] for q in qs} for k in LINES}
out = {"n": len(qs), "chain": sum(q["type"] in CHAIN for q in qs), "em_mismatch": mism,
       "types": dict(Counter(q["type"] for q in qs))}
for k in LINES:
    g = sum(right[k][i] and not right["S"][i] for i in right["S"])
    lo = sum(right["S"][i] and not right[k][i] for i in right["S"])
    out[k] = {"right": sum(right[k].values()), "gains": g, "losses": lo, "p": p1(g, lo)}
g = sum(right["C"][i] and not right["C-rand"][i] for i in right["S"])
lo = sum(right["C-rand"][i] and not right["C"][i] for i in right["S"])
out["C_vs_Crand"] = {"gains": g, "losses": lo, "p": p1(g, lo)}

# 2. structure: C = F where trigger else S; non-chain lines all equal S; C-rand picks = seeded sample of size m
trig = {q["id"]: q["trigger"] for q in qs}
chain = sorted(q["id"] for q in qs if q["type"] in CHAIN)
m = sum(trig.values())
out["trigger"] = m
out["C_struct_bad"] = sum(q["C"][0] != (q["F-ens"][0] if q["trigger"] else q["S"][0]) for q in qs)
out["nonchain_differs"] = sum(any(q[k][0] != q["S"][0] for k in LINES) for q in qs if q["type"] not in CHAIN)
pick = set(random.Random("z1-F-2026-12-11:C-rand").sample(chain, m))
out["Crand_struct_bad"] = sum(q["C-rand"][0] != (q["F-ens"][0] if q["id"] in pick else q["S"][0]) for q in qs)
out["trigger_outside_chain"] = sum(q["trigger"] for q in qs if q["type"] not in CHAIN)
out["repl_right_share"] = sum(right["C"][i] for i in chain if trig[i]) / max(1, m)
out["by_type"] = {ty: {k: sum(q[k][1] for q in qs if q["type"] == ty) for k in LINES} for ty in sorted(out["types"])}

# 3. non-chain S equals S8's S1 answer
s1 = {q["id"]: q["S1"] for q in S8["questions"]}
out["nonchain_S_ne_S1"] = sum(q["S"][0] != s1[q["id"]][0] for q in qs if q["type"] not in CHAIN)
out["s8_reads"] = S8.get("reads")

# 4. decision per prereg §5
c_s = out["C"]["right"] - out["S"]["right"]
shares = dict(R["read_shares"])
complete = min(shares.values()) >= 0.95
out["read_shares_min"] = min(shares.values())
out["outcome"] = ("UNDETERMINED" if not complete else "FALSIFIED" if c_s <= 5 else
                  "INCONCLUSIVE" if out["C"]["p"] >= 0.05 else "PASS")
out["trigger_not_shown"] = out["C"]["right"] - out["C-rand"]["right"] <= 5
out["goal_by"] = [k for k in ("S", "C") if out[k]["right"] >= 640]
# 5. compare with the script's own summary
out["summary_agrees"] = all(R["lines"][k]["right"] == out[k]["right"] and R["lines"][k]["gains"] == out[k]["gains"]
                            and R["lines"][k]["losses"] == out[k]["losses"] for k in LINES) and \
    R["outcome"] == out["outcome"] and R["by_type"] == out["by_type"]
out["script_counts"] = R["counts"]
print(json.dumps(out, indent=1))
