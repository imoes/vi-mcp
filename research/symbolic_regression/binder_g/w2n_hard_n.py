"""N for PREREG_Z2_W2N_HARD (§2.1-2.3): the stratum threshold, computed once from the development pool and then frozen as a number.

Pool: arm-B runs made exactly like the B arm of amendment 3 and of the planned run, on spent sets only. Each SOURCE is ROOT:ARM:
  ROOT/exits.txt  lines "<arm> <set> <task> <seed> <status> <time>"; a line means the job was launched;
  ROOT/<arm>/<set>/<task>_<seed>.json and .json.solve.json  the result and the solve-fix record.
  For the draft: <w2n_bp_fix_main>:repro_b (g8e, g8h, blind_z2) and <w2n_stage2>:b (blind_z2b).
Comparability (review point 1), checked for every result file, else the script refuses and lists the file:
  budget 15000, window "evals", look 100, seed as named; solve.json with binder sha256 b58b09c6... and fix sha256 cbfa5582....
Seeds (review point 2): seeds 0-4 only, the same count as the five classification seeds. A task with fewer than 5 launched seeds
in its source is left out and listed. A launched job without a result file (memory kill, wall) counts CENSOR, as in the frozen rules.
Rule (§2.2): task value = median of the 5 B values (evals if solved and below CENSOR, else CENSOR; frozen w2n_score.bval);
covered = task value below CENSOR; m covered tasks sorted ascending; N = the value at 1-based position m - floor(m/3) + 1.
Output: OUT_JSON with N, m, the counts per source, every task value, and the sha256 of every file read.
  --check-only runs every check and prints counts, but computes no N and writes no task values.
usage: w2n_hard_n.py [--check-only] OUT_JSON ROOT:ARM [ROOT:ARM ...]
"""
import hashlib
import json
import os
import statistics as st
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w2n_score import CENSOR, bval, load  # noqa: E402

POOL_SEEDS = (0, 1, 2, 3, 4)
BUDGET = 15000
WINDOW = "evals"
LOOK = 100
BINDER_SHA = "b58b09c62d49d82234cb8ee1062966129e01d755dba26e001525863a147d1584"
FIX_SHA = "cbfa55829cc05f04ad684c3e181b0b9700752bf911ef5ac66ff8bf4333aedccb"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def read_source(root, arm, shas, bad):
    launched = {}
    exits = os.path.join(root, "exits.txt")
    shas[exits] = sha(exits)
    with open(exits) as f:
        for line in f:
            w = line.split()
            if len(w) < 5 or w[0] != arm or not w[3].isdigit() or int(w[3]) not in POOL_SEEDS:
                continue
            launched.setdefault((w[1], w[2]), set()).add(int(w[3]))
    vals, left_out, censored_missing = {}, [], 0
    for (sset, task), seeds in sorted(launched.items()):
        if len(seeds) < len(POOL_SEEDS):
            left_out.append([sset, task, sorted(seeds)])
            continue
        v = []
        for s in POOL_SEEDS:
            p = os.path.join(root, arm, sset, "%s_%d.json" % (task, s))
            r = load(p)
            if r is None:
                censored_missing += 1
                v.append(CENSOR)
                continue
            shas[p] = sha(p)
            sp = p + ".solve.json"
            sv = load(sp)
            why = []
            if r.get("budget") != BUDGET:
                why.append("budget %r" % r.get("budget"))
            if r.get("window") != WINDOW:
                why.append("window %r" % r.get("window"))
            if r.get("look") != LOOK:
                why.append("look %r" % r.get("look"))
            if r.get("seed") != s or r.get("task") != task:
                why.append("seed/task %r/%r" % (r.get("seed"), r.get("task")))
            if sv is None:
                why.append("no solve.json")
            else:
                shas[sp] = sha(sp)
                if sv.get("binder_sha256") != BINDER_SHA:
                    why.append("binder sha")
                if sv.get("notation_fixsolve_sha256") != FIX_SHA:
                    why.append("fix sha")
            if why:
                bad.append([p, why])
            v.append(bval(r))
        vals[(sset, task)] = st.median(v)
    return vals, left_out, censored_missing


def main(argv):
    check_only = argv and argv[0] == "--check-only"
    if check_only:
        argv = argv[1:]
    if len(argv) < 2:
        sys.exit(__doc__)
    out, specs = argv[0], argv[1:]
    shas, bad, sources, pool = {}, [], [], {}
    for spec in specs:
        root, arm = spec.rsplit(":", 1)
        vals, left_out, cm = read_source(root, arm, shas, bad)
        sources.append({"source": "%s:%s" % (os.path.basename(os.path.normpath(root)), arm), "tasks": len(vals),
                        "left_out_fewer_than_5_seeds": left_out, "launched_without_result_counted_CENSOR": cm,
                        "covered": sum(1 for x in vals.values() if x < CENSOR)})
        for k, x in vals.items():
            if k in pool:
                bad.append([str(k), ["task in two sources"]])
            pool[k] = x
    res = {"rule": "N = value at 1-based position m - floor(m/3) + 1 of the m covered pool task values, ascending",
           "pool_seeds": list(POOL_SEEDS), "sources": sources, "files_read": len(shas), "bad_files": bad}
    if bad:
        res["refused"] = "comparability check failed; no N"
        print(json.dumps({k: v for k, v in res.items()}, indent=1))
        sys.exit(2)
    if check_only:
        print(json.dumps(res, indent=1))
        return
    cov = sorted(x for x in pool.values() if x < CENSOR)
    m = len(cov)
    pos = m - m // 3 + 1
    res.update({"m_covered": m, "position_1_based": pos, "N": cov[pos - 1],
                "stratum_in_pool": sum(1 for x in cov if x >= cov[pos - 1]),
                "task_values": {"%s/%s" % k: x for k, x in sorted(pool.items())},
                "sha256": dict(sorted(shas.items()))})
    with open(out, "w") as f:
        json.dump(res, f, indent=1)
    print("written", out)


if __name__ == "__main__":
    main(sys.argv[1:])
