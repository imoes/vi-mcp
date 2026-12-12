"""Z1 span chooser (PLAN_Z1_span.md): the arms and the decision, after the GPU run. CPU; gold enters only here.
  span_score.py GATE_CANDS.json LOGITS_DIR ANSWERS.json DEV.json IDS_DEV.json ALIASES.json OUT.json
LOGITS_DIR holds T1/, T2/, T3/ (trained, seeds 1-3) and U/ (untrained head, seed 0), each with gate_logits.jsonl.
For each question with the system's answer a and candidates C(a) (span_data.py gate):
  C(a) empty or a empty -> the answer stays a. Otherwise:
  T (each seed)  the candidate with the highest start + end logit (ties: first in the text)         decides (median seed)
  R              a seeded random candidate text ("z1-span-2026-12-11:R:<id>"), over distinct texts   control
  U              as T with the untrained head's logits                                               control
  L              the longest candidate text in characters (ties: first in the text)                  control
  F (each seed)  beside: the trained model's best span anywhere in the context (at most 30 tokens), ignoring the solver
Decision (official v1.1 alias EM on the 1,000; base 658). T's net = the median of the 3 seeds' nets; T's losses = those of the
median seed (seeds ordered by net, then seed number):
  PASS        T net >= +20, T losses <= 10, and T net - best control net (max of R, U, L) >= +10
  FALSIFIED   T net <= +5, or T net - best control net <= +5
  otherwise   INCONCLUSIVE;  fewer than 3 T seeds -> UNDETERMINED
The audit (AUDIT_Z1_RULE.md) does not change these bars. Integrity: stops unless the unchanged answers give 658 and unless every
arm changes only questions with a non-empty C(a).
Descriptive, beside the decision: for the median seed, the changed answers whose new tokens are a strict subset of a's, a strict
superset, or the same set; exact two-sided McNemar of T (median seed) against the unchanged system (gains vs losses) and against
the best control (right-after), undetermined below 10 discordant pairs."""
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from audit_draw import em, golds_for, normalize_answer  # noqa: E402
from span_data import EDGE, SEED  # noqa: E402

NET_PASS, LOSS_MAX, NET_FALSE, OVER_PASS, OVER_FALSE, BASE, MIN_DISC, F_MAX = 20, 10, 5, 10, 5, 658, 10, 30
T_SEEDS = ("T1", "T2", "T3")


# ---------- pure parts (tested in test_span.py) ----------
def pick_scored(cands, start, end):
    best, out = None, None
    for c in cands:
        v = start[c["ts"]] + end[c["te"]]
        if best is None or v > best:
            best, out = v, c["text"]
    return out


def distinct(cands):
    return list(dict.fromkeys(c["text"] for c in cands))


def pick_random(qid, cands):
    return random.Random(f"{SEED}:R:{qid}").choice(distinct(cands))


def pick_longest(cands):
    return max(distinct(cands), key=len)          # max keeps the first of equal lengths


def free_span(q, start, end, max_len=F_MAX):
    ctx = [k for k, s in enumerate(q["seq"]) if s == 1]
    best, se = None, None
    for k, s in enumerate(ctx):
        for e in ctx[k:k + max_len]:
            if e < s + max_len:
                v = start[s] + end[e]
                if best is None or v > best:
                    best, se = v, (s, e)
    if se is None:
        return ""
    return q["context"][q["offsets"][se[0]][0]:q["offsets"][se[1]][1]].strip(EDGE)


def answer(q, chosen):
    return chosen if q["a"] and q["cands"] and chosen is not None else q["a"]


def shape(a, new):
    A, N = set(normalize_answer(a).split()), set(normalize_answer(new).split())
    return "same set" if N == A else "subset" if N < A else "superset" if N > A else "other"


def mcnemar(b, c):
    n = b + c
    if n < MIN_DISC:
        return None
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def outcome(t_net, t_losses, best_ctl, n_seeds):
    if n_seeds < len(T_SEEDS):
        return "UNDETERMINED"
    if t_net <= NET_FALSE or t_net - best_ctl <= OVER_FALSE:
        return "FALSIFIED"
    return "PASS" if t_net >= NET_PASS and t_losses <= LOSS_MAX and t_net - best_ctl >= OVER_PASS else "INCONCLUSIVE"


def median_seed(nets):
    """nets {seed: net} -> the median seed (ordered by net, then seed name)"""
    order = sorted(nets, key=lambda s: (nets[s], s))
    return order[len(order) // 2]


def tally(ids, before, after_ans, golds):
    right = {i: em(after_ans[i], golds[i]) for i in ids}
    gains = sorted(i for i in ids if right[i] and not before[i])
    losses = sorted(i for i in ids if before[i] and not right[i])
    return right, {"gains": len(gains), "losses": len(losses), "net": len(gains) - len(losses), "right_after": sum(right.values()),
                   "gain_ids": gains, "loss_ids": losses}


# ---------- runtime part ----------
def main(cands_p, logits_dir, answers_p, dev_p, ids_dev_p, aliases_p, out_p):
    C = json.load(open(cands_p))
    ans = json.load(open(answers_p))
    ids = sorted(C)
    assert set(ids) == set(ans) and all(C[i]["a"] == ans[i]["answer"] for i in ids), "candidates and answers differ"
    dev = {x["_id"]: x for x in json.load(open(dev_p))}
    ids_dev = {x["_id"]: x for x in json.load(open(ids_dev_p))}
    al = {}
    for line in open(aliases_p):
        r = json.loads(line); al[r["Q_id"]] = set(r["aliases"] + r["demonyms"])
    golds = golds_for(ids, dev, ids_dev, al)
    before = {i: em(C[i]["a"], golds[i]) for i in ids}
    assert sum(before.values()) == BASE, "the unchanged answers must give 658: stop"
    with_c = {i for i in ids if C[i]["a"] and C[i]["cands"]}
    L_ = {}
    for arm in T_SEEDS + ("U",):
        p = Path(logits_dir) / arm / "gate_logits.jsonl"
        if p.exists():
            L_[arm] = {x["id"]: x for x in map(json.loads, open(p))}
            assert set(L_[arm]) == set(ids), f"{arm}: logits for other ids: stop"
    arms = {}
    for arm in L_:
        arms[arm] = {i: answer(C[i], pick_scored(C[i]["cands"], L_[arm][i]["start"], L_[arm][i]["end"])) for i in ids}
    arms["R"] = {i: answer(C[i], pick_random(i, C[i]["cands"]) if C[i]["cands"] else None) for i in ids}
    arms["L"] = {i: answer(C[i], pick_longest(C[i]["cands"]) if C[i]["cands"] else None) for i in ids}
    rep, right = {}, {}
    for arm, A in arms.items():
        changed = [i for i in ids if normalize_answer(A[i]) != normalize_answer(C[i]["a"])]
        assert set(changed) <= with_c, f"{arm} changed a question without candidates: stop"
        right[arm], rep[arm] = tally(ids, before, A, golds)
        rep[arm]["answers_changed"] = len(changed)
    seeds = [s for s in T_SEEDS if s in L_]
    ctl = {a: rep[a]["net"] for a in ("R", "U", "L") if a in rep}
    best = max(ctl, key=lambda a: (ctl[a], a)) if ctl else None
    rep["controls_best"] = best
    if seeds:
        m = median_seed({s: rep[s]["net"] for s in seeds})
        rep["T_median_seed"] = m
        rep["T_net_median"] = rep[m]["net"]
        rep["outcome"] = outcome(rep[m]["net"], rep[m]["losses"], ctl.get(best, 0), len(seeds))
        ch = [i for i in ids if normalize_answer(arms[m][i]) != normalize_answer(C[i]["a"])]
        sh = {}
        for i in ch:
            k = shape(C[i]["a"], arms[m][i]); sh[k] = sh.get(k, 0) + 1
        rep["median_seed_changed_by_shape"] = dict(sorted(sh.items()))
        rep["mcnemar_T_vs_unchanged"] = {"gains": rep[m]["gains"], "losses": rep[m]["losses"], "p": mcnemar(rep[m]["gains"], rep[m]["losses"])}
        if best:
            b = sum(right[m][i] and not right[best][i] for i in ids)
            c = sum(right[best][i] and not right[m][i] for i in ids)
            rep["mcnemar_T_vs_best_control"] = {"control": best, "t_only": b, "control_only": c, "p": mcnemar(b, c)}
        rep["F_beside"] = {}
        for s in seeds:
            fa = {i: free_span(C[i], L_[s][i]["start"], L_[s][i]["end"]) for i in ids}
            rep["F_beside"][s] = {"right": sum(em(fa[i], golds[i]) for i in ids)}
    else:
        rep["outcome"] = "UNDETERMINED"
    rep["right_before"], rep["questions_with_candidates"] = BASE, len(with_c)
    json.dump(rep, open(out_p, "w"), indent=1, ensure_ascii=False, sort_keys=True)
    print(json.dumps({k: rep[k] for k in ("outcome", "T_median_seed", "T_net_median", "controls_best") if k in rep}
                     | {a: rep[a]["net"] for a in arms}, sort_keys=True))


if __name__ == "__main__":
    if len(sys.argv) != 8:
        print(__doc__)
        sys.exit(2)
    main(*sys.argv[1:])
