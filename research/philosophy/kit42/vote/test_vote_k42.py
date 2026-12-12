"""Tests for vote_k42.py. Synthetic ballots, plus one check on real answers of the known set T: eight copies of ONE reader must give
that reader's own facts_exact with copies removed (dedupe_c7). No vote of different readers is run on real answers, and N is not read.

usage: test_vote_k42.py PKG_1_2_0.py EVAL_T.jsonl ANSWERS_T.jsonl [...]"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(HERE.parents[1] / "kit41" / "c7"))
import dedupe_c7 as D  # noqa: E402
import vote_k42 as V  # noqa: E402

A, B, C = "line(x,pos,s1)", "line(x,neg,s1)", "verified(s1,y)"
done = 0


def ok(cond, what):
    global done
    assert cond, what
    done += 1


def ans(block, finish="block_end"):
    return {"tuned": f"Facts:\n{block}\nStatements: s1", "tuned_finish": finish}


def kept(answers, need=5):
    return dict(V.S.atoms_of(V.vote(answers, need)[0]))


yes, no, blank = ans(f"[1] {A}"), ans(f"[1] {B}"), ans("[1] unknown")
ok(kept([yes] * 5 + [no] * 3) == {A: 1}, "five of eight")
ok(kept([yes] * 4 + [no] * 4) == {}, "a tie keeps neither")
ok(V.vote([yes] * 4 + [no] * 4, 5)[1] == 2, "both tied facts are one vote short")
ok(kept([yes] * 4 + [blank] * 4) == {}, "four of eight is not enough when the others write unknown")
ok(kept([yes] * 5 + [blank] * 3) == {A: 1}, "unknown is no vote, not a vote against")
twice = ans(f"[1] {A}, {A}")
ok(kept([twice] * 4 + [blank] * 4) == {}, "a fact written twice on a line is one vote")
ok(kept([twice] * 5 + [blank] * 3) == {A: 1}, "and it is kept once")
ok(kept([ans(f"[1] {A}\n[1] {A}")] * 4 + [blank] * 4) == {}, "a repeated line number is one line")
short = ans("[2] unknown")
ok(kept([yes] * 4 + [short] * 4) == {} and kept([yes] * 5 + [short] * 3) == {A: 1}, "a line only some readers wrote: same threshold")
ok(kept([yes] * 4 + [ans(f"[1] {A}", "budget")] * 4) == {}, "a budget answer casts no vote")
ok(kept([yes] * 5 + [ans(f"[1] {B}", "budget"), None, None]) == {A: 1}, "missing answers cast no vote; the threshold stays 5")
ok(kept([yes] * 4 + [None] * 4) == {}, "the threshold does not shrink with missing answers")
ok(kept([ans(f"[1] {A}", "stop")] * 5 + [no] * 3) == {A: 1}, "stop counts like block_end")
ok(kept([yes] * 4 + [ans(f"[2] {A}")] * 4) == {}, "votes on different lines do not add up")
ok(kept([ans(f"[1] {A}\n[2] {A}")] * 8) == {A: 2}, "kept on two lines: stays twice")
ok(kept([ans(f"[1] {A}, {C}")] * 5 + [yes] * 3) == {A: 1, C: 1}, "two facts on a line are voted apart")
ok(kept([ans(f"[1] {A}, {C}")] * 4 + [yes] * 4) == {A: 1}, "and can split")
ok(kept([ans(f"[1] {A}\n[9] {C}")] * 8) == {A: 1, C: 1}, "a line number without a sentence is a line like any other")
loose = {"tuned": f"Facts:\n{A}\n[2] {C}\nStatements: s1", "tuned_finish": "block_end"}
ok(kept([loose] * 8) == {C: 1} and V.outside(loose) == 1, "a fact on no numbered line casts no vote and is counted")
ok(kept([{"tuned": f"Facts:\n[1] unknown\nStatements: s1\n[1] {A}", "tuned_finish": "stop"}] * 8) == {}, "nothing after Statements counts")
ok(kept([ans("[1] line(x, pos, s1)")] * 3 + [yes] * 2 + [no] * 3) == {A: 1}, "spaces do not split a fact")
ok(kept([yes] * 3 + [no], 3) == {A: 1} and kept([yes] * 2 + [no] * 2, 3) == {} and kept([yes, yes, no], 2) == {A: 1}, "3 of 4, 2 of 3")
ok([V.reading(n).split(":")[0] for n in (136, 135, 110, 109, 0)] ==
   ["usable"] + ["run noise is a large part of N's errors"] * 2 + ["most readers make the remaining errors together"] * 2, "reading borders")
ok(V.VOTES["all eight (decides)"] == (tuple(V.READERS), 5) and len(V.READERS) == 8, "eight readers, five votes")
try:
    V.pinned(__file__, "0" * 64)
    ok(False, "a wrong sha must be refused")
except SystemExit as e:
    ok(e.code == 3, "exit 3")

pkg, items = V.S.K36.load_pkg(sys.argv[1]), list(V.S.load(sys.argv[2]))
for path in sys.argv[3:]:
    one = {a["id"]: a for a in V.S.load(path)}
    res = V.run(pkg, items, {r: one for r in V.READERS})
    want = sum(D.dedup(x, one[x["id"]]["tuned"])[1] for x in items)
    strict = sum(V.exact(x, one[x["id"]]["tuned"]) for x in items)
    ok(all(v["facts_exact"] == want for v in res["votes"].values()), f"{Path(path).name}: copies of one reader")
    h = res["items_by_number_of_readers_right"]
    ok(h["8"] == strict and h["0"] == len(items) - strict and sum(h.values()) == len(items), "histogram")
    half = {r: (one if k < 4 else {}) for k, r in enumerate(V.READERS)}
    ok(V.run(pkg, items, half)["votes"]["all eight (decides)"]["facts_exact"] == 0, "four ballots of eight keep nothing")
print(f"ALL OK ({done} checks)")
