"""PREREG_CT_EI_B pre-checks V1 and V2 (CPU host, code only; no model is trained or sampled):
V1 reachability (40 sets within 400 draws, and 200 within 1,200 for ei_b_verify): for every question of the seeded training sample (1,000 of train_BF4, tag "ct-ei:train:B:sample") and of the blind
   set, the number of informative dense fact sets (gold answer non-empty) within INFORMATIVE_TRIES draws; only COUNTS are written
   (how many questions reach 40), never an item or an answer.
V2 calibration on existing stage-B programs: every distinct program (greedy and the 8 samples, budget hits left out) that GR s0
   wrote for the 200 P3 stage-B questions (p3b_s0.jsonl, pre-check P3, 09.12.2026). Verdicts of the old verify() (20 random sets),
   verify_informative at n = 10, 20, 40, and audit2 (200 informative dense sets plus per-rule sensitivity sets). Reported: for each
   check, how many audit2 failures it accepts and how many audit2 passes it refuses.
usage: ei_b_precheck.py TRAIN_BF4.jsonl BLIND_BF4.jsonl P3B_QUESTIONS.jsonl P3B_S0.jsonl OUT.json [--procs 2]"""
import argparse
import collections
import json
import random
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

NS = (10, 20, 40, 200)  # n = 200: ei_b_verify (1,200 draws); n <= 40: 400 draws as in EI-A1
N_TRAIN = 1000
_ITEMS = {}


def init(paths):
    global _ITEMS
    _ITEMS = {(j := json.loads(x))["id"]: j for p in paths for x in open(p, encoding="utf-8")}


def reach(qid):
    import ei_b_verify as BV  # noqa: PLC0415
    import ei_verifier as V  # noqa: PLC0415
    return qid, len(V.informative_sets(_ITEMS[qid], V.INFORMATIVE_MIN)), len(BV.inf_sets(_ITEMS[qid]))


def calib(task):
    import time  # noqa: PLC0415

    import ei_b_verify as BV  # noqa: PLC0415
    import ei_verifier as V  # noqa: PLC0415
    qid, progs = task
    it = _ITEMS[qid]
    inf = V.informative_sets(it, 40)
    a2 = V.audit2_sets(it)[0]
    out = []
    for prog in progs:
        r = {"old": V.verify(it, prog)["accept"], "audit2": V.audit2(it, prog, sets=a2)["accept"]}
        for n in (10, 20, 40):
            r[n] = V.verify_informative(it, prog, n=n, sets_cache=inf)["accept"] if len(inf) >= n else False
        t0 = time.time()
        v = BV.verify(it, prog)
        r["seconds_200"] = time.time() - t0
        r[200] = v["accept"]
        r["timeout_200"] = v["reason"].startswith("timeout")
        out.append(r)
    return qid, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("train"); ap.add_argument("blind"); ap.add_argument("p3b_questions"); ap.add_argument("p3b_out"); ap.add_argument("out")
    ap.add_argument("--procs", type=int, default=2)
    a = ap.parse_args()
    pool = [json.loads(x) for x in open(a.train, encoding="utf-8")]
    sample = [it["id"] for it in random.Random("ct-ei:train:B:sample").sample(pool, N_TRAIN)]
    blind_ids = [json.loads(x)["id"] for x in open(a.blind, encoding="utf-8")]
    tasks = []
    for line in open(a.p3b_out, encoding="utf-8"):
        r = json.loads(line)
        progs = sorted({x["text"] for x in [r["greedy"]] + r["samples"] if x and not x["budget_hit"]})
        tasks.append((r["id"], progs))
    ctx = get_context("forkserver")
    out = {"note": "pre-check, code only; counts only for the blind set"}
    with ProcessPoolExecutor(a.procs, mp_context=ctx, initializer=init, initargs=([a.train, a.blind, a.p3b_questions],)) as ex:
        for name, ids in (("train_sample", sample), ("blind", blind_ids)):
            ks = [(k40, k200) for _, k40, k200 in ex.map(reach, ids, chunksize=20)]
            out[f"V1_{name}"] = {"questions": len(ks), "reach_40_in_400": sum(a >= 40 for a, _ in ks), "below_40_in_400": sum(a < 40 for a, _ in ks),
                                 "reach_200_in_1200": sum(b >= 200 for _, b in ks), "below_200_in_1200": sum(b < 200 for _, b in ks)}
            print(name, out[f"V1_{name}"], flush=True)
        cnt = collections.Counter()
        n_prog, secs, timeouts = 0, [], 0
        for _, rs in ex.map(calib, tasks, chunksize=4):
            for r in rs:
                n_prog += 1
                secs.append(r["seconds_200"])
                timeouts += r["timeout_200"]
                a2 = "audit2_pass" if r["audit2"] else "audit2_fail"
                for check in ("old", *NS):
                    cnt[(str(check), a2, "accept" if r[check] else "refuse")] += 1
    secs.sort()
    out["V2_seconds_per_verify_n200"] = {"median": round(secs[len(secs) // 2], 3), "p99": round(secs[int(0.99 * (len(secs) - 1))], 3),
                                         "max": round(secs[-1], 3), "timeouts": timeouts, "limit_s": 10.0,
                                         "note": "includes drawing the 200 sets on the first program of a question"}
    out["V2_programs"] = n_prog
    out["V2_questions"] = len(tasks)
    out["V2_by_check"] = {c: {"audit2_fail_accepted": cnt[(c, "audit2_fail", "accept")], "audit2_fail_refused": cnt[(c, "audit2_fail", "refuse")],
                              "audit2_pass_accepted": cnt[(c, "audit2_pass", "accept")], "audit2_pass_refused": cnt[(c, "audit2_pass", "refuse")]}
                          for c in ("old", *[str(n) for n in NS])}
    Path(a.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
