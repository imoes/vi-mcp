"""Z18 A1 trials of V1-V3 on ProverQA-hard (Z18A_DEV_PROTOCOL.md, 95020daf). In-sample, development only. Counts and ids only.

usage: z18a_trials.py DATA_DIR ARM SEED
"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_fol as F          # noqa: E402
import z18a_norm as N        # noqa: E402
import z18c_breaks as B      # noqa: E402

GATE_NET, ORDER = 10, ("V1", "V2", "V3")


def decide(nodes):
    try:
        return F.decide_ast(nodes[:-1], nodes[-1])
    except F.Failure as e:
        return "fail:" + e.cls


def main(argv):
    data, arm, seed = Path(argv[0]), argv[1], int(argv[2])
    items, gold = B.load_items(data, "proverh")
    fol = B.load_fol(data, arm, seed)
    recs = B.gold_records(data, "proverh")
    prep = []
    for it in items:
        rows = [fol[s] for s in it["sentences"] + [it["statement"]]]
        lines = [r["raw"] for r in rows]
        base = F.decide(lines[:-1], lines[-1]) if not any(r["end"] == "runaway" for r in rows) else {"label": None}
        try:
            rn = None if any(r["end"] == "runaway" for r in rows) else [F.canonical(F.parse(x)) for x in lines]
        except F.Failure:
            rn = None
        pairs, stmt = recs[it["id"]]
        glines, _ = B.gold_lines(it, pairs, stmt)
        gn = [B.parse_gold(x, "proverh") if isinstance(x, str) else None for x in glines]
        gn = None if any(x is None for x in gn) else gn
        elig = gn is not None and decide(gn) == gold[it["id"]]
        prep.append((it["id"], gold[it["id"]], base["label"], rn, gn, elig))
    assert sum(p[2] == p[1] for p in prep) == 156, "baseline must reproduce the frozen scorer"
    out = {"run": f"{arm} s{seed}", "base_right": 156, "eligible": sum(p[5] for p in prep),
           "gold_labels_all": dict(Counter(p[1] for p in prep)),
           "base_right_labels": dict(Counter(p[1] for p in prep if p[2] == p[1])), "variants": {}}
    for name in ORDER:
        fn = N.VARIANTS[name]
        norm_only, base_only, flips, r_changed, g_changed = [], [], [], 0, 0
        agree = {"norm_only": [0, 0], "other_decided": [0, 0]}
        for iid, g, b, rn, gn, elig in prep:
            if rn is None:
                lab = None
            else:
                rv = fn(rn)
                r_changed += rv != rn
                lab = decide(rv)
            right_n, right_b = lab == g, b == g
            if right_n and not right_b:
                norm_only.append(iid)
            if right_b and not right_n:
                base_only.append(iid)
            if gn is not None:
                gv = fn(gn)
                g_changed += gv != gn
                if elig and decide(gv) != g:
                    flips.append(iid)
                if rn is not None and lab in F.LABELS:
                    key = "norm_only" if (right_n and not right_b) else "other_decided"
                    agree[key][0] += sum(F.to_text(a) == F.to_text(c) for a, c in zip(rv, gv))
                    agree[key][1] += len(rv)
        lab_of = {p[0]: p[1] for p in prep}
        out["variants"][name] = {
            "net_gain": len(norm_only) - len(base_only), "norm_only_right": len(norm_only), "base_only_right": len(base_only),
            "gold_flips": len(flips), "gold_flip_ids": flips, "reader_items_changed": r_changed, "gold_items_changed": g_changed,
            "b_norm_only_labels": dict(Counter(lab_of[i] for i in norm_only)),
            "c_line_agreement": {k: {"equal": v[0], "lines": v[1], "share": round(v[0] / v[1], 4) if v[1] else None}
                                 for k, v in agree.items()},
            "norm_only_ids": norm_only, "base_only_ids": base_only}
    ok = [n for n in ORDER if out["variants"][n]["gold_flips"] == 0]
    best = max(ok, key=lambda n: (out["variants"][n]["net_gain"], -ORDER.index(n))) if ok else None
    out["gate"] = {"best": best, "net": out["variants"][best]["net_gain"] if best else None, "needed": GATE_NET,
                   "passed": bool(best) and out["variants"][best]["net_gain"] >= GATE_NET}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
