"""self-test of the question-aware reader's code, no model:  test_qread.py"""
import qread_rows as W
import qread_score as S


class Q:
    @staticmethod
    def norm(s):
        import q1norm
        return q1norm.norm(s)


import re  # noqa: E402
import sys  # noqa: E402
import types  # noqa: E402
m = types.ModuleType("q1norm")
m.norm = lambda s: re.sub(r"[^a-z0-9]+", " ", re.sub(r"\s*\([^)]*\)\s*$", "", s.lower())).strip()   # as q1_oracle.norm, without the accent step
sys.modules["q1norm"] = m
tr = [["X Film", "director", "Ann Lee"], ["Ann Lee", "place of birth", "Rome, Italy"]]
assert W.parse(W.lines(tr)) == tr and W.lines(tr).split("\n")[1] == 'place_of_birth("Ann Lee", "Rome, Italy").'
assert W.parse('likes("a", "b").') == []
p = W.prompt("Where was the director of X Film born?", [("X Film", "X Film was directed by Ann Lee."), ("Ann Lee", "Ann Lee was born in Rome, Italy (1900).")])
assert p.startswith("Text:\nX Film: X Film was directed") and "\n\nQuestion: Where was the director of X Film born?\n\nWrite the two facts" in p
paras = [("X Film", "X Film was directed by Ann Lee."), ("Ann Lee", "Ann Lee was born in Rome, Italy (1900).")]
assert S.facts(Q, W.lines(tr), paras) == tr
assert S.facts(Q, W.lines([tr[0], ["Ann Lee", "place of birth", "Paris"]]), paras) == tr[:1]                # not in the paragraphs: dropped
assert len(S.facts(Q, W.lines([["Ann Lee", "place of birth", "Paris"]]), [], ground=False)) == 1
assert [S.outcome(*x) for x in ((660, 1000), (659, 1000), (900, 999))] == ["PASS", "STOP", "UNDETERMINED"]
assert S.bars(30, 10, 20, 80, 40) == {"a": True, "b": True, "c": True} and S.bars(30, 11, 21, 80, 41) == {"a": False, "b": False, "c": False} and S.bars(19, 0, 0, 1, 0)["a"] is None
x = {"context": [["B", ["b."]], ["Z", ["z."]], ["A", ["a.", "a2."]]], "supporting_facts": [["A", 0], ["B", 0]]}
assert W.gold_paras(x) == [("B", "b."), ("A", "a. a2.")]
print("test_qread ok")
