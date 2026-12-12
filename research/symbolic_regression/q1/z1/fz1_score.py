"""Z1-F (PREREG_Z1_F.md): the span reader as a fallback beside clingo. Lines per question:
  S      the unchanged system: chain questions (compositional, inference) = A1's facts -> OWN+A check -> program, else S1's answer
         (miss_gate.final_answer); other types = S1's answer
  F-ens  the free span (<= 30 tokens) under the MEAN start/end logits of the span seeds, on chain questions; other types = S
  C      F-ens's span where the trigger holds, else S. Trigger (chain questions only): S has no answer, OR the OWN+A check dropped
         at least one of A1's parsed facts (fewer kept than parsed with an object)
  C-rand the same number of replacements as C, on chain questions drawn with seed RAND_SEED; elsewhere S. It can keep S's answer.
  C|none, C|dropped  descriptive: C restricted to one trigger branch
Right = official v1.1 alias EM (audit_draw.em, golds_for), for every line by the same code.

  gate  RT MODEL TABLE ITEMS READS_A1 GATE_REF CANDS LOGITS_DIR DEV IDS_DEV ALIASES OUT.json
        dry run on the SPENT gate (1,000 chain questions) with LOGITS_DIR/T{1,2,3}/gate_logits.jsonl. S must give 658. Decides nothing.
  repro RT MODEL TABLE ITEMS READS_A1 GATE_REF CANDS NEW_LOGITS_DIR OLD_LOGITS_DIR DEV IDS_DEV ALIASES OUT.json
        the reproduction check (PREREG §4): the gate with the retrained seeds' logits, against the bands
  fresh RT MODEL TABLE FRESH.json S8.json ITEMS READS_A1 CTX.json LOGITS_DIR IDS_DEV ALIASES OUT.json
        the decision on fresh8 (PREREG §5). S8.json = fresh7.py score's output on FRESH (its per-question S1 and its read shares);
        ITEMS/CTX = fz1_open.py's chain items and their encoded contexts; LOGITS_DIR/T{1,2,3}/fresh_logits.jsonl."""
import json
import random
import sys
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from audit_draw import em, golds_for  # noqa: E402

SEEDS, RAND_SEED, CHAIN = ("T1", "T2", "T3"), "z1-F-2026-12-11:C-rand", ("compositional", "inference")
GATE_S = 658
BANDS = {"seed_F": (680, 775), "F-ens": (706, 746), "S": (658, 658), "C": (686, 716)}   # PREREG §4
COMPLETE, ALPHA, MARGIN, GOAL = 0.95, 0.05, 5, 640                                       # PREREG §5


# ---------- pure functions (tested in test_fz1.py) ----------
def mean_logits(per_seed):
    """per_seed: list of {"start": [...], "end": [...]} of one question; the element-wise mean"""
    n = len(per_seed)
    return ([sum(x) / n for x in zip(*(s["start"] for s in per_seed))],
            [sum(x) / n for x in zip(*(s["end"] for s in per_seed))])


def dropped(n_parsed, n_kept):
    return n_parsed > n_kept


def combine(s, f, trig):
    """C: F where the trigger holds, else S"""
    return {i: (f[i] if trig.get(i) else s[i]) for i in s}


def c_rand(s, f, chain_ids, m, seed=RAND_SEED):
    pick = set(random.Random(seed).sample(sorted(chain_ids), m))
    return {i: (f[i] if i in pick else s[i]) for i in s}, pick


def mcnemar_one_sided(b, c):
    """exact one-sided: P(X >= b) for X ~ Bin(b + c, 1/2); b = gains of the new line, c = its losses"""
    n = b + c
    if n == 0:
        return 1.0
    return sum(comb(n, k) for k in range(b, n + 1)) / 2 ** n


def tally(line, base, right):
    g = sum(right[line][i] and not right[base][i] for i in right[base])
    lo = sum(right[base][i] and not right[line][i] for i in right[base])
    return {"right": sum(right[line].values()), "gains": g, "losses": lo, "net": g - lo, "p_one_sided": mcnemar_one_sided(g, lo)}


def in_band(v, band):
    return band[0] <= v <= band[1]


def repro_verdict(seed_f, fens, s, c, bands=BANDS):
    checks = {f"seed_F {k}": in_band(v, bands["seed_F"]) for k, v in seed_f.items()}
    checks |= {"F-ens": in_band(fens, bands["F-ens"]), "S": in_band(s, bands["S"]), "C": in_band(c, bands["C"])}
    return ("PASS" if all(checks.values()) else "FAIL"), checks


def outcome(complete, c_minus_s, p):
    """PREREG §5, after the reproduction check passed: the first line that applies"""
    if not complete:
        return "UNDETERMINED"
    if c_minus_s <= MARGIN:
        return "FALSIFIED"
    if p >= ALPHA:
        return "INCONCLUSIVE"
    return "PASS"


def goal(s_right, c_right, need=GOAL):
    by = [k for k, v in (("S", s_right), ("C", c_right)) if v >= need]
    return {"reached": bool(by), "by": by, "needs": need}


# ---------- runtime part ----------
def system_chain(rt_dir, model, table, items, r1, s1):
    """S's answer on the chain items and the trigger, from A1's reads: {id: pred}, {id: (no_answer, dropped)}, counts.
    A chain item without a read of A1 has no facts (S falls back to S1) and is counted as unread."""
    import miss_gate as MG
    import qread_own_alias as A
    import qread_score as G
    P, rt = MG.runtime(rt_dir, model)
    A.load_table(table)
    ids = sorted(items)
    R = G.jl(r1)
    raw = {i: (R[i]["raw"] if i in R else "") for i in ids}
    kept = {i: A.alias_facts(P.Q, raw[i], items[i]["paras"]) for i in ids}
    parsed = {i: A.alias_facts(P.Q, raw[i], items[i]["paras"], ground=False) for i in ids}
    n = G.program(P, rt, ids, kept)
    fin = {i: MG.final_answer(n[i], s1[i]) for i in ids}
    pred = {i: fin[i][0] for i in ids}
    branch = {i: (not pred[i], dropped(len(parsed[i]), len(kept[i]))) for i in ids}
    return pred, branch, {"runtime_right": sum(fin[i][1] for i in ids), "no_answer": sum(b[0] for b in branch.values()),
                          "dropped": sum(b[1] for b in branch.values()), "trigger": sum(any(b) for b in branch.values()),
                          "read_by_A1": sum(i in R for i in ids)}


def load_golds(ids, dev, ids_dev_p, aliases_p):
    ids_dev = {x["_id"]: x for x in json.load(open(ids_dev_p))}
    al = {}
    for line in open(aliases_p):
        r = json.loads(line); al[r["Q_id"]] = set(r["aliases"] + r["demonyms"])
    return golds_for(ids, dev, ids_dev, al)


def f_ens(ctx, logits_dir, name, ids):
    """F-ens's span per id (empty where a seed has no logits), and how many ids every seed covers"""
    import span_score as SS
    L = {s: {x["id"]: x for x in map(json.loads, open(Path(logits_dir) / s / name))} for s in SEEDS}
    f = {}
    for i in ids:
        if all(i in L[s] for s in SEEDS):
            st, en = mean_logits([L[s][i] for s in SEEDS])
            f[i] = SS.free_span(ctx[i], st, en)
        else:
            f[i] = ""
    return f, L, {s: sum(i in L[s] for i in ids) for s in SEEDS}


def lines_for(s_pred, f_chain, branch, chain_ids):
    """all lines over the ids of s_pred; F only on chain ids"""
    f = {i: (f_chain[i] if i in chain_ids else s_pred[i]) for i in s_pred}
    trig = {i: any(branch[i]) for i in chain_ids}
    m = sum(trig.values())
    cr, _pick = c_rand(s_pred, f, chain_ids, m)
    return {"S": s_pred, "C": combine(s_pred, f, trig), "C-rand": cr, "F-ens": f,
            "C|none": combine(s_pred, f, {i: branch[i][0] for i in chain_ids}),
            "C|dropped": combine(s_pred, f, {i: branch[i][1] for i in chain_ids})}, trig


def gate_eval(rt_dir, model, table, items_p, r1, gate_ref, cands_p, logits_dir, dev_p, ids_dev_p, aliases_p):
    import span_score as SS
    items = {x["id"]: x for x in json.load(open(items_p))}
    ids = sorted(items)
    s1 = {q["id"]: tuple(q["S1"]) for q in json.load(open(gate_ref))["questions"]}
    s_pred, branch, cnt = system_chain(rt_dir, model, table, items, r1, s1)
    assert cnt["runtime_right"] == GATE_S, "the system must give 658 right on the gate: stop"
    C = json.load(open(cands_p))
    f, L, cover = f_ens(C, logits_dir, "gate_logits.jsonl", ids)
    dev = {x["_id"]: x for x in json.load(open(dev_p))}
    golds = load_golds(ids, dev, ids_dev_p, aliases_p)
    lines, trig = lines_for(s_pred, f, branch, set(ids))
    right = {k: {i: em(v[i], golds[i]) for i in ids} for k, v in lines.items()}
    assert sum(right["S"].values()) == GATE_S, "official alias EM of S must be 658: stop"
    seed_f = {s: sum(em(SS.free_span(C[i], L[s][i]["start"], L[s][i]["end"]), golds[i]) for i in ids) for s in SEEDS}
    rep = {"n": len(ids), "counts": cnt, "logit_cover": cover, "lines": {k: tally(k, "S", right) for k in lines},
           "C_vs_C-rand": tally("C", "C-rand", right), "per_seed_F": seed_f,
           "trigger_split": {"S_right_in_trigger": sum(right["S"][i] for i in ids if trig[i]),
                             "F_right_in_trigger": sum(right["F-ens"][i] for i in ids if trig[i])}}
    return rep, C, L, golds


def gate(*a):
    out_p = a[-1]
    rep, *_ = gate_eval(*a[:-1])
    json.dump(rep, open(out_p, "w"), indent=1, sort_keys=True)
    print(json.dumps(rep, indent=1, sort_keys=True))


def repro(rt_dir, model, table, items_p, r1, gate_ref, cands_p, new_dir, old_dir, dev_p, ids_dev_p, aliases_p, out_p):
    import span_score as SS
    rep, C, L, golds = gate_eval(rt_dir, model, table, items_p, r1, gate_ref, cands_p, new_dir, dev_p, ids_dev_p, aliases_p)
    ids = sorted(golds)
    O = {s: {x["id"]: x for x in map(json.loads, open(Path(old_dir) / s / "gate_logits.jsonl"))} for s in SEEDS}
    same = {s: sum(SS.free_span(C[i], L[s][i]["start"], L[s][i]["end"]) == SS.free_span(C[i], O[s][i]["start"], O[s][i]["end"])
                   for i in ids) for s in SEEDS}
    verdict, checks = repro_verdict(rep["per_seed_F"], rep["lines"]["F-ens"]["right"], rep["lines"]["S"]["right"],
                                    rep["lines"]["C"]["right"])
    rep |= {"bands": BANDS, "checks": checks, "verdict": verdict, "same_free_span_as_stored": same,
            "complete": all(v == len(ids) for v in rep["logit_cover"].values())}
    if not rep["complete"]:
        rep["verdict"] = "FAIL"
    json.dump(rep, open(out_p, "w"), indent=1, sort_keys=True)
    print(json.dumps(rep, indent=1, sort_keys=True))


def fresh(rt_dir, model, table, fresh_p, s8_p, items_p, r1, ctx_p, logits_dir, ids_dev_p, aliases_p, out_p):
    dev = {x["_id"]: x for x in json.load(open(fresh_p))}
    ids = sorted(dev)
    s8 = json.load(open(s8_p))
    s1 = {q["id"]: tuple(q["S1"]) for q in s8["questions"]}
    assert set(s1) == set(ids), "S8 and FRESH differ"
    items = {x["id"]: x for x in json.load(open(items_p))}
    chain_ids = {i for i in ids if dev[i]["type"] in CHAIN}
    assert set(items) == chain_ids, "items are not the chain questions of FRESH"
    s_chain, branch, cnt = system_chain(rt_dir, model, table, items, r1, s1)
    s_pred = {i: (s_chain[i] if i in chain_ids else s1[i][0]) for i in ids}
    ctx = json.load(open(ctx_p))
    f, _L, cover = f_ens(ctx, logits_dir, "fresh_logits.jsonl", sorted(chain_ids))
    golds = load_golds(ids, dev, ids_dev_p, aliases_p)
    lines, trig = lines_for(s_pred, f, branch, chain_ids)
    right = {k: {i: em(v[i], golds[i]) for i in ids} for k, v in lines.items()}
    shares = dict(s8["reads"]) | {"A1": cnt["read_by_A1"] / len(chain_ids)} | {s: v / len(chain_ids) for s, v in cover.items()}
    complete = min(shares.values()) >= COMPLETE
    t = {k: tally(k, "S", right) for k in lines}
    res = {"n": len(ids), "chain": len(chain_ids), "read_shares": shares, "counts": cnt, "lines": t,
           "C_vs_C-rand": tally("C", "C-rand", right),
           "outcome": outcome(complete, t["C"]["net"], t["C"]["p_one_sided"]),
           "trigger_not_shown": t["C"]["right"] - t["C-rand"]["right"] <= MARGIN,
           "goal": goal(t["S"]["right"], t["C"]["right"]),
           "replacements_right_share": (sum(right["C"][i] for i in chain_ids if trig[i]) / max(1, sum(trig.values()))),
           "by_type": {ty: {k: sum(right[k][i] for i in ids if dev[i]["type"] == ty) for k in lines}
                       for ty in sorted({dev[i]["type"] for i in ids})}}
    qs = [{"id": i, "type": dev[i]["type"], "gold": golds[i], "trigger": trig.get(i, False)} | {k: [lines[k][i], int(right[k][i])] for k in lines}
          for i in ids]
    json.dump(res | {"questions": qs}, open(out_p, "w"), indent=1, ensure_ascii=False, sort_keys=True)
    print(json.dumps(res, indent=1, sort_keys=True))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "gate" and len(a) == 13:
        gate(*a[1:])
    elif a and a[0] == "repro" and len(a) == 14:
        repro(*a[1:])
    elif a and a[0] == "fresh" and len(a) == 13:
        fresh(*a[1:])
    else:
        print(__doc__)
        sys.exit(2)
