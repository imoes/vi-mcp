"""Z1: what the system A1 + OWN+A (S1 where N gives no answer) loses on the 1,000 gate questions, next to A0 + OWN+A
(PLAN_Z1_miss_gate.md). CPU, spent sets, the existing reads; exploratory, decides nothing but the order of the next drafts.
The classes and their order are PLAN_Z1_miss.md's, unchanged (miss_count.classify); the labels come from the same two
instructions (miss_instr_answer.md, miss_instr_judge.md), unchanged.

  prep  RT MODEL TABLE ITEMS_GATE READS_A0_GATE READS_A1_GATE GATE_REF OUTDIR DEV.json ...
        answer/part_NN.json  one item per question: question + gold paragraphs             (blind answerer)
        judge/part_NN.json   one item per (question, missed answer): + gold answer, gold facts, that answer (judge)
        key.json             numbers -> ids and roles; per question the code's findings      (for nobody until all labels are in)
  final OUTDIR RT MODEL OLD_MISS_DIR
        reads OUTDIR/answers.json and OUTDIR/judge.json (the labellers' files joined), applies the rule, writes miss_gate.json
Python needs clingo (and the runtime of ask_pipeline.py); no model is loaded."""
import collections
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import miss_count as M  # noqa: E402

SEED, CONTROLS, PART = "z1-miss-gate-2026-12-10", 40, 55
ARMS = ("A0", "A1")
EXPECT = {"A0": 653, "A1": 658}          # right of 1,000 with OWN+A and S1, from the recounted OUT 8c1942ff (beside_with_OWN+A lines)
# what makes the ranking meaningless (PLAN §5)
MAX_UNCLEAR, MAX_CTL_MISSING, MIN_KAPPA, MIN_SHARED, MIN_DUP_AGREE, MIN_DUPS, TIE = 0.05, 4, 0.61, 30, 0.80, 20, 10
LEVER = {"read_check": "widen the code check OWN+A (binding, aliases): a gold fact N read was dropped by the check",
         "read_reader": "the reader (lever 4: ask hop 2 with the bound name; training): N did not read a gold fact",
         "derivation": "program and relation mapping: N kept every gold fact",
         "gold": "answer form: the answer is right in another form or level, or the text gives another value"}


# ---------- pure parts (tested in test_miss_gate.py) ----------
def final_answer(n_ans, s1):
    """the system's answer: N's if it gives one, else S1's; each (pred, right)"""
    return tuple(n_ans) if n_ans[0] else tuple(s1)


def plan_items(ids, final, rnd, norm, controls=CONTROLS):
    """final[arm][id] = (pred, right). Judge entries (id, role, given): one for A1's missed answer; one for A0's missed answer
    unless A1 missed the same question with the same normalised answer; controls right in both arms (role "control")."""
    missed = {a: sorted(i for i in ids if not final[a][i][1]) for a in ARMS}
    m0, m1 = set(missed["A0"]), set(missed["A1"])
    entries = []
    for i in sorted(m0 | m1):
        if i in m1:
            entries.append((i, "A1", final["A1"][i][0]))
        if i in m0 and not (i in m1 and norm(final["A0"][i][0]) == norm(final["A1"][i][0])):
            entries.append((i, "A0", final["A0"][i][0]))
    control = rnd.sample(sorted(i for i in ids if final["A0"][i][1] and final["A1"][i][1]), controls)
    entries += [(i, "control", final["A1"][i][0]) for i in control]
    rnd.shuffle(entries)
    return missed, control, entries


def labels_for(i, arm, entries_by_id, J):
    """fact labels of question i (from its first judge entry in the order A1, A0, control) and the given label for arm's answer
    (its own entry, else A1's when A0's answer was the same)"""
    E = entries_by_id.get(i, [])
    first = next((n for role in ("A1", "A0", "control") for n, r in E if r == role), None)
    own = next((n for n, r in E if r == arm), None) or next((n for n, r in E if r == "A1"), None)
    if first is None or own is None or first not in J or own not in J:
        return None
    return {"facts": J[first].get("facts"), "given": J[own].get("given")}


def sub_class(cls, in_kept, in_raw):
    """read splits by code: a gold fact the check dropped (read in N's grounded facts, not among the kept) or the reader's"""
    if cls != "read":
        return cls
    return "read_check" if any(k != "read" and r == "read" for k, r in zip(in_kept, in_raw)) else "read_reader"


def kappa(pairs):
    """Cohen's kappa, binary: stated or inferable against other or not_stated"""
    b = [(x in ("stated", "inferable"), y in ("stated", "inferable")) for x, y in pairs]
    n = len(b)
    if not n:
        return None
    po = sum(x == y for x, y in b) / n
    px, py = sum(x for x, _ in b) / n, sum(y for _, y in b) / n
    pe = px * py + (1 - px) * (1 - py)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def rank(counts):
    """lever classes by size (A1); neighbours within TIE questions are a tie; text named first if it is the largest class"""
    order = sorted(LEVER, key=lambda c: (-counts.get(c, 0), c))
    ties = [[a, b] for a, b in zip(order, order[1:]) if counts.get(a, 0) - counts.get(b, 0) < TIE]
    text_first = counts.get("text", 0) > max(counts.get(c, 0) for c in LEVER)
    return {"order": [[c, counts.get(c, 0), LEVER[c]] for c in order], "ties": ties, "text_is_largest": text_first}


def meaningless(n_missed, n_unclear, ctl_missing, kap, shared, dup_agree, dups):
    """PLAN §5: any reason makes the ranking not meaningful; the counts are still reported"""
    r = []
    if n_unclear > MAX_UNCLEAR * n_missed:
        r.append(f"unclear {n_unclear} > {MAX_UNCLEAR:.0%} of {n_missed}")
    if ctl_missing > MAX_CTL_MISSING:
        r.append(f"judge calls a fact other/not_stated in {ctl_missing} of the controls (> {MAX_CTL_MISSING})")
    if shared >= MIN_SHARED and kap is not None and kap < MIN_KAPPA:
        r.append(f"kappa against the earlier judge {kap:.3f} < {MIN_KAPPA} on {shared} shared facts")
    if dups >= MIN_DUPS and dup_agree is not None and dup_agree < MIN_DUP_AGREE:
        r.append(f"the judge agrees with itself on {dup_agree:.1%} of the facts of {dups} doubled questions (< {MIN_DUP_AGREE:.0%})")
    return r


def summarise(missed, Kq, lab, blind):
    """per arm: classes, sub-classes, by type, N answered or S1, ceilings; Kq[id] the code's findings, lab[arm][id] labels, blind[id] bool"""
    C = collections.Counter
    out = {}
    for a in ARMS:
        rows = []
        for i in missed[a]:
            k = Kq[i]
            kk = {"pred": k["final"][a][0], "in_final": k["in_kept"][a]}
            cls = M.classify(kk, lab[a].get(i))
            rows.append({"id": i, "type": k["type"], "cls": cls, "sub": sub_class(cls, k["in_kept"][a], k["in_raw"][a]),
                         "n_answered": k["n_answered"][a], "blind": blind.get(i, False), "gold_facts_answer": k["gold_facts_answer"],
                         "sup": bool(lab[a].get(i)) and bool((lab[a][i] or {}).get("facts")) and all(f in ("stated", "inferable") for f in lab[a][i]["facts"])})
        base = 1000 - len(missed[a])
        out[a] = {"missed": len(rows), "classes": dict(C(r["cls"] for r in rows)), "lever_classes": dict(C(r["sub"] for r in rows)),
                  "by_type": {t: dict(C(r["cls"] for r in rows if r["type"] == t)) for t in sorted({r["type"] for r in rows})},
                  "n_answered_wrong": sum(r["n_answered"] for r in rows), "n_no_answer_s1_missed": sum(not r["n_answered"] for r in rows),
                  "blind_right_by_class": dict(C(r["cls"] for r in rows if r["blind"])),
                  "ceilings": {"C1 blind strong reader": base + sum(r["blind"] for r in rows), "C2 text states or implies every fact": base + sum(r["sup"] for r in rows),
                               "C3 = C2 and the program is right on the gold facts": base + sum(r["sup"] and r["gold_facts_answer"] for r in rows)},
                  "rows": rows}
    by = {a: {r["id"]: r["cls"] for r in out[a]["rows"]} for a in ARMS}
    both = sorted(set(by["A0"]) & set(by["A1"]))
    out["shift"] = {"both_missed": len(both), "A0_to_A1": dict(C(f"{by['A0'][i]} -> {by['A1'][i]}" for i in both)),
                    "won_by_A1_by_A0_class": dict(C(by["A0"][i] for i in set(by["A0"]) - set(by["A1"]))),
                    "lost_by_A1_by_A1_class": dict(C(by["A1"][i] for i in set(by["A1"]) - set(by["A0"])))}
    return out


# ---------- runtime parts ----------
def runtime(rt_dir, model):
    sys.argv = ["ask_pipeline.py", "x", "x", "x", rt_dir, "qread", model, "x", "x"]
    import ask_pipeline as P
    return P, P.L.Runtime()


def has_all(rt, L, Q, facts, ev):
    return [M.has(rt, L, Q, [(s, s, r, o) for s, r, o in facts], *e) for e in ev]


def prep(rt_dir, model, table, items_p, r0, r1, gate_ref, outdir, *dev_ps):
    import qread_own_alias as A
    import qread_score as G
    P, rt = runtime(rt_dir, model)
    Q, L = P.Q, P.L
    A.load_table(table)
    items = {i["id"]: i for i in json.load(open(items_p))}
    ids = sorted(items)
    dev = {x["_id"]: x for p in dev_ps for x in json.load(open(p)) if x["type"] in ("compositional", "inference")}
    assert set(ids) == set(dev) and len(ids) == 1000, f"gate ids {len(ids)} vs chain ids of the dev files {len(dev)}"
    s1 = {q["id"]: tuple(q["S1"]) for q in json.load(open(gate_ref))["questions"]}
    reads = {"A0": G.jl(r0), "A1": G.jl(r1)}
    kept = {a: {i: A.alias_facts(Q, reads[a][i]["raw"], items[i]["paras"]) for i in ids} for a in ARMS}
    raw = {a: {i: G.facts(Q, reads[a][i]["raw"], items[i]["paras"]) for i in ids} for a in ARMS}
    nans = {a: G.program(P, rt, ids, kept[a]) for a in ARMS}
    final = {a: {i: final_answer(nans[a][i], s1[i]) for i in ids} for a in ARMS}
    got = {a: sum(final[a][i][1] for i in ids) for a in ARMS}
    assert got == EXPECT, f"right with OWN+A and S1 {got}, expected {EXPECT}: stop"
    gfa = G.program(P, rt, ids, {i: [list(e) for e in dev[i]["evidences"]] for i in ids})
    missed, control, entries = plan_items(ids, final, random.Random(SEED), P.S.normalize_answer)
    qs = sorted({i for i, _r, _g in entries})
    rnd = random.Random(SEED + "-answer")
    aq = qs[:]
    rnd.shuffle(aq)
    out = Path(outdir).resolve()
    (out / "answer").mkdir(parents=True, exist_ok=True)
    (out / "judge").mkdir(parents=True, exist_ok=True)
    para = lambda i: [{"title": t, "text": x} for t, x in items[i]["paras"]]  # noqa: E731
    A_items = [{"n": f"a{n:03d}", "question": items[i]["question"], "paragraphs": para(i)} for n, i in enumerate(aq, 1)]
    J_items = [{"n": f"j{n:03d}", "question": items[i]["question"], "paragraphs": para(i), "expected_answer": dev[i]["answer"],
                "facts": dev[i]["evidences"], "given_answer": g} for n, (i, _r, g) in enumerate(entries, 1)]
    for sub, V in (("answer", A_items), ("judge", J_items)):
        for p in range(0, len(V), PART):
            json.dump(V[p:p + PART], open(out / sub / f"part_{p // PART + 1:02d}.json", "w"), indent=1, ensure_ascii=False)
    K = {"answer": {a["n"]: i for a, i in zip(A_items, aq)},
         "judge": {j["n"]: {"id": i, "role": r} for j, (i, r, _g) in zip(J_items, entries)},
         "missed": missed, "control": control,
         "q": {i: {"type": items[i]["type"], "gold": dev[i]["answer"], "gold_facts_answer": gfa[i][1],
                   "final": {a: list(final[a][i]) for a in ARMS}, "n_answered": {a: bool(nans[a][i][0]) for a in ARMS},
                   "in_kept": {a: has_all(rt, L, Q, kept[a][i], dev[i]["evidences"]) for a in ARMS},
                   "in_raw": {a: has_all(rt, L, Q, raw[a][i], dev[i]["evidences"]) for a in ARMS}} for i in qs}}
    json.dump(K, open(out / "key.json", "w"), indent=1, ensure_ascii=False)
    print({"missed": {a: len(missed[a]) for a in ARMS}, "questions": len(qs), "answer_items": len(A_items), "judge_items": len(J_items),
           "parts": {s: -(-len(V) // PART) for s, V in (("answer", A_items), ("judge", J_items))}})


def final(outdir, rt_dir, model, old_dir):
    import qread_score as G
    P, rt = runtime(rt_dir, model)
    out = Path(outdir).resolve()
    K = json.load(open(out / "key.json"))
    J = {r["n"]: r for r in json.load(open(out / "judge.json"))}
    Aans = {K["answer"][r["n"]]: r.get("answer", "") for r in json.load(open(out / "answers.json")) if r.get("n") in K["answer"]}
    blind = {i: bool(a) and G.em(P, rt, i, a) for i, a in Aans.items()}
    E = collections.defaultdict(list)
    for n, v in sorted(K["judge"].items()):
        E[v["id"]].append((n, v["role"]))
    lab = {a: {i: labels_for(i, a, E, J) for i in K["missed"][a]} for a in ARMS}
    res = summarise(K["missed"], K["q"], lab, blind)
    # controls: the judge calls a fact other or not_stated
    ctl = [labels_for(i, "control", E, J) for i in K["control"]]
    ctl_missing = sum(1 for c in ctl if c and any(f in ("other", "not_stated") for f in (c["facts"] or [])))
    # the judge against itself on doubled questions (A1 and A0 entries of one question)
    dup = [(E[i], i) for i in E if sum(r in ARMS for _n, r in E[i]) == 2]
    dpairs = [(x, y) for e, _i in dup for x, y in zip(J.get(e[0][0], {}).get("facts") or [], J.get(e[1][0], {}).get("facts") or [])]
    dup_agree = sum(x == y for x, y in dpairs) / len(dpairs) if dpairs else None
    # the judge against the earlier judge of PLAN_Z1_miss (fresh7) on shared questions
    old_key, old_j = json.load(open(Path(old_dir) / "key.json")), {r["n"]: r for r in json.load(open(Path(old_dir) / "judge.json"))}
    old = {v["id"]: old_j[n]["facts"] for n, v in old_key.items() if n in old_j and isinstance(old_j[n].get("facts"), list)}
    new = {i: (labels_for(i, "A1", E, J) or labels_for(i, "A0", E, J) or labels_for(i, "control", E, J) or {}).get("facts") for i in E}
    spairs = [(x, y) for i in sorted(set(old) & set(new)) if isinstance(new[i], list) and len(new[i]) == len(old[i]) for x, y in zip(old[i], new[i])]
    kap = kappa(spairs)
    a1 = res["A1"]
    why = meaningless(a1["missed"], a1["classes"].get("unclear", 0), ctl_missing, kap, len(spairs), dup_agree, len(dup))
    old_miss = json.load(open(Path(old_dir) / "miss.json"))
    rep = {"A0": {k: v for k, v in res["A0"].items() if k != "rows"}, "A1": {k: v for k, v in a1.items() if k != "rows"}, "shift": res["shift"],
           "ranking_A1": rank(a1["lever_classes"]), "meaningless": why, "ranking_meaningful": not why,
           "checks": {"controls": len(ctl), "controls_fact_other_or_not_stated": ctl_missing, "controls_blind_right": sum(blind.get(i, False) for i in K["control"]),
                      "doubled_questions": len(dup), "self_agreement_facts": dup_agree, "shared_with_earlier_judge_facts": len(spairs), "kappa_earlier_judge": kap},
           "earlier_RESULT_Z1_miss_S1_fresh7": {"missed": old_miss["missed"], "classes": old_miss["classes"]}}
    json.dump(rep | {"rows": {a: res[a]["rows"] for a in ARMS}}, open(out / "miss_gate.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["prep"] and len(a) >= 10:
        prep(*a[1:])
    elif a[:1] == ["final"] and len(a) == 5:
        final(*a[1:])
    else:
        print(__doc__)
        sys.exit(2)
