"""Z1 research, fresh6: the union of every stored system, and how the named ideas add up. CPU only, no model. Post hoc, descriptive.
usage: union_fresh6.py W6 RT ASKBACK6.json BT6.json HAND.json EC.json"""
import json
import sys
from pathlib import Path

W, RTD, AB, BT, HAND, EC = sys.argv[1:7]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.argv = ["z1_levers.py", "score", W, RTD]
import z1_levers as L  # noqa: E402

dev, R, B, ids, order = L.fresh_inputs(Path(W).resolve())
T = L.jl(Path(W) / "teacher8_P0.jsonl")
rt = L.Runtime()
E = L.EMPTY


def cat(*xs):
    return {i: {"reads": [r for x in xs for r in x[i]["reads"]]} for i in ids}


def pf(a, b):
    return {i: L.pref(a[i], b[i], dev[i], set()) for i in ids}


arms = {"R3r": R, "base": B, "teacher 8B": T, "union R3r+base": cat(R, B), "PREF": pf(R, B), "T-FIRST": pf(pf(T, R), B), "R3r, teacher, base": pf(pf(R, T), B),
        "union of all three": cat(R, B, T)}
ok, allr = {}, set()
for n, x in arms.items():
    for F in ((), L.FINAL):
        s = rt.score(x, order, set(F))
        ok[(n, bool(F))] = {i for i in ids if s[i]["em_alias"] == 1}
    print(f"{n:22} no levers {len(ok[(n, False)])}  levers {len(ok[(n, True)])}")
small = set().union(*(v for (n, _f), v in ok.items() if n in ("R3r", "base", "union R3r+base", "PREF")))
allr = set().union(*ok.values())
hand, ec = {h["id"]: h["to"] for h in json.load(open(HAND))}, json.load(open(EC))
cls = {r["id"]: (r["class"] if hand.get(r["id"], "confirm") == "confirm" else hand[r["id"]]) for r in ec["questions"]}
assert set(cls) == set(ids) - ok[("PREF", True)]
import collections  # noqa: E402
print("union, 0.6B arms only:", len(small), "| union of all arms:", len(allr), "| by type", dict(collections.Counter(dev[i]["type"] for i in allr)))
print("never right, by class:", dict(collections.Counter(cls[i] for i in set(ids) - allr)))
print("won by some arm, by class:", dict(collections.Counter(cls[i] for i in allr if i in cls)))
bt = set(json.load(open(BT))["gained"])
ab = {i for i in json.load(open(AB))["bounds"]["D missing or ambiguous, any paragraph"]["won_ids"] if cls[i] != "not_in_text"}
form = {i for i, c in cls.items() if c == "form"}
print("bridge-title gains by class:", dict(collections.Counter(cls[i] for i in bt)))
base = len(ids) - len(cls)
for n, s in (("bridge title (measured)", bt), ("ask-back bound D, text-supported", ab), ("form, all fixed", form), ("bridge title + ask-back bound", bt | ab),
             ("bridge title + form", bt | form), ("ask-back bound + form", ab | form), ("all three", bt | ab | form)):
    print(f"{n:36} +{len(s)} -> {base + len(s)} of 400")
