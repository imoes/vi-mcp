"""PREREG_CT_EI_DRAFT P7 stage A: is a listed CT S1A G checkpoint the scored one? Shown by reproduction (no weight sha was recorded
at scoring time). Compares a re-run of s1a_eval.py (same command as the scored job: --arm G, default sets testI, testD5, testD7,
3 rounds) with the published G_sN.eval.json(.gz):
- every set's "solved" dict (all conditions) and "budget_hits" must be EQUAL (no margin);
- the per-item first-try program text ("gen") must be equal for at least 99 % of the items over all sets (margin for GPU
  non-determinism, fixed in PREREG_CT_EI_DRAFT §7 P7).
usage: ei_p7_check.py REPRODUCED.eval.json PUBLISHED.eval.json[.gz] -> JSON on stdout; exit 0 = pass, 1 = fail"""
import gzip
import json
import sys

MIN_SAME_GEN = 0.99


def load(p):
    op = gzip.open if p.endswith(".gz") else open
    with op(p, "rt", encoding="utf-8") as f:
        return json.load(f)


def check(rep, pub):
    out = {"sets": {}, "pass": True}
    same = total = 0
    for name, ps in pub["sets"].items():
        rs = rep["sets"].get(name)
        if rs is None:
            out["sets"][name] = {"missing": True}
            out["pass"] = False
            continue
        counts_equal = rs["solved"] == ps["solved"] and rs.get("budget_hits") == ps.get("budget_hits") and rs["n"] == ps["n"]
        g_rep = {r["id"]: r.get("gen") for r in rs["items"]}
        s = sum(1 for r in ps["items"] if g_rep.get(r["id"]) == r.get("gen"))
        same += s
        total += len(ps["items"])
        out["sets"][name] = {"counts_equal": counts_equal, "same_gen": s, "items": len(ps["items"]),
                             "solved_reproduced": rs["solved"], "solved_published": ps["solved"]}
        out["pass"] &= counts_equal
    out["same_gen_share"] = round(same / total, 4) if total else 0.0
    out["pass"] &= total > 0 and same / total >= MIN_SAME_GEN
    return out


def main():
    res = check(load(sys.argv[1]), load(sys.argv[2]))
    print(json.dumps(res, indent=1))
    sys.exit(0 if res["pass"] else 1)


if __name__ == "__main__":
    main()
