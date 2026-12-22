"""Descriptive numbers for RESULT_Z2_HY / RESULT_Z2_TR (written after scoring; decides nothing).

Reads the teacher rows, the arm result files and the two scorer outputs; prints one JSON object:
  teacher    rows, stages, finish reasons, request_failed rows, latency and token sums, first/last row time;
  repair     TR's pairs, solves, evaluations, CPU seconds (repair_tr.py's own "seconds");
  solved     solved seeds per arm (TR computed as score_z2tr.py defines it);
  medians    the task medians of every arm (copied from the scorer outputs) for the result tables;
  th_worse   per seed, for every task where TH's median exceeds TF's: T's value, TH's and TB's binder evals;
  tf_vs_tb   how many TF result files equal TB's (solved, evals), and the pairs that differ;
  other_teacher (optional OTHER.jsonl, e.g. the stopped 27B run): its complete pairs and, on exactly those pairs, verified pairs
             of both teachers (descriptive; the scorers never read it).
usage: describe_z2_result.py TEACHER.jsonl TB_DIR TH_DIR TF_DIR TR_DIR Z2HY.json Z2TR.json [OTHER.jsonl]
Standard library only.
"""
import collections
import json
import os
import statistics as st
import sys

CENSOR, K, SEEDS = 15100, 8, range(10)


def load(p):
    return json.load(open(p)) if os.path.exists(p) else None


def pairs_of(path):
    by = collections.defaultdict(list)
    for line in open(path):
        r = json.loads(line)
        by[(r["task"], r["seed"])].append(r)
    return by


def main(tj, tb, th, tf, tr, hy, trj, other=None):
    rows = [json.loads(line) for line in open(tj)]
    by = pairs_of(tj)
    lat = [r["latency_s"] for r in rows if isinstance(r.get("latency_s"), (int, float))]
    usage = [r.get("usage") or {} for r in rows]
    teacher = {
        "rows": len(rows), "pairs": len(by),
        "stages": dict(collections.Counter(str(r.get("stage")) for r in rows)),
        "finish_reason": dict(collections.Counter(str(r.get("finish_reason")) for r in rows)),
        "request_failed": [[r["task"], r["seed"], r["sample"], r.get("error")] for r in rows if r.get("stage") == "request_failed"],
        "latency_s": {"n": len(lat), "sum": round(sum(lat), 1), "median": st.median(lat), "max": max(lat)},
        "prompt_tokens": sum(u.get("prompt_tokens", 0) for u in usage),
        "completion_tokens": sum(u.get("completion_tokens", 0) for u in usage),
        "first_row_utc": min(r["time_utc"] for r in rows), "last_row_utc": max(r["time_utc"] for r in rows),
    }

    def tval(t, s):
        rs = sorted(by.get((t, s), []), key=lambda r: r["sample"])
        for i, r in enumerate(rs):
            if r.get("verified"):
                return i + 1
        return None

    tasks = sorted({t for t, _ in by})
    rep = {"pairs": 0, "solved": 0, "evals": 0, "seconds": 0.0}
    solved = collections.Counter()
    for t in tasks:
        for s in SEEDS:
            v = tval(t, s)
            if v is not None:
                solved["TR"] += 1
                continue
            rp = load(os.path.join(tr, f"{t}_{s}.json"))
            if rp is None:
                continue
            rep["pairs"] += 1
            rep["evals"] += rp["repair_evals"]
            rep["seconds"] += rp.get("seconds") or 0.0
            if rp.get("solved"):
                rep["solved"] += 1
                solved["TR"] += 1
                continue
            b = load(os.path.join(tb, f"{t}_{s}.json"))
            if b and b.get("solved") and K + rp["repair_evals"] + b["evals"] < CENSOR:
                solved["TR"] += 1
    rep["seconds"] = round(rep["seconds"], 1)

    hyo, tro = json.load(open(hy)), json.load(open(trj))
    med = dict(hyo["task_medians"])
    med["TR"] = tro["task_medians"]["TR"]
    worse = {}
    for t in tasks:
        if med["TH"][t] > med["TF"][t]:
            per = []
            for s in SEEDS:
                h, b = load(os.path.join(th, f"{t}_{s}.json")), load(os.path.join(tb, f"{t}_{s}.json"))
                per.append({"seed": s, "T": tval(t, s), "TH_evals": h and h.get("evals"), "TH_solved": h and h.get("solved"),
                            "TB_evals": b and b.get("evals"), "TB_solved": b and b.get("solved")})
            worse[t] = per
    same, differ = 0, []
    for t in tasks:
        for s in SEEDS:
            a, b = load(os.path.join(tf, f"{t}_{s}.json")), load(os.path.join(tb, f"{t}_{s}.json"))
            if a is None or b is None:
                continue
            if (a.get("solved"), a.get("evals")) == (b.get("solved"), b.get("evals")):
                same += 1
            else:
                differ.append([t, s, a.get("solved"), a.get("evals"), b.get("solved"), b.get("evals")])
    out = {"teacher": teacher, "repair": rep, "solved_TR": solved["TR"],
           "solved_by_arm_hy": hyo["descriptive"]["solved_seeds_by_arm"], "medians": med, "th_worse": worse,
           "tf_vs_tb": {"same": same, "differ": differ}}
    if other:
        ob = pairs_of(other)
        comp = [k for k, v in ob.items() if len(v) == K or any(r.get("verified") for r in v)]
        vo = {k for k in comp if any(r.get("verified") for r in ob[k])}
        vt = {k for k in comp if any(r.get("verified") for r in by.get(k, []))}
        out["other_teacher"] = {"rows": sum(len(v) for v in ob.values()), "complete_pairs": len(comp),
                                "seeds_of_complete_pairs": dict(collections.Counter(str(s) for _, s in comp)),
                                "verified_other": len(vo), "verified_this_on_same_pairs": len(vt), "both": len(vo & vt),
                                "other_only": len(vo - vt), "this_only": len(vt - vo)}
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main(*sys.argv[1:9])
