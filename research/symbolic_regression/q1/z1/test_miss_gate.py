"""python test_miss_gate.py: PLAN_Z1_miss_gate.md's rules on made-up data (no runtime, no labels of the gate)"""
import random

import miss_gate as G

norm = lambda s: s.lower().strip()  # noqa: E731

# the system's answer: N's if it gives one, else S1's
assert G.final_answer(("x", False), ("y", True)) == ("x", False)
assert G.final_answer(("", False), ("y", True)) == ("y", True)

# judge entries: A1's missed answer; A0's only if not the same question with the same answer; controls right in both
ids = [f"q{k}" for k in range(10)]
final = {"A0": {i: ("r", True) for i in ids}, "A1": {i: ("r", True) for i in ids}}
final["A0"]["q1"] = final["A1"]["q1"] = ("w", False)          # both missed, same answer: one entry
final["A0"]["q2"], final["A1"]["q2"] = ("u", False), ("v", False)  # both missed, different answers: two entries
final["A0"]["q3"] = ("u", False)                               # only A0 missed
final["A1"]["q4"] = ("", False)                                # only A1 missed
missed, control, entries = G.plan_items(ids, final, random.Random(0), norm, controls=3)
assert missed == {"A0": ["q1", "q2", "q3"], "A1": ["q1", "q2", "q4"]}
roles = sorted((i, r) for i, r, _g in entries if r != "control")
assert roles == [("q1", "A1"), ("q2", "A0"), ("q2", "A1"), ("q3", "A0"), ("q4", "A1")]
assert len(control) == 3 and not set(control) & {"q1", "q2", "q3", "q4"}

# labels: facts from the first entry (A1 before A0); A0 reuses A1's given label when it had no entry of its own
E = {"q1": [("j1", "A1")], "q2": [("j2", "A0"), ("j3", "A1")], "q3": [("j4", "A0")]}
J = {"j1": {"facts": ["stated", "stated"], "given": "different"}, "j2": {"facts": ["stated", "other"], "given": "part"},
     "j3": {"facts": ["stated", "stated"], "given": "different"}, "j4": {"facts": ["not_stated", "stated"], "given": "none"}}
assert G.labels_for("q1", "A0", E, J) == {"facts": ["stated", "stated"], "given": "different"}
assert G.labels_for("q2", "A0", E, J) == {"facts": ["stated", "stated"], "given": "part"}
assert G.labels_for("q3", "A0", E, J) == {"facts": ["not_stated", "stated"], "given": "none"}
assert G.labels_for("q9", "A1", E, J) is None

# read splits by code: a fact read but dropped by the check, or not read
assert G.sub_class("read", ["read", "missing"], ["read", "read"]) == "read_check"
assert G.sub_class("read", ["read", "missing"], ["read", "other value"]) == "read_reader"
assert G.sub_class("gold", ["read", "missing"], ["read", "read"]) == "gold"

# kappa
assert G.kappa([]) is None
assert G.kappa([("stated", "inferable"), ("not_stated", "other")]) == 1.0
assert abs(G.kappa([("stated", "stated"), ("stated", "not_stated"), ("not_stated", "not_stated"), ("not_stated", "stated")])) < 1e-9

# ranking: by size, ties within 10, text named first when it is the largest class
r = G.rank({"read_reader": 120, "gold": 115, "derivation": 40, "read_check": 12, "text": 70})
assert [c for c, _n, _w in r["order"]] == ["read_reader", "gold", "derivation", "read_check"]
assert r["ties"] == [["read_reader", "gold"]] and not r["text_is_largest"]
assert G.rank({"read_reader": 50, "gold": 20, "text": 90})["text_is_largest"]

# what makes the ranking meaningless
assert G.meaningless(340, 17, 4, 0.7, 100, 0.9, 30) == []
assert len(G.meaningless(340, 18, 5, 0.5, 100, 0.7, 30)) == 4
assert G.meaningless(340, 0, 0, 0.1, 29, 0.1, 19) == []         # too few shared facts or doubled questions: not used

# summarise: classes per arm with PLAN_Z1_miss's rule, shift between arms
Kq = {"q1": {"type": "inference", "gold_facts_answer": True, "final": {"A0": ["w", False], "A1": ["w", False]}, "n_answered": {"A0": True, "A1": False},
             "in_kept": {"A0": ["read", "missing"], "A1": ["read", "read"]}, "in_raw": {"A0": ["read", "read"], "A1": ["read", "read"]}},
      "q2": {"type": "compositional", "gold_facts_answer": False, "final": {"A0": ["u", False], "A1": ["v", False]}, "n_answered": {"A0": True, "A1": True},
             "in_kept": {"A0": ["read", "read"], "A1": ["read", "missing"]}, "in_raw": {"A0": ["read", "read"], "A1": ["read", "missing"]}},
      "q3": {"type": "inference", "gold_facts_answer": True, "final": {"A0": ["u", False], "A1": ["r", True]}, "n_answered": {"A0": True, "A1": True},
             "in_kept": {"A0": ["read", "read"], "A1": ["read", "read"]}, "in_raw": {"A0": ["read", "read"], "A1": ["read", "read"]}},
      "q4": {"type": "inference", "gold_facts_answer": True, "final": {"A0": ["r", True], "A1": ["", False]}, "n_answered": {"A0": True, "A1": False},
             "in_kept": {"A0": ["read", "read"], "A1": ["missing", "read"]}, "in_raw": {"A0": ["read", "read"], "A1": ["missing", "read"]}}}
E["q4"] = [("j5", "A1")]
J["j5"] = {"facts": ["stated", "stated"], "given": "none"}
lab = {a: {i: G.labels_for(i, a, E, J) for i in missed[a]} for a in G.ARMS}
s = G.summarise(missed, Kq, lab, {"q1": True})
assert s["A0"]["classes"] == {"read": 1, "gold": 1, "text": 1}        # q1 read (A0 kept lacks fact 2), q2 gold (other), q3 text
assert s["A0"]["lever_classes"] == {"read_check": 1, "gold": 1, "text": 1}
assert s["A1"]["classes"] == {"derivation": 1, "read": 2}             # q1 all kept; q2 a fact not kept (given different); q4 read
assert s["A1"]["lever_classes"] == {"derivation": 1, "read_reader": 2}
assert s["A1"]["missed"] == 3 and s["A1"]["n_no_answer_s1_missed"] == 2
assert s["shift"]["both_missed"] == 2 and s["shift"]["won_by_A1_by_A0_class"] == {"text": 1} and s["shift"]["lost_by_A1_by_A1_class"] == {"read": 1}
assert s["A1"]["ceilings"]["C1 blind strong reader"] == 1000 - 3 + 1
print("ok")
