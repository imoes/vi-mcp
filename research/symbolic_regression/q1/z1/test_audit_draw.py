"""Synthetic tests for audit_draw.py (no Z1 data): EM with aliases, strata, deterministic drawing, and a sheet that shows no
verdict, stratum, label or id."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_draw as D  # noqa: E402

assert D.normalize_answer("The  Queen's, Ball!") == "queens ball"
assert D.em("Sofia of Spain", ["Queen Sofia of Spain", "Sofia of Spain"])
assert not D.em("Sofia", ["Queen Sofia of Spain"])

ids = [f"q{k:02d}" for k in range(30)]
answers = {i: ("gold" if k < 10 else ("" if k == 29 else f"x{k}")) for k, i in enumerate(ids)}
golds = {i: ["gold", "alias"] for i in ids}
missed = [i for k, i in enumerate(ids) if k >= 10]
labels = {i: {"given": ("same" if k < 18 else "part" if k < 22 else "different"), "facts": (["other"] if k == 17 else ["stated"])}
          for k, i in enumerate(ids)}
right, st = D.classify(ids, answers, golds, missed, labels.get)
assert sum(right.values()) == 10
assert [st[f"q{k:02d}"] for k in (0, 10, 17, 18, 22, 29)] == ["H", "S", "R", "L", "R", None]
q = {"S": 3, "L": 2, "R": 2, "H": 2}
a, b = D.draw(st, q), D.draw(st, q)
assert a == b and len(a) == 9 and len(set(a)) == 9
assert "q29" not in a
try:
    D.draw(st, {"L": 99})
    raise AssertionError("an undersized stratum must stop")
except SystemExit:
    pass
try:
    D.classify(ids, answers, golds, missed[:-1], labels.get)
    raise AssertionError("misses that differ from the judge study must stop")
except SystemExit:
    pass
s = D.sheet(a, {i: f"question {i}?" for i in ids}, golds, answers)
for bad in ("stratum", "same", "part", "different", "EM", "judge", "A1", "q0", "q1", "q2"):
    assert bad not in s.replace("question q", "question X").split("**Anleitung**")[1].replace("Gold fraglich", ""), bad
assert s.count("Urteil:") == 9
print("test_audit_draw: all checks passed")
