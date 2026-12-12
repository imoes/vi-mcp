"""Rules of fresh7.py on invented numbers. usage: python test_fresh7.py"""
import fresh7 as F


def case(**k):
    d = dict(new=30, new_right=20, p=0.001, r=1.0) | k
    return F.outcome({"S": {"new_answers": d["new"], "new_answers_right": d["new_right"]}}, 800, {"r3r": d["r"], "base": 1.0}, d["p"])


assert case() == "PASS"
assert case(p=0.05) == "FAIL" and case(p=0.049) == "PASS"
assert case(new_right=14) == "GUESS" and case(new_right=15) == "PASS" and case(p=0.2, new_right=1) == "FAIL"
assert case(r=0.94) == "UNDETERMINED" and case(r=0.95) == "PASS"
pred = {"L": {1: ["", 0], 2: ["a", 1], 3: ["b", 0], 4: ["", 0]}, "S": {1: ["x", 1], 2: ["a", 1], 3: ["b", 0], 4: ["y", 0]}}
t = F.table(pred, [1, 2, 3, 4])["S"]
assert (t["right"], t["wrong"], t["none"], t["gained"], t["lost"], t["new_answers"], t["new_answers_right"]) == (2, 2, 0, 1, 0, 2, 1)
print("ok")
