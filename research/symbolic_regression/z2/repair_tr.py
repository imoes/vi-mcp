"""DRAFT for PREREG_Z2_TR (docs/PREREG_Z2_TR_draft.md) — NOT frozen. Arm TR's repair step for ONE (task, seed): a model-free
best-first local search seeded with the teacher's K = 8 samples of that pair (teacher_z2.py rows), run only when none of the 8 is
verified. Design from the development set g8e only (docs/RESEARCH_Z2_2026-12-03.md §2, z2/explore_teacher_repair.py), with the
named defect fixed: samples that do not translate are seeds too, at the lowest priority, so their one-edit neighbours are reached.
  priority of a program: (training worlds exact, descending; wrong answer atoms, ascending; edit depth; insertion order);
  a program that does not translate has exact = -1 and is still expanded when nothing better is left;
  expansion = the one-edit neighbourhood of explore_teacher_repair.edits (unchanged);
  one counted evaluation = one distinct new program scored on the training worlds; the 8 samples themselves are not recounted
  (they are the teacher's 8 evaluations); a program exact on every training world is checked on the verify domain and the stress
  worlds, uncounted (as in Z2 and gp2), and the first that passes is the result;
  cap R evaluations (default 600).
Output OUT.json: {task, seed, solved, repair_evals, program, depth, seconds}. A pair with a verified sample or fewer than 8 rows is
not run (the scorer handles it).
usage: repair_tr.py TASKS_PY TEACHER.jsonl TASK SEED OUT.json [--cap 600]
"""
import argparse
import heapq
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import explore_teacher_repair as X  # noqa: E402  (edits, score, verified; imports gp2 and binder_g2.load_tasks)

gp, B = X.gp, X.B


def repair(task, programs, cap):
    preds = {**task.inputs, **task.answers}
    seen, heap, k = set(programs), [], 0
    for p in programs:
        sc = X.score(task, p) if p else None
        heapq.heappush(heap, (-(sc[0] if sc else -1), sc[1] if sc else 0, 0, k, p)); k += 1
    ev = 0
    while heap and ev < cap:
        _e, _w, depth, _k, prog = heapq.heappop(heap)
        if not prog:
            continue
        for v in X.edits(prog, preds):
            if v in seen:
                continue
            seen.add(v); ev += 1
            sc = X.score(task, v)
            if sc is not None and sc[0] == len(task.train) and X.verified(task, v):
                return ev, v, depth + 1
            heapq.heappush(heap, (-(sc[0] if sc else -1), sc[1] if sc else 0, depth + 1, k, v)); k += 1
            if ev >= cap:
                break
    return ev, None, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tasks_py"); ap.add_argument("teacher"); ap.add_argument("task"); ap.add_argument("seed", type=int)
    ap.add_argument("out"); ap.add_argument("--cap", type=int, default=600)
    a = ap.parse_args()
    rows = sorted((r for r in map(json.loads, open(a.teacher)) if r["task"] == a.task and r["seed"] == a.seed),
                  key=lambda r: r["sample"])
    if len(rows) < 8 or any(r.get("verified") for r in rows):
        sys.exit(f"not a repair pair: {len(rows)} rows, verified={any(r.get('verified') for r in rows)}")
    gp.T = B.load_tasks(a.tasks_py)
    gp.E.TIMEOUT = 10.0
    t0 = time.time()
    task = gp.Task(a.task, a.seed)
    ev, prog, depth = repair(task, [r.get("program") or "" for r in rows[:8]], a.cap)
    json.dump({"task": a.task, "seed": a.seed, "solved": prog is not None, "repair_evals": ev, "program": prog, "depth": depth,
               "cap": a.cap, "seconds": round(time.time() - t0, 1)}, open(a.out, "w"))


if __name__ == "__main__":
    main()
