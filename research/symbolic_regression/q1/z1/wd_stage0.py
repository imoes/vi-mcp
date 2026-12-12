"""Z1 lever A, stage 0 (PLAN_Z1_wdlabel.md): the system A1 + OWN+A (S1 where N gives none) on the 1,000 spent gate questions,
before and after wd_resolve.py replaced answers by English Wikidata labels. CPU; the reads exist; no model is loaded.
  answers RT MODEL TABLE ITEMS_GATE READS_A1_GATE GATE_REF OUT_ANSWERS.json
          writes {id: {"question", "answer"}} and nothing else, the only input of the gold-free resolver
  score   RT MODEL TABLE ITEMS_GATE READS_A1_GATE GATE_REF RESOLVED.json MISS_GATE_DIR OUT.json
          right before/after by the official alias EM; gains, losses, outcome by the frozen bars; diagnostics after the count
Bars (on the 1,000; base 658 right):
  PASS       net gain >= +20 and losses <= 6 (1 per 100 of the 658 right)
  FALSIFIED  net gain <= +5
  otherwise INCONCLUSIVE
Mechanism check (deciding the claim, not the outcome): among the questions MISS_GATE's judge called "same" (form only) for A1 and
where the resolver replaced the answer, fewer than half right after the replacement => "gold forms follow today's Wikidata labels"
is not supported, whatever the net."""
import collections
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import miss_gate as MG  # noqa: E402

NET_PASS, LOSS_MAX, NET_FALSE, BASE = 20, 6, 5, 658
LOSS_SAMPLE, SEED = 20, "z1-wdlabel-2026-12-10"


def outcome(gains, losses):
    net = gains - losses
    if net <= NET_FALSE:
        return "FALSIFIED"
    return "PASS" if net >= NET_PASS and losses <= LOSS_MAX else "INCONCLUSIVE"


def mechanism(same_ids, resolved, right_after):
    """share right after replacement among the judge's 'same' questions the resolver replaced; None if fewer than 10"""
    rep = [i for i in same_ids if resolved.get(i, {}).get("reason") == "replaced"]
    if len(rep) < 10:
        return {"replaced": len(rep), "right_after": sum(right_after[i] for i in rep), "supported": None}
    k = sum(right_after[i] for i in rep)
    return {"replaced": len(rep), "right_after": k, "supported": k * 2 >= len(rep)}


def system(rt_dir, model, table, items_p, r1, gate_ref):
    import qread_own_alias as A
    import qread_score as G
    P, rt = MG.runtime(rt_dir, model)
    A.load_table(table)
    items = {i["id"]: i for i in json.load(open(items_p))}
    ids = sorted(items)
    s1 = {q["id"]: tuple(q["S1"]) for q in json.load(open(gate_ref))["questions"]}
    R = G.jl(r1)
    n = G.program(P, rt, ids, {i: A.alias_facts(P.Q, R[i]["raw"], items[i]["paras"]) for i in ids})
    fin = {i: MG.final_answer(n[i], s1[i]) for i in ids}
    assert sum(fin[i][1] for i in ids) == BASE, "the system must give 658 right: stop"
    return P, rt, G, items, ids, fin


def answers(rt_dir, model, table, items_p, r1, gate_ref, out_p):
    _P, _rt, _G, items, ids, fin = system(rt_dir, model, table, items_p, r1, gate_ref)
    json.dump({i: {"question": items[i]["question"], "answer": fin[i][0]} for i in ids}, open(out_p, "w"), indent=1, ensure_ascii=False, sort_keys=True)
    print({"answers": len(ids), "empty": sum(not fin[i][0] for i in ids)})


def score(rt_dir, model, table, items_p, r1, gate_ref, resolved_p, miss_dir, out_p):
    P, rt, G, items, ids, fin = system(rt_dir, model, table, items_p, r1, gate_ref)
    res = json.load(open(resolved_p))
    assert set(res) == set(ids) and all(res[i]["answer"] == fin[i][0] for i in ids), "RESOLVED.json does not belong to these answers"
    after = {i: bool(res[i]["new"]) and G.em(P, rt, i, res[i]["new"]) for i in ids}
    before = {i: fin[i][1] for i in ids}
    gains = sorted(i for i in ids if after[i] and not before[i])
    losses = sorted(i for i in ids if before[i] and not after[i])
    verdict = outcome(len(gains), len(losses))
    # diagnostics, after the count
    K = json.load(open(Path(miss_dir) / "key.json"))
    J = {r["n"]: r for r in json.load(open(Path(miss_dir) / "judge.json"))}
    E = collections.defaultdict(list)
    for n, v in sorted(K["judge"].items()):
        E[v["id"]].append((n, v["role"]))
    same = []
    for i in K["missed"]["A1"]:
        lab = MG.labels_for(i, "A1", E, J)
        if lab and lab["given"] == "same" and "other" not in (lab["facts"] or []):
            same.append(i)
    mech = mechanism(same, res, after)
    sample = random.Random(SEED).sample(losses, min(LOSS_SAMPLE, len(losses)))
    rep = {"outcome": verdict, "right_before": sum(before.values()), "right_after": sum(after.values()), "gains": len(gains), "losses": len(losses),
           "net": len(gains) - len(losses), "reasons": dict(collections.Counter(res[i]["reason"] for i in ids)),
           "replaced": sum(res[i]["reason"] == "replaced" for i in ids),
           "gains_by_type": dict(collections.Counter(items[i]["type"] for i in gains)),
           "mechanism_same_form_only": mech | {"judge_same_form_only": len(same)},
           "loss_sample_for_hand_reading": [{"id": i, "question": items[i]["question"], "answer": res[i]["answer"], "new": res[i]["new"],
                                             "candidates": res[i].get("candidates", [])} for i in sample],
           "gain_ids": gains, "loss_ids": losses}
    json.dump(rep, open(out_p, "w"), indent=1, ensure_ascii=False, sort_keys=True)
    print(json.dumps({k: v for k, v in rep.items() if k not in ("loss_sample_for_hand_reading", "gain_ids", "loss_ids")}, indent=1, sort_keys=True))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["answers"] and len(a) == 8:
        answers(*a[1:])
    elif a[:1] == ["score"] and len(a) == 10:
        score(*a[1:])
    else:
        print(__doc__)
        sys.exit(2)
