"""Z12 lever 1b repair, POST HOC (not registered): which testD7 items GR-P2 seed 0 lost on C1 against GR-P seed 0, by item class.

usage: z12_l1br_d7.py TEST_D7 P2_EVAL GRP_EVAL [SET]
Reads only eval.json files and the test file; decides nothing. The repair's verdict is z12_l1br.py verdict (frozen at 72b04fa7).
Per item: C1 = the eval record's 'info' (right after at most the registered repair rounds), first try = 'none'.
Classes: the forms of the two needed rules (L1, L2) and of the distractors, the number of candidates, and which rule heads of the
generated program differ from the reference program G (by the set of its lines per head; 'none written' when the head is missing).
"""
import collections
import json
import re
import sys

HEAD = re.compile(r"^\s*([a-z]\w*)\(")


def rules_by_head(prog):
    out = collections.defaultdict(set)
    for line in (prog or "").splitlines():
        m = HEAD.match(line)
        if m and ":-" in line:
            out[m.group(1)].add(re.sub(r"\s+", "", line))
    return out


def wrong_heads(item, gen):
    g, w = rules_by_head(item["G"]), rules_by_head(gen)
    R = item["rules"]
    role = {R["L1"]["name"]: f"L1:{R['L1']['form']}", R["L2"]["name"]: f"L2:{R['L2']['form']}", R["T"]: "target", "answer": "answer"}
    role.update({d["name"]: f"distract:{d['form']}" for d in R["distract"]})
    out = []
    for h in sorted(set(g) | set(w)):
        if g.get(h) != w.get(h):
            out.append(role.get(h, "other") + (" (none written)" if h not in w else ""))
    return out


def main():
    test_f, p2_f, grp_f = sys.argv[1:4]
    name = sys.argv[4] if len(sys.argv) > 4 else "testD7"
    test = {(j := json.loads(x))["id"]: j for x in open(test_f, encoding="utf-8")}
    p2, grp = ({r["id"]: r for r in json.load(open(f, encoding="utf-8"))["sets"][name]["items"]} for f in (p2_f, grp_f))
    assert set(p2) == set(grp) == set(test)
    lost = [i for i in test if grp[i]["info"] and not p2[i]["info"]]
    gained = [i for i in test if p2[i]["info"] and not grp[i]["info"]]
    both = [i for i in test if not p2[i]["info"] and not grp[i]["info"]]

    def classes(ids, rec):
        c = {k: collections.Counter() for k in ("L1 form", "L2 form", "a distractor's form", "candidates", "first try right", "budget hit", "wrong rule (role:form)")}
        for i in ids:
            t, r = test[i], rec[i]
            c["L1 form"][t["rules"]["L1"]["form"]] += 1
            c["L2 form"][t["rules"]["L2"]["form"]] += 1
            for f in {d["form"] for d in t["rules"]["distract"]}:
                c["a distractor's form"][f] += 1
            c["candidates"][t["n_candidates"]] += 1
            c["first try right"][bool(r["none"])] += 1
            c["budget hit"][bool(r["budget_hit"])] += 1
            for h in wrong_heads(t, r.get("gen")):
                c["wrong rule (role:form)"][h] += 1
        return {k: dict(sorted(v.items(), key=lambda kv: (-kv[1], str(kv[0])))) for k, v in c.items()}

    base = {k: collections.Counter() for k in ("L1 form", "L2 form")}
    for t in test.values():
        base["L1 form"][t["rules"]["L1"]["form"]] += 1
        base["L2 form"][t["rules"]["L2"]["form"]] += 1
    print(json.dumps({
        "set": name, "note": "post hoc, not registered; cannot change the verdict",
        "C1 right": {"GR-P2": sum(bool(r["info"]) for r in p2.values()), "GR-P s0": sum(bool(r["info"]) for r in grp.values()), "of": len(test)},
        "lost (GR-P right, GR-P2 wrong)": len(lost), "gained (GR-P2 right, GR-P wrong)": len(gained), "both wrong": len(both),
        "items in the set by form": {k: dict(v) for k, v in base.items()},
        "lost, by class (GR-P2's records)": classes(lost, p2),
        "gained, by class (GR-P's records)": classes(gained, grp),
        "lost ids": sorted(lost, key=lambda s: int(s.rsplit("-", 1)[1])),
    }, indent=1, default=str))


if __name__ == "__main__":
    main()
