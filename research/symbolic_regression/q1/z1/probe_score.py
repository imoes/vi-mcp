"""Z1 ask probe, scoring (PREREG_Z1_ask.md §4-5). usage: probe_score.py ITEMS.json R3R.jsonl BASE.jsonl IDS_DEV.json ID_ALIASES.json OUT.json"""
import collections
import json
import re
import string
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from probe_match import match, norm  # noqa: E402

FOUND_MIN, LOST_MAX, PLUMB_MIN = 21, 6, 19
BLANK = {"unknown", "none", "not specified", "not stated", "not mentioned", "n a", "unspecified", "not given", "not provided", "not known", ""}
items = {x["item"]: x for x in json.load(open(sys.argv[1]))}
rows = {}
for p in sys.argv[2:4]:
    for line in open(p):
        r = json.loads(line); rows[(r["reader"], r["item"], r["text"])] = r
ids = {q["_id"]: q for q in json.load(open(sys.argv[4]))}
alias = {}
for line in open(sys.argv[5]):
    d = json.loads(line); alias[d["Q_id"]] = d["aliases"] + d["demonyms"]


def off(s):                                                                   # official_score.normalize_answer
    s = "".join(ch for ch in s.lower() if ch not in set(string.punctuation))
    return " ".join(re.sub(r"\b(a|an|the)\b", " ", s).split())


def strict(v, x):
    q = ids[x["qid"]]
    forms = [x["gold"]]
    for (s, r, o), g in zip(q["evidences"], q["evidences_id"]):
        if r == x["rel"] and o == x["gold"]:
            forms += alias.get(g[2], [])
    return off(v) != "" and off(v) in {off(f) for f in forms}


def blank(v):
    return " ".join(norm(v)) in BLANK


def auc(pos, neg):
    return round(sum((a > b) + 0.5 * (a == b) for a in pos for b in neg) / (len(pos) * len(neg)), 3) if pos and neg else None


g = collections.defaultdict(list)
for x in items.values():
    g[x["group"]].append(x)
val = lambda rd, x, t="own": rows[(rd, x["item"], t)]["value"]  # noqa: E731
good = lambda rd, x, t="own": rows[(rd, x["item"], t)]["ended"] == "quote" and match(val(rd, x, t), x["gold"])  # noqa: E731
want = [(rd, x["item"], t) for rd in ("r3r", "base") for x in items.values() for t in (["own"] + (["wrong paragraph"] if "ctrl_text" in x else []))]
missing = [w for w in want if w not in rows]
same = sum(val("r3r", x) == x["gold"].split('"')[0] for x in g["plumb"] if ("r3r", x["item"], "own") in rows)
res = {"missing_rows": len(missing), "plumbing_identical": same, "of": len(g["plumb"])}
if missing or same < PLUMB_MIN:
    res["outcome"] = "INVALID"
else:
    for rd in ("r3r", "base"):
        m, h, u = g["missed"], g["harm"], g["unstated"]
        found = [x for x in m if good(rd, x)]
        ctrl = [x for x in m if good(rd, x, "wrong paragraph")]
        p = lambda xs: [rows[(rd, x["item"], "own")]["p_value"] for x in xs]  # noqa: E731
        res[rd] = {"found": len(found), "found_with_wrong_paragraph": len(ctrl), "net": sum(x not in ctrl for x in found), "found_strict": sum(strict(val(rd, x), x) for x in m),
                   "found_unique": len({(x["title"], x["rel"], x["gold"]) for x in found}),
                   "found_where_R3r_listed_nothing": [sum(not x["listed"] for x in found), sum(not x["listed"] for x in m)],
                   "found_where_R3r_listed_another_value": [sum(bool(x["listed"]) for x in found), sum(bool(x["listed"]) for x in m)],
                   "repeats_its_listed_value": sum(any(off(val(rd, x)) == off(v) for v in x["listed"]) for x in m),
                   "harm_lost": sum(not good(rd, x) for x in h), "harm_of": len(h), "harm_lost_by_relation": collections.Counter(x["rel"] for x in h if not good(rd, x)),
                   "harm_lost_by_type": collections.Counter(x["type"] for x in h if not good(rd, x)),
                   "unstated_gold_value_written": sum(good(rd, x) for x in u), "unstated_repeats_listed": sum(any(off(val(rd, x)) == off(v) for v in x["listed"]) for x in u),
                   "blank_answers": {k: sum(blank(val(rd, x)) for x in g[k]) for k in ("missed", "unstated", "harm")},
                   "mean_p_value": {k: round(sum(p(g[k])) / len(g[k]), 3) for k in ("missed", "unstated", "harm")},
                   "auc_p_value_missed_vs_unstated": auc(p(m), p(u)), "auc_p_value_found_vs_unstated": auc(p(found), p(u)), "auc_p_value_harm_vs_unstated": auc(p(h), p(u)),
                   "ended": collections.Counter(rows[(rd, x["item"], "own")]["ended"] for x in items.values())}
    res["found_by_either_reader"] = sum(good("r3r", x) or good("base", x) for x in g["missed"])
    r = res["r3r"]
    res["outcome"] = ("STOP" if r["found"] < FOUND_MIN else "GUESS" if r["net"] < FOUND_MIN else "HARM" if r["harm_lost"] > LOST_MAX else "GO")
json.dump(res, open(sys.argv[6], "w"), indent=1, ensure_ascii=False)
print(json.dumps(res, indent=1, ensure_ascii=False))
if not missing:
    for x in g["missed"] + g["unstated"] + [y for y in g["harm"] if not good("r3r", y)]:
        print(x["group"], x["item"], x["subj"], x["rel"], "| gold", x["gold"], "| listed", x["listed"], "| R3r", repr(val("r3r", x)), "OK" if good("r3r", x) else "--",
              round(rows[("r3r", x["item"], "own")]["p_value"], 3), "| base", repr(val("base", x)), "OK" if good("base", x) else "--", sep=" ")
