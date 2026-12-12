"""Z1 levers, fresh6: POST HOC description of RESULT_Z1_levers.md (after the frozen outcome; it changes nothing frozen).
Prints, from the frozen pipeline in z1_levers.py: PREF against T-FIRST per question group, the bound of a perfect choice between the two,
the teacher's harm by type and as a list, the same harm on fresh5's S, the step-1 estimator on fresh6's S against the measured EM, each
lever alone, the questions the lever set loses, the changed predictions on fresh5, and an override only where PREF gives no answer.
usage: python harm_fresh6.py W6 W5 RT   (Python with clingo; W6 = fresh6 dir, W5 = step-1 work dir, RT = frozen scorer runtime)"""
import collections
import json
import pathlib
import sys

W6, W5, RT_DIR = (pathlib.Path(a).resolve() for a in sys.argv[1:4])
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.argv = ["z1_levers.py", "score", str(W6), str(RT_DIR)]
import z1_levers as L  # noqa: E402

ok = lambda s: {i for i, v in s.items() if v["em_alias"] == 1}  # noqa: E731


def main():
    dev, R, B, ids, order_r = L.fresh_inputs(W6)
    T = L.jl(W6 / "teacher8_P0.jsonl"); order_t = list(T)
    g = json.load(open(W6 / "groups6.json"))
    grp = {i: "rest" for i in ids} | {i: "S-wrong" for i in g["wrong"]} | {i: "S-right" for i in g["right"]}
    rt = L.Runtime()
    run = lambda t, F: rt.score(L.merged(dev, R, B, t, order_t if t else order_r, set(F)), order_t if t else order_r, set(F))  # noqa: E731
    keep = {}
    for F in ((), L.FINAL):
        p, t = run(None, F), run(T, F)
        keep[F] = (p, t)
        print("levers", F or "none", "PREF", len(ok(p)), "T-FIRST", len(ok(t)), "right in either", len(ok(p) | ok(t)))
        for k, v in sorted(collections.Counter((grp[i], int(i in ok(p)), int(i in ok(t))) for i in ids).items()):
            print("   group, PREF right, T-FIRST right:", k, v)
        hp = ok(p) - ok(t)
        print("   teacher harm by type", dict(collections.Counter(dev[i]["type"] for i in hp)), "of", dict(collections.Counter(dev[i]["type"] for i in ok(p))))
    p, t = keep[L.FINAL]
    gain, harm = len(ok(t) & set(g["wrong"])), len(set(g["right"]) - ok(t))
    print("estimator on S:", (len(ok(p)) + gain - harm / len(g["right"]) * len(ok(p))) / len(ids), "measured:", len(ok(t)) / len(ids))
    for i in sorted(ok(p) - ok(t)):
        print("   HARM", i, dev[i]["type"], grp[i], "| gold", dev[i]["answer"], "| PREF", p[i]["pred"], "| T-FIRST", repr(t[i]["pred"]))
    u = keep[()][1]
    for F in [(x,) for x in L.FINAL]:
        s = run(T, F)
        print("lever alone, T-FIRST", F, "+", len(ok(s) - ok(u)), "-", len(ok(u) - ok(s)))
    for i in sorted(ok(u) - ok(t)):
        print("   LEVER LOSS", i, dev[i]["type"], dev[i]["question"], "| gold", dev[i]["answer"], "| unlevered", u[i]["pred"], "| levered", repr(t[i]["pred"]),
              "| lost by", [x for x in L.FINAL if i not in ok(run(T, (x,)))])
    g5 = json.load(open(W5 / "pref/groups.json")); d5 = {q["_id"]: q for q in json.load(open(W5 / "dev_fresh5_400.json"))}
    T5 = L.jl(W5 / "cells/8-P0_per_TFIRST.jsonl")
    lost5 = [i for i in g5["right"] if T5[i]["em_alias"] != 1]
    P5 = L.jl(W5 / "pref/per_PREF.jsonl")
    ch5 = [i for i in g5["right"] if T5[i]["pred"] != P5[i]["pred"]]
    print("fresh5 S-right, unlevered: prediction changed", len(ch5), "of which wrong", sum(T5[i]["em_alias"] != 1 for i in ch5))
    for i in ch5:
        print("   CHANGED5", d5[i]["type"], "| gold", d5[i]["answer"], "| PREF", P5[i]["pred"], "| T-FIRST", repr(T5[i]["pred"]), T5[i]["em_alias"])
    p0, t0 = keep[()]
    ch6 = [i for i in ids if i in ok(p0) and t0[i]["pred"] != p0[i]["pred"]]
    print("fresh6 PREF-right, unlevered: prediction changed", len(ch6), "of", len(ok(p0)), "of which wrong", len(set(ch6) - ok(t0)))
    for name, a, b, idl in (("fresh6 levered", p, t, ids), ("fresh6 unlevered", p0, t0, ids), ("fresh5 unlevered, S only", P5, T5, list(T5))):
        empty = [i for i in idl if not a[i]["pred"]]
        print("override only where PREF gives no answer:", name, "PREF empty", len(empty), "T-FIRST right there", sum(b[i]["em_alias"] == 1 for i in empty),
              "| PREF answers but wrong", sum(bool(a[i]["pred"]) and a[i]["em_alias"] != 1 for i in idl), "T-FIRST right there",
              sum(bool(a[i]["pred"]) and a[i]["em_alias"] != 1 and b[i]["em_alias"] == 1 for i in idl))
    print("fresh5 S-right: T-FIRST loses", len(lost5), "of", len(g5["right"]), dict(collections.Counter(d5[i]["type"] for i in g5["right"])))


if __name__ == "__main__":
    main()
