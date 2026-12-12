"""self-test of precheck.py's comparison and judging, no model:  test_precheck.py RT"""
import json
import sys
import tempfile
from pathlib import Path

RT = sys.argv[1]
import precheck as C  # noqa: E402
P, rt = C.runtime(RT)
f = lambda *c, known=(): {"checked": list(c), "known": list(c) + list(known), "aliases": {}}  # noqa: E731
T = "He was the son of Prince Andrew of Greece and Denmark and was born in Boston, Massachusetts, and died in Paris."
cases = [("father", f("Prince Andrew of Greece and Denmark"), ["Prince Andrew of Greece"], "and"), ("father", f("Prince Andrew of Greece and Denmark"), ["Prince Andrew of Greece and Denmark"], "right"),
         ("father", f("Prince Andrew of Greece and Denmark"), ["Philip"], "wrong"), ("father", f("Prince Andrew of Greece and Denmark"), [], "missing"), ("place of birth", f("Massachusetts"), ["Boston"], "level"),
         ("place of birth", f("Boston"), ["Paris"], "wrong"), ("spouse", f("Ann Lee"), ["Mary Poe"], "missing"), ("spouse", f("Ann Lee", known=["Mary Poe"]), ["Mary Poe"], "right"),
         ("date of birth", f("3 May 1869"), ["May 3, 1869"], "right"), ("director", f("Adolf Winkelmann"), ["Adford Winkelmann"], "missing")]
for rel, fact, got, want in cases:
    assert C.compare(P, rt, rel, fact, got, T)[0] == want, (rel, got, want, C.compare(P, rt, rel, fact, got, T))
ns = C.rules()
assert C.spot(ns, "place of birth", "Boston", "He was born in Boston. He died in Paris.") == 15
assert C.spot(ns, "place of birth", "Boston", "He loved Boston. He died in Paris.") == -1


def judged(bad, second, n=100):
    """n corrections, the reader backs all but `bad`; the second judge confirms `second` of those as wrong"""
    d = Path(tempfile.mkdtemp())
    for h in ("r1", "r2"):
        (d / h).mkdir()
    key = {f"H{i:03d}": {"part": "correction", "class": "wrong", "id": f"P{i}", "rel": "father", "title": "X", "add": ["Good Name"], "remove": ["Other Person"], "got": ["Other Person"], "checked": ["Good Name"], "aliases": []} for i in range(n)}
    lab = {c: ["Other Person"] if i < bad else ["Good Name"] for i, c in enumerate(key)}
    json.dump(key, open(d / "key.json", "w")); json.dump(lab, open(d / "r1/labels.json", "w")); json.dump({}, open(d / "r2/labels.json", "w"))
    json.dump([{"item": c, "question": "q", "paragraph": "p"} for c in key], open(d / "r1/items.json", "w")); json.dump([], open(d / "r2/items.json", "w"))
    json.dump({"first_half": "go on to the hand check"}, open(d / "count.json", "w"))
    C.judge(d / "count.json", d)
    (d / "second").mkdir(exist_ok=True)
    role = json.load(open(d / "second_key.json")) if (d / "second_key.json").exists() else {}
    json.dump({k: (r == "add") != (int(k[1:4]) < second) for k, r in role.items()}, open(d / "second/labels.json", "w"))
    C.judge(d / "count.json", d)
    return json.load(open(d / "result.json"))


assert judged(15, 10)["OUTCOME"].startswith("GO") and judged(15, 10)["wrong"] == 10
assert judged(15, 11)["OUTCOME"].startswith("STOP")
assert judged(0, 0)["wrong"] == 0
k = {"part": "correction", "add": ["A B"], "remove": [], "aliases": []}
assert C.backed(k, ["A B"]) and not C.backed(k, []) and C.backed(dict(k, remove=["C D"]), ["A B"]) and not C.backed(dict(k, remove=["C D"]), ["A B", "C D"])
print("test_precheck ok")
