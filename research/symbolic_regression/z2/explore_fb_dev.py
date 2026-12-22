"""DEVELOPMENT score (g8h is development material; post hoc there; decides nothing): failure feedback at Z2's matched call budget.

Per (task, seed) of the FB file (z2/teacher_fb_dev.py rows):
  FB    the first verified position of 8 (fresh samples 0, 2, 4, 6 at positions 1, 3, 5, 7; one repair after each)
  T     control: the teacher's own first 8 fresh samples (FRESH.jsonl), first verified index
  FB+B / T+B   the same, else 8 + binder-G2 evals (TB_DIR); FB+L the same with the teacher-library binder (TL_DIR, optional)
Pairs of tasks outside the FB file keep their T values in every arm. Prints per FB task the medians (G, T, FB, T+B, FB+B[, FB+L]),
the Z2-style counts over all 40 tasks, the repair calls by feedback kind and how many verified, request_failed repairs, and
incomplete pairs (stopped before position 8 without a verified one), which count CENSOR in FB and are listed.
usage: explore_fb_dev.py FRESH.jsonl FB.jsonl TB_DIR GP2_DIR [TL_DIR]
"""
import collections
import json
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "binder_g"))
from score_portfolio import CENSOR, gval  # noqa: E402

K, SEEDS = 8, range(10)


def load(p):
    return json.load(open(p)) if p and os.path.exists(p) else None


def main(fresh, fb, tb, g2, tl=None):
    fr = collections.defaultdict(list)
    for line in open(fresh):
        r = json.loads(line); fr[(r["task"], r["seed"])].append(r)
    fbr = collections.defaultdict(dict)
    for line in open(fb):
        r = json.loads(line); fbr[(r["task"], r["seed"])][r["position"]] = r
    fb_tasks = sorted({t for t, _ in fbr})
    tasks = sorted({t for t, _ in fr})
    arms = ["T", "FB", "T+B", "FB+B"] + (["FB+L", "T+L"] if tl else [])
    val = {a: {} for a in arms + ["G"]}
    incomplete, kinds, failed = [], collections.Counter(), 0
    for t in tasks:
        for s in SEEDS:
            rs = sorted(fr[(t, s)], key=lambda r: r["sample"])
            tf = next((r["sample"] + 1 for r in rs if r.get("verified")), None)
            val["G"][(t, s)] = gval(load(os.path.join(g2, f"{t}_{s}_U.json")))
            b = load(os.path.join(tb, f"{t}_{s}.json"))
            bv = K + b["evals"] if b and b.get("solved") and K + b["evals"] < CENSOR else CENSOR
            l = load(os.path.join(tl, f"{t}_{s}.json")) if tl else None
            lv = K + l["evals"] if l and l.get("solved") and K + l["evals"] < CENSOR else CENSOR
            if t in fb_tasks:
                pos = fbr.get((t, s), {})
                for p, r in pos.items():
                    if r.get("source") == "repair":
                        kinds[(r.get("feedback_kind"), bool(r.get("verified")))] += 1
                        failed += r.get("stage") == "request_failed"
                ff = next((p for p in sorted(pos) if pos[p].get("verified")), None)
                if ff is None and len(pos) < K:
                    incomplete.append(f"{t} {s} ({len(pos)} positions)")
            else:
                ff = tf
            val["T"][(t, s)] = tf if tf is not None else CENSOR
            val["FB"][(t, s)] = ff if ff is not None else CENSOR
            val["T+B"][(t, s)] = tf if tf is not None else bv
            val["FB+B"][(t, s)] = ff if ff is not None else (bv if not (t in fb_tasks and len(fbr.get((t, s), {})) < K) else CENSOR)
            if tl:
                val["T+L"][(t, s)] = tf if tf is not None else lv
                val["FB+L"][(t, s)] = ff if ff is not None else (lv if not (t in fb_tasks and len(fbr.get((t, s), {})) < K) else CENSOR)
    # pair level, on the pairs the FB run completed (8 positions or a verified one): FB against T's first 8 fresh samples
    comp, inc = [], []
    for (t, s), pos in sorted(fbr.items()):
        ff = next((p for p in sorted(pos) if pos[p].get("verified")), None)
        rs = sorted(fr[(t, s)], key=lambda r: r["sample"])
        tf = next((r["sample"] + 1 for r in rs if r.get("verified")), None)
        (inc if ff is None and len(pos) < K else comp).append([t, s, ff, tf])
    both = [(f, t_) for _, _, f, t_ in comp if f and t_]
    pairs = {"complete": len(comp), "incomplete_started": len(inc), "verified_FB": sum(1 for c in comp if c[2]),
             "verified_T": sum(1 for c in comp if c[3]), "FB_only": [c[:3] for c in comp if c[2] and not c[3]],
             "T_only": [[c[0], c[1], c[3]] for c in comp if c[3] and not c[2]],
             "both_FB_earlier_later_same": [sum(f < t_ for f, t_ in both), sum(f > t_ for f, t_ in both), sum(f == t_ for f, t_ in both)],
             "incomplete_started_with_T_verified": [c for c in inc if c[3]],
             "seeds_of_complete": dict(collections.Counter(str(c[1]) for c in comp))}
    med = {a: {t: st.median(v[(t, s)] for s in SEEDS) for t in tasks} for a, v in val.items()}
    out = {"count_vs_G": {a: sum(med[a][t] < med["G"][t] for t in tasks) for a in arms},
           "fb_tasks (G, " + ", ".join(arms) + ")": {t: [med["G"][t]] + [med[a][t] for a in arms] for t in fb_tasks},
           "repairs_by_feedback_kind_verified": {f"{k}|{v}": n for (k, v), n in sorted(kinds.items(), key=str)},
           "repair_calls": sum(kinds.values()), "repair_request_failed": failed, "incomplete_pairs": incomplete,
           "pair_level_on_completed_pairs": pairs}
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main(*sys.argv[1:6])
