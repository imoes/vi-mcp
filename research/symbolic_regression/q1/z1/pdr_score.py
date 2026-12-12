"""Z1 predicate-directed recovery (PLAN_Z1_pdr.md): add the new facts and score, after the reads. CPU; gold enters only here.
Rule (frozen), per arm in {D, N2, X} and eligible question i (plan.json):
  the arm's read of i goes through the unchanged OWN+A check against i's two paragraphs (qread_own_alias.alias_facts); the kept
  facts not already in N's kept facts are added; today's program runs again on all 1,000 (G.program); where it now gives an
  answer, that answer replaces S1's fallback (miss_gate.final_answer). One round only.
Each lever is measured ALONE against 658; a combination with another lever needs its own plan.
Decision (D decides; base 658, official v1.1 alias EM):
  PASS        D net >= +20, D losses <= 10, and D net - N2 net >= +10
  FALSIFIED   D net <= +5, or D net - N2 net <= +5
  otherwise   INCONCLUSIVE
Integrity: stops unless the unchanged system gives 658 and no arm changes the answer of a question outside plan.json.
Mechanism (D, on the plan's questions; n = their number), after the count; gold facts by miss_count.has against the evidences:
  returned  = questions where D's read holds a gold fact (raw, before OWN+A); kept = the same after OWN+A
  changed   = questions whose final answer changed (normalised)
  returned >= 50 % of n and changed < returned / 2  -> "downstream": "OWN+A check" if kept < returned / 2, else "template chain
                                                       or program"
  returned < 20 % of n                               -> "not readable from that paragraph by this reader"
  otherwise                                          -> "between"
McNemar of D against N2 on right-after over the plan's questions: exact two-sided; fewer than 10 discordant pairs -> undetermined.
usage: pdr_score.py RT MODEL TABLE ITEMS_GATE READS_A1_GATE GATE_REF PDR_DIR OUT.json
       PDR_DIR holds plan.json and reads_D.jsonl, reads_N2.jsonl, reads_X.jsonl"""
import collections
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

NET_PASS, LOSS_MAX, NET_FALSE, OVER_PASS, OVER_FALSE, BASE = 20, 10, 5, 10, 5, 658
MIN_DISC, HIGH, LOW = 10, 0.5, 0.2
ARMS = ("D", "N2", "X")


# ---------- pure parts (tested in test_pdr.py) ----------
def outcome(net_d, losses_d, net_n2):
    if net_d <= NET_FALSE or net_d - net_n2 <= OVER_FALSE:
        return "FALSIFIED"
    return "PASS" if net_d >= NET_PASS and losses_d <= LOSS_MAX and net_d - net_n2 >= OVER_PASS else "INCONCLUSIVE"


def mcnemar(b, c):
    """exact two-sided McNemar p for discordant counts b, c; None below MIN_DISC pairs"""
    n = b + c
    if n < MIN_DISC:
        return None
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def mechanism(n, returned, kept, changed):
    if n == 0:
        return "no eligible question"
    if returned < LOW * n:
        return "not readable from that paragraph by this reader"
    if returned >= HIGH * n and changed * 2 < returned:
        return "downstream: OWN+A check" if kept * 2 < returned else "downstream: template chain or program"
    return "between"


def merged(kept, new):
    """N's kept facts plus the new kept facts not already there, in order"""
    out = [list(f) for f in kept]
    for f in new:
        if list(f) not in out:
            out.append(list(f))
    return out


# ---------- runtime part ----------
def main(rt_dir, model, table, items_p, r1, gate_ref, pdr_dir, out_p):
    import miss_count as M
    import miss_gate as MG
    import qread_own_alias as A
    import qread_score as G
    from pdr_items import walk
    from qread_rows import parse
    P, rt = MG.runtime(rt_dir, model)
    Q, L = P.Q, P.L
    A.load_table(table)
    items = {x["id"]: x for x in json.load(open(items_p))}
    ids = sorted(items)
    s1 = {q["id"]: tuple(q["S1"]) for q in json.load(open(gate_ref))["questions"]}
    R = G.jl(r1)
    D = Path(pdr_dir)
    plan = {r["qid"]: r for r in json.load(open(D / "plan.json"))}
    E = sorted(plan)
    kept = {i: A.alias_facts(Q, R[i]["raw"], items[i]["paras"]) for i in ids}

    def run(facts):
        n = G.program(P, rt, ids, facts)
        return {i: MG.final_answer(n[i], s1[i]) for i in ids}

    base = run(kept)
    before = {i: base[i][1] for i in ids}
    assert sum(before.values()) == BASE, "the system must give 658 right: stop"
    gold = lambda f, i: any(M.has(rt, L, Q, [(f[0], f[0], f[1], f[2])], *e) == "read" for e in rt.dev[i]["evidences"])  # noqa: E731
    rep, after = {}, {}
    for arm in ARMS:
        out = G.jl(D / f"reads_{arm}.jsonl")
        assert set(E) <= set(out), f"reads_{arm} miss plan questions: stop"
        new = {i: A.alias_facts(Q, out[i]["raw"], items[i]["paras"]) for i in E}
        fin = run({i: merged(kept[i], new[i]) if i in plan else kept[i] for i in ids})
        outside = [i for i in ids if i not in plan and fin[i] != base[i]]
        assert not outside, f"arm {arm} changed {len(outside)} questions outside the plan: stop"
        after[arm] = {i: fin[i][1] for i in ids}
        gains = sorted(i for i in E if after[arm][i] and not before[i])
        losses = sorted(i for i in E if before[i] and not after[arm][i])
        changed = [i for i in E if P.S.normalize_answer(fin[i][0]) != P.S.normalize_answer(base[i][0])]
        r_ = {"right_after": sum(after[arm].values()), "gains": len(gains), "losses": len(losses), "net": len(gains) - len(losses),
              "gain_ids": gains, "loss_ids": losses, "answers_changed": len(changed),
              "with_new_kept_fact": sum(bool(new[i]) and any(list(f) not in kept[i] for f in new[i]) for i in E)}
        if arm in ("D", "X"):
            rel = {i: plan[i]["x_relation"] if arm == "X" else plan[i]["relation"] for i in E}
            r_["returned_fact_of_asked_relation"] = sum(any(r == rel[i] and Q.norm(o) for _s, r, o in parse(out[i]["raw"])) for i in E)
        r_["gold_fact_raw"] = sum(any(gold(f, i) for f in parse(out[i]["raw"])) for i in E)
        r_["gold_fact_kept"] = sum(any(gold(f, i) for f in new[i]) for i in E)
        if arm == "D":
            fac = {i: merged(kept[i], new[i]) for i in E}
            still = 0
            for i in E:
                fev = P.S.anchor([{"title": t[0], "raw": "", "triples": [t]} for t in fac[i]])
                if "L1" in P.F or "L1s" in P.F:
                    fev = L.bind_titles(fev, [t for t, _ in rt.dev[i]["context"]], no_self="L1s" in P.F)
                a = walk(tuple(plan[i]["path"]), plan[i]["start"], fev, L.joins)
                still += a is not None
            r_["atom_still_missing_after_one_round"] = still
            r_["mechanism"] = mechanism(len(E), r_["gold_fact_raw"], r_["gold_fact_kept"], len(changed))
        rep[arm] = r_
    rep["outcome"] = outcome(rep["D"]["net"], rep["D"]["losses"], rep["N2"]["net"])
    b = sum(after["D"][i] and not after["N2"][i] for i in E)
    c = sum(after["N2"][i] and not after["D"][i] for i in E)
    rep["mcnemar_D_vs_N2"] = {"d_only": b, "n2_only": c, "p": mcnemar(b, c)}
    rep["right_before"], rep["plan_questions"] = BASE, len(E)
    rep["plan_questions_right_before"] = sum(before[i] for i in E)
    json.dump(rep, open(out_p, "w"), indent=1, ensure_ascii=False, sort_keys=True)
    print(json.dumps({"outcome": rep["outcome"], "D": {k: rep["D"][k] for k in ("gains", "losses", "net", "mechanism")},
                      "N2_net": rep["N2"]["net"], "X_net": rep["X"]["net"], "mcnemar": rep["mcnemar_D_vs_N2"]}, sort_keys=True))


if __name__ == "__main__":
    if len(sys.argv) != 9:
        print(__doc__)
        sys.exit(2)
    main(*sys.argv[1:])
