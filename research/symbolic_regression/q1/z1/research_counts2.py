"""Z1 research, second round of counts (spent sets, CPU only, no model): the bridge rule with answered-and-wrong beside EM, and the bound of
asking one question per hop everywhere. usage: research_counts2.py DATA_Z1_DIR EC6.json HAND6.json RT"""
import collections
import json
import sys
from pathlib import Path

Z, EC, HAND, RTD = Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3], sys.argv[4]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.argv = ["z1_levers.py", "score", str(Z), RTD]
import z1_levers as L  # noqa: E402

rt, F = L.Runtime(), set(L.FINAL)
sets = {"fresh3": ("f3/dev_fresh3_400.json", "f3/read_fresh3_r3r.jsonl", "f3/read_fresh3_base2shot.jsonl", "bt3"),
        "fresh4": ("r3m4-3060/dev_fresh4_400.json", "r3m4-3060/read_fresh4_r3r.jsonl", "r3m4-3060/read_fresh4_base2shot.jsonl", "bt4"),
        "fresh5": ("step1/dev_fresh5_400.json", "step1/read_fresh5_r3r.jsonl", "step1/read_fresh5_base.jsonl", "bt5"),
        "fresh6": ("fresh6/dev_fresh6_400.json", "fresh6/read_fresh6_r3r.jsonl", "fresh6/read_fresh6_base.jsonl", "bt6")}
tok = lambda s: set(L.Q.norm(s).split()) - L.STOPW  # noqa: E731
tot, fired = collections.Counter(), collections.Counter()
for n, (d, r, b, bt) in sets.items():
    dev = {q["_id"]: q for q in json.load(open(Z / d))}
    R, B = L.jl(Z / r), L.jl(Z / b)
    order = list(R)
    base = rt.score(L.merged(dev, R, B, None, order, F), order, F)
    new = {x["id"]: x for x in json.load(open(Z / "research" / f"{bt}.json"))["fired"]}
    row = collections.Counter()
    for i in order:
        p0, ok0 = base[i]["pred"], base[i]["em_alias"] == 1
        p1, ok1 = (new[i]["after"], new[i]["right"]) if i in new else (p0, ok0)
        row["before " + ("right" if ok0 else "wrong" if p0 else "none")] += 1
        row["after " + ("right" if ok1 else "wrong" if p1 else "none")] += 1
        if i in new:
            kind = "right" if ok1 else "still no answer" if not p1 else "wrong answer"
            fired[("had an answer" if p0 else "had none", kind)] += 1
            if kind == "wrong answer" and any(tok(p1) <= tok(g) or tok(g) <= tok(p1) for g in rt.golds[i] if tok(g)):
                fired["of the wrong answers, token-contained in gold or the reverse (form)"] += 1
    tot += row
    print(n, dict(sorted(row.items())))
print("all", dict(sorted(tot.items())))
print("fired:", {str(k): v for k, v in fired.items()})

ec = json.load(open(EC)); hand = {h["id"]: h["to"] for h in json.load(open(HAND))}
cls = {r["id"]: (r["class"] if hand.get(r["id"], "confirm") == "confirm" else hand[r["id"]]) for r in ec["questions"]}
c = collections.Counter(cls[r["id"]] for r in ec["questions"] if r["gold_facts_answer"])
print("fresh6: PREF-wrong questions that the gold facts answer, by class:", dict(c), "| gold facts right on", ec["gold_facts_right_of_all"], "of 400")
