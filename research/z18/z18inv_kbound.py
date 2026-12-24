"""Z18 B, EXPLORATORY and POST HOC: a worst-case bound for the HB comparison B vs K on ProverQA-hard, given that K's reader lost
lines to caught CUDA OOMs (RESULT_Z18INV correction, 2026-12-17). Counts only.

Worst case for HB: every testable ProverQA-hard item that a K seed lost to OOM (any of its reader lines has oom == true) is
counted as RIGHT for K. B (0 OOM rows) stays as scored. Then the deciding K seed is chosen again by the frozen rule
(z18_score.median_seed), and the exact one-sided McNemar of B's deciding seed (s2) against that K run is recomputed.
The result is a bound, not a rescore: the lost items' true K answers are unknown.

usage: z18inv_kbound.py DATA_DIR B_OUT B_BUILD OUT.json
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_score as S          # noqa: E402
import z18c_breaks as C        # noqa: E402
import z18inv_score as IS      # noqa: E402

SEEDS = (1, 2, 3)
B_DECIDING_SEED = 2            # RESULT_Z18INV §1


def oom_items(inv_items, rows):
    lost = set()
    for it in inv_items:
        if not it["testable"]:
            continue
        lines = IS.item_lines(it, rows)
        if lines is not None and any(x.get("oom") for x in lines):
            lost.add(it["id"])
    return lost


def bound(data, b_out, b_build):
    _, gold = C.load_items(Path(data), "proverh")
    inv_items = S.load_jsonl(Path(b_build) / "items_inv_proverh.jsonl")
    b_rows = IS.keyed_rows(S.load_jsonl(Path(b_out) / f"inv_B_s{B_DECIDING_SEED}.jsonl"))
    b = {x["id"]: x["correct"] for x in IS.score_keyed(inv_items, gold, b_rows)}
    k_as_scored, k_worst, lost = {}, {}, {}
    for s in SEEDS:
        rows = IS.keyed_rows(S.load_jsonl(Path(b_out) / f"invshuf_K_s{s}.jsonl"))
        per = IS.score_keyed(inv_items, gold, rows)
        lost[s] = oom_items(inv_items, rows)
        k_as_scored[s] = {x["id"]: x["correct"] for x in per}
        k_worst[s] = {i: (c or i in lost[s]) for i, c in k_as_scored[s].items()}
    out = {"label": "EXPLORATORY, POST HOC worst-case bound, outside the frozen verdict", "seeds": {}}
    for name, k in (("as_scored", k_as_scored), ("worst_case", k_worst)):
        summ = {s: {"accuracy": sum(k[s].values()) / len(k[s]), "correct": sum(k[s].values())} for s in SEEDS}
        dec = S.median_seed(summ)
        a_only = sum(1 for i in b if b[i] and not k[dec][i])
        k_only = sum(1 for i in b if k[dec][i] and not b[i])
        out[name] = {"K_correct": {str(s): summ[s]["correct"] for s in SEEDS}, "K_deciding_seed": dec,
                     "B_s2_correct": sum(b.values()), "B_right_only": a_only, "K_right_only": k_only,
                     "p_one_sided": S.mcnemar_one_sided(a_only, k_only)}
    for s in SEEDS:
        out["seeds"][str(s)] = {"lost_items": len(lost[s]),
                                "lost_and_B_s2_right": sum(1 for i in lost[s] if b.get(i)),
                                "lost_and_B_s2_wrong": sum(1 for i in lost[s] if not b.get(i))}
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 4:
        raise SystemExit(__doc__)
    res = bound(*argv[:3])
    Path(argv[3]).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("as_scored", "worst_case")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
