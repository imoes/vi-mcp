"""Test of w2n_l3_fresh_score.py on made-up run directories (coordinating session's cases, 2027-01-01):
exactly 35 (met) and exactly 34 (not met); a task with 5 of 10 seeds whose median is below 15,100 (covered, and beside it not
counted with "at least 6 of 10"); a crash label with a result file (must be CENSOR); a missing label (must refuse); a missing gp2
file (named gap, verdict unchanged). Also: an open host ruling, a missing end line and a wrong task-file sha refuse.
usage: test_w2n_l3_fresh_score.py SCRATCH_DIR      (must not exist; left for inspection)
"""
import contextlib
import hashlib
import io
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import w2n_l3_fresh_score as sc  # noqa: E402

NAMES = [f"zf_t{i:02d}" for i in range(40)]
results = []


def check(name, cond, detail=""):
    results.append(cond)
    print(f"{'PASS' if cond else 'FAIL'}  {name}{'  ' + detail if detail else ''}")


def write(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        json.dump(obj, f)


def make_run(root, l3_solved_34):
    """a complete made-up run. L3: tasks 0-33 solved on all seeds; task 34 solved on 5 seeds (evals 100) if l3_solved_34 == 5, on 4
    if 4; task 35: seeds 0-3 solved ok, seed 5 solved file but crash label (counted, it would cover the task), seeds 4 and 6-9 unsolved; tasks 36-39 unsolved.
    P: tasks 0-29 solved, the rest unsolved. gp2 U: tasks 0-19 solved, the rest unsolved."""
    run, g = os.path.join(root, "run"), os.path.join(root, "gp2")
    os.makedirs(run)
    os.makedirs(g)
    tasks = os.path.join(root, "tasks.py")
    with open(tasks, "w") as f:
        f.write("TASKS = {" + ", ".join(f"{n!r}: None" for n in NAMES) + "}\n")
    jobs, ex = [], []
    for arm in ("l3", "p"):
        for i, t in enumerate(NAMES):
            for sd in range(10):
                jobs.append(f"{arm} z2f {t} {sd}")
                if arm == "l3":
                    solved = i < 34 or (i == 34 and sd < l3_solved_34) or (i == 35 and (sd < 4 or sd == 5))
                else:
                    solved = i < 30
                label = "exit1:no-journal-line" if (arm == "l3" and i == 35 and sd == 5) else "ok"
                write(os.path.join(run, arm, "z2f", f"{t}_{sd}.json"),
                      {"solved": solved, "evals": 100 if solved else 15000, "seconds": 10.0 + sd})
                ex.append(f"{arm} z2f {t} {sd} {label} 2027-01-01T00:00:00Z")
    for i, t in enumerate(NAMES):
        for sd in range(10):
            write(os.path.join(g, f"{t}_{sd}_U.json"),
                  {"solved": i < 20, "first_solution": {"evals": 200} if i < 20 else None})
    with open(os.path.join(run, "jobs.txt"), "w") as f:
        f.write("\n".join(jobs) + "\n")
    with open(os.path.join(run, "exits.txt"), "w") as f:
        f.write("\n".join(ex) + "\n")
    with open(os.path.join(run, "stamps.txt"), "w") as f:
        f.write("start 2027-01-01T00:00:00Z workers=5\nend 2027-01-01T01:00:00Z paused=False\n")
    os.environ["W2N_Z2F_TASKS"] = tasks
    os.environ["W2N_Z2F_SHA"] = hashlib.sha256(open(tasks, "rb").read()).hexdigest()
    os.environ["W2N_Z2F_G"] = g
    return run, g


def score(run, out):
    with contextlib.redirect_stdout(io.StringIO()):
        sc.main(run, out, made_up=True)
    return json.load(open(os.path.join(out, "l3_fresh.json")))


def refused(run, out):
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            sc.main(run, out, made_up=True)
    except SystemExit as e:
        return str(e)
    return None


def main(scratch):
    os.makedirs(scratch)
    # A: exactly 35 = 34 full tasks + task 34 with 5 of 10 seeds (median (100 + 15100) / 2 = 7600 < 15100)
    run, g = make_run(os.path.join(scratch, "a"), 5)
    r = score(run, os.path.join(scratch, "a", "out"))
    c = r["criterion"]
    check("exactly 35: met", c["C_L3"] == 35 and c["met"] and c["verdict"] == "met under the goal changed on 2026-12-31",
          f"C_L3 {c['C_L3']}")
    check("task with 5 of 10 seeds covered by the median rule", r["task_medians"]["L3"]["zf_t34"] == 7600.0
          and "zf_t34" in r["reported"]["covered_with_5_of_10"]["L3"])
    check("beside it, at least 6 of 10: L3 34 (task 34 out), P 30", r["reported"]["C_at_least_6_of_10"] == {"L3": 34, "P": 30},
          str(r["reported"]["C_at_least_6_of_10"]))
    check("crash label with a result file is CENSOR (task 35: 4 ok seeds solved, uncovered; with the crash file it would be 5 and covered)",
          r["task_medians"]["L3"]["zf_t35"] >= 15100)
    check("crash label with a result file is listed", r["reported"]["censor_with_result_file"]
          == ["l3 z2f zf_t35 5 exit1:no-journal-line"] and r["reported"]["stops"]["L3"]["exit1:no-journal-line"]["count"] == 1)
    check("reported: C(P) 30, C(G) 20, no gp2 gap", r["reported"]["C_P"] == 30 and r["reported"]["C_G"] == 20
          and r["reported"]["gp2_U_gaps"]["missing_files"] == 0)

    # B: exactly 34 (task 34 solved on only 4 seeds)
    run_b, _ = make_run(os.path.join(scratch, "b"), 4)
    rb = score(run_b, os.path.join(scratch, "b", "out"))
    check("exactly 34: not met", rb["criterion"]["C_L3"] == 34 and not rb["criterion"]["met"]
          and rb["criterion"]["verdict"] == "not met under the goal changed on 2026-12-31")

    # C: a missing gp2 U file is a named gap and does not change the verdict
    run_c, g_c = make_run(os.path.join(scratch, "c"), 5)
    os.remove(os.path.join(g_c, "zf_t00_3_U.json"))
    rc = score(run_c, os.path.join(scratch, "c", "out"))
    check("missing gp2 file: named gap, verdict unchanged", rc["reported"]["gp2_U_gaps"]["jobs"] == ["zf_t00 3"]
          and rc["criterion"]["C_L3"] == 35 and rc["criterion"]["met"])

    # refusals
    run_d, _ = make_run(os.path.join(scratch, "d"), 5)
    lines = open(os.path.join(run_d, "exits.txt")).read().splitlines()
    with open(os.path.join(run_d, "exits.txt"), "w") as f:
        f.write("\n".join(x for x in lines if not x.startswith("p z2f zf_t07 4 ")) + "\n")
    check("missing label: refused", "without a final label" in (refused(run_d, os.path.join(scratch, "d", "out")) or ""))

    run_e, _ = make_run(os.path.join(scratch, "e"), 5)
    with open(os.path.join(run_e, "rulings.txt"), "w") as f:
        f.write("l3 z2f zf_t35 5 host 2027-01-01T02:00:00Z made-up ruling\n")
    check("open host ruling: refused", "open host rulings" in (refused(run_e, os.path.join(scratch, "e", "out")) or ""))

    run_f, _ = make_run(os.path.join(scratch, "f"), 5)
    with open(os.path.join(run_f, "stamps.txt"), "a") as f:
        f.write("start 2027-01-01T03:00:00Z workers=5\n")
    check("no end line after the last start: refused", "no end line" in (refused(run_f, os.path.join(scratch, "f", "out")) or ""))

    run_h, _ = make_run(os.path.join(scratch, "h"), 5)
    os.environ["W2N_Z2F_SHA"] = "0" * 64
    check("wrong task-file sha: refused", "frozen set" in (refused(run_h, os.path.join(scratch, "h", "out")) or ""))

    print(f"{sum(results)} of {len(results)} checks PASS" + ("" if all(results) else "  -- FAILURES"))
    return all(results)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    ok = main(sys.argv[1])
    sys.exit(0 if ok else 1)
