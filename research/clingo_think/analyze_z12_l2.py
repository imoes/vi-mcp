"""PREREG_CT_Z12_L2 analysis: vote against repair at <= 3 calls (tests of §4, descriptive counts of §5).
Inputs: the three vote files written by z12_vote.py (GR_s0, GR_s1, GR_s2; each carries the stored none/info/perm per item) and the
S2 data directory (for the link forms and n_candidates).
usage: analyze_z12_l2.py DATA_DIR VOTE_s0.json VOTE_s1.json VOTE_s2.json > analysis_z12_l2.json"""
import json
import math
import re
import sys
from pathlib import Path

INV = re.compile(r"^(\w+)\(X,Y\):-(\w+)\(Y,X\)\.$")


def mcnemar(first_only, second_only):
    """exact two-sided McNemar (binomial on the discordant pairs, p = 0.5)"""
    n = first_only + second_only
    if n == 0:
        return 1.0
    k = min(first_only, second_only)
    p = 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, p)


def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i])
    adj, run = [0.0] * len(ps), 0.0
    for r, i in enumerate(order):
        run = max(run, min(1.0, (len(ps) - r) * ps[i]))
        adj[i] = run
    return adj


def norm_lines(prog):
    return [re.sub(r"\s+", "", x) for x in prog.splitlines() if x.strip() and not x.strip().startswith("#")]


def link_inv(item):
    rules = item["rules"]
    names = {rules[x]["name"] for x in ("L1", "L2") if rules[x]["form"] == "inv"}
    return [m for m in (INV.match(x) for x in norm_lines(item["G"])) if m and m.group(1) in names]


def inv_correct(text, inv):
    gen = set(norm_lines(text))
    return sum(f"{m.group(1)}(X,Y):-{m.group(2)}(Y,X)." in gen for m in inv)


def compare(items, a, b):
    fo = sum(1 for o in items if o[a] and not o[b]); so = sum(1 for o in items if o[b] and not o[a])
    return {"first": a, "second": b, "first_only": fo, "second_only": so, "p": mcnemar(fo, so),
            "direction": "first" if fo > so else ("second" if so > fo else "tie")}


def main():
    data = Path(sys.argv[1])
    votes = [json.loads(Path(p).read_text()) for p in sys.argv[2:5]]
    gold = {f: {json.loads(x)["id"]: json.loads(x) for x in open(data / f"{f}.jsonl", encoding="utf-8")} for f in ("testD5", "testD7")}
    out = {"note": "PREREG_CT_Z12_L2 §4-§5", "seeds": {}}
    for s, v in enumerate(votes):
        so = {"run": v["args"]["run"], "seconds": v["seconds"], "oom_splits": v["oom_splits"], "env": v["env"], "files": {}}
        for f in ("testD5", "testD7"):
            items = v["sets"][f]["items"]
            fl = [o for o in items if o["flagged"]]
            invs = {o["id"]: link_inv(gold[f][o["id"]]) for o in items}
            inv_items = [o for o in items if invs[o["id"]]]
            d = {"n": len(items), "solved": v["sets"][f]["solved"],
                 "mean_calls": {"repair": round(sum(o["info_calls"] for o in items) / len(items), 3),
                                "vote": round(sum(o["vote_calls"] for o in items) / len(items), 3)},
                 "flagged": len(fl),
                 "flagged_any_semantic": sum(1 for o in fl if o["any_semantic"]),
                 "link_inv_items": len(inv_items),
                 "link_inv_solved": {c: sum(1 for o in inv_items if o[c]) for c in ("none", "info", "perm", "vote", "retry")},
                 "link_inv_clauses_in_sampled_programs": sum(len(invs[o["id"]]) * len(o.get("samples", [])) for o in inv_items),
                 "link_inv_correct_in_sampled_programs": sum(inv_correct(p["text"], invs[o["id"]]) for o in inv_items
                                                             for p in o.get("samples", [])),
                 "vote_answer_ok": sum(1 for o in items if o["vote_answer_ok"]),
                 "vote_answer_ok_chance_corrected": round(sum(((1 if o["vote_answer_ok"] else 0) - 1 / gold[f][o["id"]]["n_candidates"])
                                                              / (1 - 1 / gold[f][o["id"]]["n_candidates"]) for o in items), 2),
                 "first_recomputed_unequal": v["sets"][f]["solved"]["first_recomputed_unequal"]}
            if f == "testD7":
                h1, h2 = compare(items, "vote", "info"), compare(items, "vote", "perm")
                h1["holm_p"], h2["holm_p"] = holm([h1["p"], h2["p"]])
                d["tests"] = {"L2-H1 vote vs repair": h1, "L2-H2 vote vs perm": h2,
                              "retry vs repair (descriptive)": compare(items, "retry", "info")}
                d["repair_minus_vote_share"] = round((sum(o["info"] for o in items) - sum(o["vote"] for o in items)) / len(items), 4)
            so["files"][f] = d
        out["seeds"][str(s)] = so
    t = [out["seeds"][str(s)]["files"]["testD7"]["tests"] for s in range(3)]

    def holds(key, direction):
        return (t[0][key]["holm_p"] < 0.05 and t[0][key]["direction"] == direction
                and all(t[s][key]["direction"] == direction for s in (1, 2)))
    vote_wins, repair_wins = holds("L2-H1 vote vs repair", "first"), holds("L2-H1 vote vs repair", "second")
    out["verdicts"] = {
        "L2-H1 vote > repair": "HELD" if vote_wins else "NOT HELD",
        "L2-H1 repair > vote": "HELD" if repair_wins else "NOT HELD",
        "L2-H2 vote > perm": "HELD" if holds("L2-H2 vote vs perm", "first") else "NOT HELD",
        "decision (prereg §4)": ("later C1 arms use the vote" if vote_wins else
                                 "keep repair; richer feedback becomes a candidate" if repair_wins else
                                 "keep repair; the loop's form is not the gap"),
        "falsifier of the research note (repair - vote >= 0.05 in two of three seeds)":
            sum(1 for s in range(3) if out["seeds"][str(s)]["files"]["testD7"]["repair_minus_vote_share"] >= 0.05) >= 2}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
