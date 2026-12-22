"""PREREG_CT_EI_A_AMEND1 (draft) calibration, post hoc on existing files: (1) how many informative dense fact sets the training
questions yield (gold answer non-empty) within INFORMATIVE_TRIES draws; (2) for every kept program of EI stage A, the verdict of
verify_informative() at n = 10, 20, 40 informative sets, against the frozen audit's verdict (ei_a_audit_diag.json).
usage: ei_v2_calib.py TRAIN.jsonl RESULTS_DIR AUDIT_DIAG.json OUT.json [--procs 6]"""
import argparse
import collections
import gzip
import json
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

NS = (10, 20, 40)
_ITEMS, _SETS = {}, {}


def init(train):
    import ei_verifier as V  # noqa: PLC0415
    global _ITEMS
    _ITEMS = {(j := json.loads(x))["id"]: j for x in open(train, encoding="utf-8")}
    _ = V


def sets_for(qid):
    import ei_verifier as V  # noqa: PLC0415
    if qid not in _SETS:
        _SETS[qid] = V.informative_sets(_ITEMS[qid], max(NS))
    return _SETS[qid]


def work(task):
    import ei_verifier as V  # noqa: PLC0415
    qid, prog = task
    sets = sets_for(qid)
    out = {}
    for n in NS:
        r = V.verify_informative(_ITEMS[qid], prog, n=n, sets_cache=sets) if len(sets) >= n else {"accept": False, "reason": "uninformative item"}
        out[n] = (r["accept"], r["reason"])
    return qid, prog, out, len(sets)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("train"); ap.add_argument("results"); ap.add_argument("audit_diag"); ap.add_argument("out")
    ap.add_argument("--procs", type=int, default=6)
    a = ap.parse_args()
    failed = {(f["id"], f["program"]) for f in json.load(open(a.audit_diag))["failures"]}
    tasks = []
    for s in range(10):
        for arm in ("b", "c"):
            with gzip.open(Path(a.results) / f"s{s}" / f"kept_{arm}.jsonl.gz", "rt", encoding="utf-8") as f:
                for line in f:
                    r = json.loads(line)
                    if r["id"] != "variant":
                        tasks += [(r["id"], p) for p in r["programs"]]
    tasks.sort()  # programs of one question land in the same chunk, so its informative sets are drawn once per worker
    res = collections.Counter()
    inf_counts = {}
    with ProcessPoolExecutor(a.procs, mp_context=get_context("forkserver"), initializer=init, initargs=(a.train,)) as ex:
        for qid, prog, out, k in ex.map(work, tasks, chunksize=50):
            inf_counts[qid] = k
            af = (qid, prog) in failed
            for n in NS:
                res[(n, "audit_fail" if af else "audit_pass", "accept" if out[n][0] else "refuse")] += 1
    hist = collections.Counter(min(k, max(__import__("ei_verifier").INFORMATIVE_MIN, 40)) for k in inf_counts.values())
    summary = {"note": "post hoc calibration, not registered", "programs": len(tasks), "questions_with_kept": len(inf_counts),
               "questions_below_40_informative": sum(1 for k in inf_counts.values() if k < 40),
               "questions_below_20_informative": sum(1 for k in inf_counts.values() if k < 20),
               "by_n": {str(n): {"audit_fail_refused": res[(n, "audit_fail", "refuse")], "audit_fail_accepted": res[(n, "audit_fail", "accept")],
                                 "audit_pass_refused": res[(n, "audit_pass", "refuse")], "audit_pass_accepted": res[(n, "audit_pass", "accept")]}
                        for n in NS}}
    Path(a.out).write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))
    _ = hist


if __name__ == "__main__":
    main()
