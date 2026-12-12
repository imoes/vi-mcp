"""Z1 lever B (PLAN_Z1_reask.md): apply the re-asked values and score, after the reads. CPU; reads exist; gold enters only here.
Replacement rule (frozen), per re-asked fact f2 = (s2, r2, o2) and arm X in {B1, B0}:
  the first fact of the re-ask output with relation r2 gives v';  none -> "no r2 fact" (keep o2);
  v' equal to o2 after normalisation -> "same value" (keep);  v' not grounded in T (qread_own_alias.verdict(s2, v', [T]) != "kept")
  -> "not grounded" (keep);  otherwise -> "replaced": o2 := v' in N's facts.  Then the unchanged program (alias_facts, G.program,
  final_answer with S1 where N gives none) on the changed facts.
Bars (B1 decides; base 658): PASS net >= +20 and losses <= 10; FALSIFIED net <= +5; else INCONCLUSIVE.
B0 is reported with the same counts and used only in the mechanism line: among the 62 (read_reader, hop 1 read, hop 2 not, in
MISS_GATE's key), the exact two-sided McNemar of B1 against B0 on right-after; "the single-hop question causes it" is supported if
p < 0.05 and B1 has >= 5 more discordant wins; fewer than 10 discordant pairs -> undetermined.
usage: reask_score.py RT MODEL TABLE ITEMS_GATE READS_A1_GATE GATE_REF MISS_GATE_DIR MISS_ROWS.json REASK_DIR OUT.json
       REASK_DIR holds plan.json, reads_B1.jsonl, reads_B0.jsonl"""
import collections
import json
import math
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import miss_gate as MG  # noqa: E402

NET_PASS, LOSS_MAX, NET_FALSE, BASE = 20, 10, 5, 658
MIN_DISC, MIN_MORE, ALPHA = 10, 5, 0.05
LOSS_SAMPLE, SEED = 20, "z1-reask-2026-12-10"


def outcome(gains, losses):
    net = gains - losses
    if net <= NET_FALSE:
        return "FALSIFIED"
    return "PASS" if net >= NET_PASS and losses <= LOSS_MAX else "INCONCLUSIVE"


def mcnemar(b, c):
    """exact two-sided McNemar p for discordant counts b, c"""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, p)


def mechanism(ids, right_b1, right_b0):
    b = sum(right_b1[i] and not right_b0[i] for i in ids)
    c = sum(right_b0[i] and not right_b1[i] for i in ids)
    if b + c < MIN_DISC:
        return {"n": len(ids), "b1_only": b, "b0_only": c, "p": None, "supported": None}
    p = mcnemar(b, c)
    return {"n": len(ids), "b1_only": b, "b0_only": c, "p": round(p, 6), "supported": p < ALPHA and b - c >= MIN_MORE}


def decide(Q, A, row, raw_out, paras_t, parse):
    """(new object or None, reason) for one re-asked fact"""
    v = next((o for _s, r, o in parse(raw_out) if r == row["r2"]), None)
    if v is None:
        return None, "no r2 fact"
    if Q.norm(v) == Q.norm(row["o2"]):
        return None, "same value"
    if A.verdict(Q, row["s2"], v, paras_t) != "kept":
        return None, "not grounded"
    return v, "replaced"


def apply(raw, changes, parse, lines):
    """N's raw text with the objects of facts k replaced"""
    facts = parse(raw)
    for k, v in changes.items():
        facts[k] = [facts[k][0], facts[k][1], v]
    return lines(facts)


def main(rt_dir, model, table, items_p, r1, gate_ref, miss_dir, miss_rows, reask_dir, out_p):
    import qread_own_alias as A
    import qread_score as G
    from qread_rows import lines, parse
    P, rt = MG.runtime(rt_dir, model)
    A.load_table(table)
    items = {i["id"]: i for i in json.load(open(items_p))}
    ids = sorted(items)
    s1 = {q["id"]: tuple(q["S1"]) for q in json.load(open(gate_ref))["questions"]}
    R = G.jl(r1)
    D = Path(reask_dir)
    plan = json.load(open(D / "plan.json"))

    def run(raws):
        n = G.program(P, rt, ids, {i: A.alias_facts(P.Q, raws[i], items[i]["paras"]) for i in ids})
        return {i: MG.final_answer(n[i], s1[i]) for i in ids}

    base = run({i: R[i]["raw"] for i in ids})
    before = {i: base[i][1] for i in ids}
    assert sum(before.values()) == BASE, "the system must give 658 right: stop"
    K = json.load(open(Path(miss_dir) / "key.json"))["q"]
    the62 = sorted(r["id"] for r in json.load(open(miss_rows))["rows"]["A1"]
                   if r.get("sub") == "read_reader" and K[r["id"]]["in_raw"]["A1"][0] == "read" and K[r["id"]]["in_raw"]["A1"][1] != "read")
    rep, after = {}, {}
    for arm in ("B1", "B0"):
        out = G.jl(D / f"reads_{arm}.jsonl")
        assert {r["id"] for r in plan} <= set(out), f"reads_{arm} miss re-asked facts: stop"
        changes, why = collections.defaultdict(dict), collections.Counter()
        for row in plan:
            v, w = decide(P.Q, A, row, out[row["id"]]["raw"], [[row["title"], dict(items[row["qid"]]["paras"])[row["title"]]]], parse)
            why[w] += 1
            if v is not None:
                changes[row["qid"]][row["k"]] = v
        fin = run({i: apply(R[i]["raw"], changes[i], parse, lines) if i in changes else R[i]["raw"] for i in ids})
        after[arm] = {i: fin[i][1] for i in ids}
        gains = sorted(i for i in ids if after[arm][i] and not before[i])
        losses = sorted(i for i in ids if before[i] and not after[arm][i])
        rep[arm] = {"right_after": sum(after[arm].values()), "gains": len(gains), "losses": len(losses), "net": len(gains) - len(losses),
                    "reasons": dict(why), "questions_changed": len(changes), "gains_in_62": len(set(gains) & set(the62)),
                    "gain_ids": gains, "loss_ids": losses,
                    "loss_sample_for_hand_reading": random.Random(SEED + arm).sample(losses, min(LOSS_SAMPLE, len(losses)))}
    rep["outcome"] = outcome(rep["B1"]["gains"], rep["B1"]["losses"])
    rep["right_before"] = BASE
    rep["mechanism_B1_vs_B0_on_62"] = mechanism(the62, after["B1"], after["B0"]) | {"ids_62": len(the62)}
    json.dump(rep, open(out_p, "w"), indent=1, ensure_ascii=False, sort_keys=True)
    print(json.dumps({"outcome": rep["outcome"], "mechanism": rep["mechanism_B1_vs_B0_on_62"],
                      **{a: {k: v for k, v in rep[a].items() if not k.endswith("ids") and not k.startswith("loss_sample")} for a in ("B1", "B0")}},
                     indent=1, sort_keys=True))


if __name__ == "__main__":
    if len(sys.argv) != 11:
        print(__doc__)
        sys.exit(2)
    main(*sys.argv[1:])
