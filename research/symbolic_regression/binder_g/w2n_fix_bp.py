"""Rerun of the stored arms B and P under the solver fix (docs/PREREG_Z2_W2N_WINDOW_amendment_bp.md).

It reuses the fix runner w2n_window_fix.py unchanged. Only the list of arms is set from outside, to the two arms that reproduce the
stored runs: repro_b (--prune none --window evals --look 100) and repro_p (--prune p1,p2,p3 --window evals --look 100). Every run goes
through w2n_fix_launch.py, so it uses notation_fixsolve.py and the frozen binder_g2_w2n_window.py.

usage:
  w2n_fix_bp.py jobs OUT                            seeds 0-4, seed-major, then set, task, arm (repro_b, repro_p): 1,200 runs
  w2n_fix_bp.py run OUT PY WORKERS [DEADLINE_H]     as w2n_window_fix.py run
  w2n_fix_bp.py prepare OUT FIX_MAIN CHECK_DIR REPORT_DIR
        builds two read-out directories of symlinks, so that the frozen w2n_window.py can read the new runs without writing into
        OUT or FIX_MAIN:
          CHECK_DIR:  jobs.txt, repro_b, repro_p from OUT; bseen, pseen from FIX_MAIN   (for w2n_window.py checkreport)
          REPORT_DIR: bseen, pseen, bwide from FIX_MAIN; exits.txt                       (for w2n_window.py report)
        REPORT_DIR/exits.txt is FIX_MAIN/exits.txt restricted to the seeds 0..k, where k is the last seed for which every repro_b and
        repro_p job of OUT has an exit line. It prints k. If k < 2, it writes nothing and exits 2 (no reading, amendment section 4).
  w2n_fix_bp.py htest REPORT_DIR                    the pre-stated test of H on bonsai_queued (amendment section 5) -> REPORT_DIR/htest.json
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import w2n_window_fix as wf  # noqa: E402
from score_portfolio import CENSOR  # noqa: E402  (the frozen scorer's CENSOR; covered = task value below it, as in w2n_score)

BP_ARMS = ("repro_b", "repro_p")


def jobs(out):
    wf.MAIN_ARMS = BP_ARMS
    wf.jobs(out)


def run(out, py, workers, deadline_h=None):
    wf.run(out, py, workers, deadline_h)


def _link(src, dst):
    if os.path.lexists(dst):
        sys.exit(f"prepare: {dst} exists")
    os.symlink(src, dst)


def prepare(out, fix_main, check_dir, report_dir):
    out, fix_main = os.path.abspath(out), os.path.abspath(fix_main)
    names = {s: wf.task_names(s) for s in wf.SETS}
    lab = wf.exits(out)
    k = -1
    for sd in wf.MAIN_SEEDS:
        if all((a, s, t, sd) in lab for a in BP_ARMS for s in wf.SETS for t in names[s]):
            k = sd
        else:
            break
    print(json.dumps({"bp_seeds_complete": list(range(k + 1))}))
    if k < 2:
        sys.exit(2)
    os.makedirs(check_dir)
    for a in BP_ARMS:
        _link(os.path.join(out, a), os.path.join(check_dir, a))
    _link(os.path.join(out, "jobs.txt"), os.path.join(check_dir, "jobs.txt"))
    for a in ("bseen", "pseen"):
        _link(os.path.join(fix_main, a), os.path.join(check_dir, a))
    os.makedirs(report_dir)
    for a in ("bseen", "pseen", "bwide"):
        _link(os.path.join(fix_main, a), os.path.join(report_dir, a))
    with open(os.path.join(fix_main, "exits.txt")) as f, open(os.path.join(report_dir, "exits.txt"), "w") as g:
        for line in f:
            if int(line.split()[3]) <= k:
                g.write(line)


def htest(report_dir):
    with open(os.path.join(report_dir, "window.json")) as f:
        w = json.load(f)
    c = w["contrasts"]

    def med(contrast, slot):
        z2 = next(x for x in c[contrast]["sets"] if x["set"] == "z2")
        return z2["task_medians"][slot].get("bonsai_queued")

    v = {"B_fix": med("C3_stage1_on_these_seeds", "B"), "P_fix": med("C3_stage1_on_these_seeds", "P"),
         "bseen": med("C1_prune_neutral_window", "B"), "pseen": med("C1_prune_neutral_window", "P"),
         "bwide": med("C2_window_wider", "P")}
    cov = {k: (x is not None and x < CENSOR) for k, x in v.items()}
    f1 = cov["B_fix"]          # falsifier 1: B under the fix covers the task
    f2 = not cov["P_fix"]      # falsifier 2: P under the fix does not cover it
    context = (not cov["pseen"]) and cov["bwide"]
    verdict = ("falsified: B_fix covers bonsai_queued (defect artifact, not a window matter)" if f1 else
               "falsified: P_fix does not cover bonsai_queued (no stage 1 gain to explain on these seeds)" if f2 else
               "not falsified" + ("" if context else " (but the window-run context no longer holds)"))
    rep = {"task_values": v, "covered": cov, "F1_B_fix_covers": f1, "F2_P_fix_misses": f2, "window_context_holds": context,
           "verdict": verdict, "written": wf.stamp()}
    with open(os.path.join(report_dir, "htest.json"), "w") as f:
        json.dump(rep, f, indent=1)
    print(json.dumps({k: rep[k] for k in ("task_values", "verdict")}))


if __name__ == "__main__":
    {"jobs": jobs, "run": run, "prepare": prepare, "htest": htest}[sys.argv[1]](*sys.argv[2:])
