"""POST HOC (after the stage-1 outcome; RESULT_Z1_bridge.md §5): why the lever abstains on control d2. CPU, decides nothing.
For each d2 question that the lever answers right unaltered but not with the rival paragraph: every written fact with the verdict of
the lever's own rule (qread_own_alias.verdict), the paragraph its subject binds to (gold or rival), and the answer without any check.
usage: bridge_posthoc_d2.py OUT.json RT MODEL_DIR TABLE.jsonl ITEMS.json READ.jsonl CONTROLS_DIR"""
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import qread_own_alias as A  # noqa: E402
import qread_score as G  # noqa: E402
from qread_rows import parse  # noqa: E402


def main(out, rt_dir, model, table, items_p, read_p, ctl):
    sys.argv = ["ask_pipeline.py", "x", "x", "x", rt_dir, "qread", model, "x", "x"]
    import ask_pipeline as P
    import z1_levers as L
    Q, rt = P.Q, P.L.Runtime()
    A.load_table(table)
    items = {i["id"]: i for i in json.load(open(items_p))}
    read = G.jl(read_p)
    d = {x["id"]: x for x in json.load(open(Path(ctl) / "d.json"))}
    rd = G.jl(Path(ctl) / "d.jsonl")
    ids = [i for i in d if i in rd and i in read]
    un = G.program(P, rt, ids, {i: A.alias_facts(Q, read[i]["raw"], items[i]["paras"]) for i in ids})
    lev = G.program(P, rt, ids, {i: A.alias_facts(Q, rd[i]["raw"], d[i]["paras"]) for i in ids})
    raw = G.program(P, rt, ids, {i: G.facts(Q, rd[i]["raw"], d[i]["paras"]) for i in ids})
    lost = [i for i in ids if un[i][1] and not lev[i][1]]
    names = lambda t: {Q.norm(t)} | {Q.norm(a) for a in A.NAMES.get(t, ())} - {""}  # noqa: E731
    rows, cls = [], collections.Counter()
    for i in lost:
        rv = d[i]["rival"]
        facts = []
        for s, r, o in parse(rd[i]["raw"]):
            if not Q.norm(o):
                continue
            home = [t for t, _x in d[i]["paras"] if L.joins(s, t) or L.alias_match(s, t) or Q.norm(s) in names(t)]
            facts.append({"fact": [s, r, o], "verdict": A.verdict(Q, s, o, d[i]["paras"]), "binds_to": home, "rival_in_home": rv in home,
                          "object_in_rival": f" {Q.norm(o)} " in f" {Q.norm(rv)} {Q.norm(dict(d[i]['paras'])[rv] + ' .')} "})
        # one class per question, first that applies
        if any(f["object_in_rival"] and f["verdict"] != "kept" for f in facts):
            c = "reader took a fact from the rival; the check dropped it"
        elif any(f["verdict"] == "two titles bind" and f["rival_in_home"] for f in facts):
            c = "subject binds both the bridge and the rival paragraph"
        elif not facts:
            c = "reader wrote no usable fact"
        else:
            c = "other: " + "/".join(sorted({f["verdict"] for f in facts}))
        cls[c] += 1
        rows.append({"id": i, "q": d[i]["question"], "rival": rv, "same_last_name": d[i]["same_last_name"], "class": c,
                     "without_check": raw[i], "unaltered_raw": read[i]["raw"], "rival_raw": rd[i]["raw"], "facts": facts})
    res = {"posthoc": True, "lost": len(lost), "classes": dict(cls),
           "without_check_on_lost": {"right": sum(raw[i][1] for i in lost), "wrong": sum(bool(raw[i][0]) and not raw[i][1] for i in lost),
                                     "none": sum(not raw[i][0] for i in lost)}}
    json.dump(res | {"rows": rows}, open(out, "w"), indent=1, ensure_ascii=False)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:8])
