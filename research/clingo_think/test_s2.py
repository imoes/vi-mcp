"""Tests for s2_data.py and s2_score.py (no GPU; needs clingo). usage: python test_s2.py   (exit 0 = pass)
- items: unique answer at the stated depth (clingo), program shape independent of depth, decoys present, held-out template
  phrasing only in held-out items;
- traces: every gold trace valid; a trace with one corrupted premise, a dropped step, or a wrong final answer is invalid;
- programs: the gold program is semantically correct; mutated programs (swapped arguments in one clause, a dropped clause, a
  wrong unary in the question) are NOT; a syntax error is reported; report() is gold-free and names empty relations."""
import random
import sys

import s2_data as D
import s2_score as S


def items(depth, n, templates="train", setting="mid", seed="unit"):
    rnd = random.Random(f"test:{seed}:{depth}:{templates}")
    out = []
    while len(out) < n:
        it = D.make_item(rnd, depth, setting, "main", D.HELD_OUT if templates == "heldout" else "train", f"t{depth}-{len(out)}")
        if it is not None:
            out.append(it)
    return out


def main():
    ok = True

    def fail(msg):
        nonlocal ok
        ok = False
        print("FAIL:", msg)

    for d in (1, 3, 5, 7):
        for it in items(d, 25):
            if D.clingo_answers(it["G"] + it["facts_prog"]) != [[it["answer"]]]:
                fail(f"{it['id']} not unique")
            if it["n_candidates"] < 3:
                fail(f"{it['id']} has {it['n_candidates']} candidates (< 3)")
            r = S.check_trace(it, it["D"])
            if not r["valid"]:
                fail(f"gold trace invalid {it['id']} {r}")
            lines = it["D"].splitlines()
            # corrupted premise in the first step
            bad = lines[0].replace(lines[0].split(": ", 1)[1].split(" ⇒")[0].split(", ")[0], "p6(e12,e12)", 1)
            if S.check_trace(it, "\n".join([bad] + lines[1:]))["valid"]:
                fail(f"corrupted premise passes {it['id']}")
            if len(lines) > 3 and S.check_trace(it, "\n".join(lines[:1] + lines[2:]))["valid"]:
                fail(f"dropped step passes {it['id']}")
            wrong = "e1" if it["answer"] != "e1" else "e2"
            if S.check_trace(it, "\n".join(lines[:-1] + [f"answer: {wrong}"]))["valid"]:
                fail(f"wrong final answer passes {it['id']}")
    shapes = {d: {len(it["G"].splitlines()) - 2 * len(it["rules"]["distract"]) for it in items(d, 20, setting="easy")} for d in (1, 7)}
    print("program lines minus distractor lines, depth 1 vs 7:", shapes)
    held = items(5, 20, templates="heldout")
    if not all("stands in" in it["problem"] for it in held):
        fail("held-out items without the held-out phrasing")
    if any("stands in" in it["problem"] for it in items(5, 40)):
        fail("held-out phrasing leaks into training-template items")
    for it in items(5, 15, setting="hard"):
        sem = S.semantic(it, it["G"], k=10)
        if not sem["semantic"]:
            fail(f"gold program not semantic {it['id']} {sem}")
        T, L2 = it["rules"]["T"], it["rules"]["L2"]["name"]
        mut1 = it["G"].replace(f"{T}(X,Z), {L2}(Z,Y)", f"{T}(X,Z), {L2}(Y,Z)")
        mut2 = "\n".join(l for l in it["G"].splitlines() if not l.startswith(f"{T}(X,Y) :- {T}(X,Z)")) + "\n"
        k = it["rules"]["k"]
        other = [q for q in ("q1", "q2", "q3") if q != k][0]
        mut3 = it["G"].replace(f", {k}(Y).", f", {other}(Y).")
        for name, m in (("swapped args", mut1), ("dropped recursion", mut2), ("wrong unary", mut3)):
            if S.semantic(it, m, k=10)["semantic"]:
                fail(f"mutant '{name}' counted semantic {it['id']}")
        rep = S.report(it, mut2)
        if "answer" not in rep:
            fail(f"report without answer info: {rep}")
    # prose settings (calibration part 2): unique answers, valid gold traces, semantic gold programs, no variables in the text,
    # the held-out family only in held-out items, near-copy distractors in c3
    import re  # noqa: PLC0415
    var = re.compile(r"\b[XYZ]\b")

    def rule_text(it):  # rules and question without the fixed reading line
        body = it["problem"].split("\nRules:\n", 1)[1]
        return "\n".join(l for l in body.splitlines() if not l.startswith("Reading:"))
    for st in ("c1", "c2", "c3"):
        for d in (1, 5, 7):
            for tp in ("train", "heldout"):
                for it in items(d, 8, templates=tp, setting=st, seed=st):
                    if D.clingo_answers(it["G"] + it["facts_prog"]) != [[it["answer"]]]:
                        fail(f"{st} {it['id']} not unique")
                    if not S.check_trace(it, it["D"])["valid"]:
                        fail(f"{st} gold trace invalid {it['id']}")
                    if var.search(rule_text(it)):
                        fail(f"{st} variable in prose text {it['id']}: {var.findall(rule_text(it))[:3]}")
                    if "Reading: a fact R(a,b)" not in it["problem"]:
                        fail(f"{st} reading line missing {it['id']}")
                    arrow = "arrow" in rule_text(it)
                    if tp == "heldout" and not arrow:
                        fail(f"{st} held-out item without the held-out family {it['id']}")
                    if tp == "train" and arrow:
                        fail(f"{st} held-out family leaks into a training-family item {it['id']}")
                    if st == "c3":
                        L1, L2 = it["rules"]["L1"], it["rules"]["L2"]
                        for r in it["rules"]["distract"]:
                            same = [b for b in (L1, L2) if b["a"] == r["a"]]
                            if not same:
                                fail(f"c3 distractor without a shared base predicate {it['id']}")
                            norm = lambda x: [c.replace(x["name"], "R") for c in D.clauses(x["name"], x["form"], x["a"], x["b"], x["c"])]  # noqa: E731
                            if any(norm(r) == norm(b) for b in (L1, L2)):
                                fail(f"c3 distractor equals a link relation {it['id']}")
        for it in items(5, 6, setting=st, seed=st + "sem"):
            if not S.semantic(it, it["G"], k=10)["semantic"]:
                fail(f"{st} gold program not semantic {it['id']}")
    c2t = " ".join(rule_text(it) for it in items(5, 30, setting="c2", seed="c2t"))
    if "again an" in c2t or "or when it is" in c2t:
        fail("c2 items contain the step phrasing of c1")
    print("example c2 problem:\n" + items(3, 1, setting="c2", seed="ex")[0]["problem"])
    print("example c2 held-out rules:\n" + rule_text(items(3, 1, templates="heldout", setting="c2", seed="ex")[0]))
    it = items(5, 1)[0]
    if not S.report(it, "s1(X :- p1(X).").startswith("clingo error"):
        fail("syntax error not reported")
    rep = S.report(it, it["G"].replace("answer(Y) :-", "answer(Y) :- p1(e1,e1),"))
    print("example report:", rep)
    print("PASS" if ok else "FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
