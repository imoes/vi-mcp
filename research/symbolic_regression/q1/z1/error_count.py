"""Z1 error count (PLAN_Z1_error_count.md): what the questions the levered 0.6B system (PREF + L1s+Bw+C+D) still gets wrong are lost to.
CPU only, no model. Development on a spent set.

  code  W RT SET OUT.json SHEET.txt   SET = fresh5 | fresh6. Classes every wrong question by the plan's rules; SHEET = the hand-read sheet.
  final OUT.json HAND.json            applies the hand labels and prints the totals before and after, and the plan's outcome.

HAND.json: [{"id": ..., "to": form|conversion|not_read|not_in_text|unclear|confirm, "reason": ...}]. Every form candidate needs an entry
("confirm", "unclear", or its next class); any other question may have one. Python needs clingo for `code`."""
import collections
import difflib
import json
import sys
from pathlib import Path

CLASSES = ["form", "conversion", "not_read", "not_in_text", "unclear"]
NEED = 31                              # 320 of 400 is 80 %; the levered 0.6B system has 289


def totals(classes):
    c = collections.Counter(classes)
    return {k: c[k] for k in CLASSES} | {"n": sum(c.values())}


def outcome(t):
    if t["form"] + t["conversion"] + t["unclear"] < NEED:
        return "BELOW"                 # code alone cannot reach 80 %
    return "REACHABLE" if t["form"] + t["conversion"] >= NEED else "UNDECIDED"


def final(out_p, hand_p):
    rows, hand = json.load(open(out_p))["questions"], {h["id"]: h for h in json.load(open(hand_p))}
    assert set(hand) <= {r["id"] for r in rows}, "hand label for a question outside the count"
    res, moves = [], []
    for r in rows:
        h = hand.get(r["id"])
        if r["class"] == "form":
            assert h, f"form candidate without a hand label: {r['id']}"
        c = r["class"] if h is None or h["to"] == "confirm" else h["to"]
        assert c in CLASSES, c
        res.append(c)
        if c != r["class"]:
            moves.append((r["id"], r["class"], c, h["reason"]))
    code, after = totals(r["class"] for r in rows), totals(res)
    by_type = collections.defaultdict(collections.Counter)
    for r, c in zip(rows, res):
        by_type[r["type"]][c] += 1
    a, b = outcome(code), outcome(after)
    print(json.dumps({"code_only": code, "after_hand": after, "by_type_after_hand": by_type, "outcome_code_only": a, "outcome_after_hand": b,
                      "outcome": b if a == b else "UNDECIDED", "hand_labels": len(hand), "moved": len(moves)}, indent=1))
    for m in moves:
        print("MOVED", *m, sep=" | ")


def code(w, rt_dir, name, out_p, sheet_p):
    w = Path(w).resolve()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.argv = ["z1_levers.py", "score", str(w), str(rt_dir)]
    import z1_levers as L
    Q, F = L.Q, set(L.FINAL)
    dev = {q["_id"]: q for q in json.load(open(w / f"dev_{name}_400.json"))}
    R, B = L.jl(w / f"read_{name}_r3r.jsonl"), L.jl(w / f"read_{name}_base.jsonl")
    order = list(R)
    assert set(order) == set(B) == set(dev)
    rt = L.Runtime()
    pref = rt.score(L.merged(dev, R, B, None, order, F), order, F)
    gold = rt.score({i: {"reads": [{"title": "gold", "raw": "", "triples": [list(t) for t in dev[i]["evidences"]]}]} for i in order}, order, F)
    wrong = [i for i in order if pref[i]["em_alias"] != 1]

    tok = lambda s: set(Q.norm(s).split()) - L.STOPW  # noqa: E731

    def same_obj(a, b):
        ta, tb = tok(a), tok(b)
        if ta and tb and (ta <= tb or tb <= ta):
            return True
        if Q.day(a) is not None and Q.day(a) == Q.day(b):
            return True
        return bool(({Q.norm(a)} | {Q.norm(x) for x in rt.den.get(a, [])}) & ({Q.norm(b)} | {Q.norm(x) for x in rt.den.get(b, [])}) - {""})

    def has(trip, s, p, o):
        """a read holds the gold fact: same relation, or the inverse kin relation; generous on purpose (an upper bound for code)"""
        for t, s2, p2, o2 in trip:
            subj = bool(tok(s) & (tok(s2) | tok(t)))
            if p2 == p and subj and same_obj(o, o2):
                return True
            inv = (p in ("spouse", "sibling") and p2 == p) or (p in ("father", "mother") and p2 == "child") or (p == "child" and p2 in ("father", "mother"))
            if inv and same_obj(s, o2) and same_obj(o, s2):
                return True
        return False

    def form_candidate(p, golds):
        a = Q.norm(p)
        if not a or a in ("yes", "no"):
            return False
        for g in golds:
            b = Q.norm(g)
            if b and b not in ("yes", "no"):
                ta, tb = tok(p), tok(g)
                if (ta and tb and (ta <= tb or tb <= ta)) or difflib.SequenceMatcher(None, a, b).ratio() >= 0.8:
                    return True
        return False

    def direction(p, golds):
        """is the closest accepted form shorter or longer than the prediction (token subset), or neither (spelling)"""
        kinds = {"shorter" if tok(g) < tok(p) else "longer" if tok(p) < tok(g) else "" for g in golds if tok(g)} - {""}
        return "both" if len(kinds) == 2 else kinds.pop() if kinds else "other"

    rows, sheet = [], []
    for i in wrong:
        q = dev[i]
        trip = [(rd["title"], s, p, o) for X in (R, B) for rd in X[i]["reads"] for s, p, o in rd["triples"]]
        paras = [(t, " " + Q.norm(t) + " " + Q.norm(" ".join(x) + " .") + " ") for t, x in q["context"]]

        def in_text(s, o):
            """the object's string occurs in a paragraph whose title shares a name token with the fact's subject (all paragraphs if none does)"""
            own = [v for t, v in paras if tok(s) & tok(t)] or [v for _t, v in paras]
            return any(f" {Q.norm(o)} " in v for v in own)
        miss = [e for e in q["evidences"] if not has(trip, *e)]
        if not miss:
            fact = "conversion"
        elif any(not in_text(s, o) for s, _p, o in miss):
            fact = "not_in_text"
        else:
            fact = "not_read"
        c = "form" if form_candidate(pref[i]["pred"], rt.golds[i]) else fact
        rows.append({"id": i, "type": q["type"], "class": c, "next": fact, "gold_facts_answer": gold[i]["em_alias"] == 1, "missing": miss,
                     "question": q["question"], "answer": q["answer"], "pred": pref[i]["pred"]})
        rels = {p for _s, p, _o in q["evidences"]} | (Q.BASE if q["type"] == "inference" else set())
        sheet += [f"\n=== {len(rows)} {i} [{q['type']}] class={c} next={fact} gold-facts-answer={'right' if gold[i]['em_alias'] == 1 else repr(gold[i]['pred'])}",
                  f" Q: {q['question']}", f" gold: {q['answer']} | pred: {pref[i]['pred']!r}", f" evidence: {q['evidences']}", f" missing: {miss}"]
        sheet += [f"   {n}: [{rd['title']}] {s} | {p} | {o}" for n, X in (("r3r", R), ("base", B)) for rd in X[i]["reads"] for s, p, o in rd["triples"] if p in rels]
        ms = {Q.norm(s) for s, _p, _o in miss}
        sheet += [f"   text [{t}]: {' '.join(x)}" for t, x in q["context"] if any(m and (m == Q.norm(t) or tok(m) & tok(t)) for m in ms)] if miss else []
    res = {"set": name, "wrong": len(wrong), "right": len(order) - len(wrong), "totals": totals(r["class"] for r in rows),
           "form_next": dict(collections.Counter(r["next"] for r in rows if r["class"] == "form")),
           "form_gold_is": dict(collections.Counter(direction(r["pred"], rt.golds[r["id"]]) for r in rows if r["class"] == "form")),
           "conversion_gold_facts_right": sum(r["class"] == "conversion" and r["gold_facts_answer"] for r in rows),
           "gold_facts_right_of_wrong": sum(r["gold_facts_answer"] for r in rows), "gold_facts_right_of_all": sum(v["em_alias"] == 1 for v in gold.values())}
    json.dump(res | {"questions": rows}, open(out_p, "w"), indent=1, ensure_ascii=False)
    open(sheet_p, "w").write("\n".join(sheet) + "\n")
    print(json.dumps(res | {"outcome_code_only": outcome(res["totals"])}, indent=1))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["code"] and len(a) == 6:
        code(*a[1:])
    elif a[:1] == ["final"] and len(a) == 3:
        final(*a[1:])
    else:
        print(__doc__); sys.exit(2)
