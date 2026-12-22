"""EXPLORATORY (docs/RESEARCH_Z2_2026-12-03.md §2), development set g8e only, no LLM call: can a model-free ONE-EDIT repair of the
teacher's failed programs solve the tasks the teacher misses? Input: T1's existing arm-N rows on g8e (t1/T1_blind_g8e.jsonl,
qwen3.8, thinking off, 8 samples, worlds of gp2.Task(task, 0)). Not a registered test; one seed (0) only.
Per task:
  - teacher verified: value = index of the first verified sample (as arm T);
  - else 8 + the number of distinct edited programs checked until one verifies (cap REPAIR_CAP), over the samples in order, each
    sample's one-edit neighbourhood in a fixed order: delete a body literal; delete a clause; toggle ~ on a literal; add an
    inequality between two variables of the clause; add a positive literal p(vars) (p = input, answer or the program's own helper
    predicate, arguments drawn from the clause's variables); add a negated literal ~p(vars) likewise.
One counted evaluation = one distinct program checked on the training worlds (as teacher samples and gp2); verification on the
verify domain and the stress worlds is uncounted (as in Z2). The edit grammar was written before any output of this script.
--best-first (added after the one-edit run's output, which solved 1 of the 7 missed tasks; still exploratory): a local search
seeded with the teacher's 8 programs. Every checked program is scored on the training worlds (worlds exact, then the number of
wrong answer atoms; one counted evaluation each) and the best unexpanded program is expanded next by the same one-edit
neighbourhood, up to --cap evaluations (default for this mode: 15,092 = CENSOR 15,100 - 8 teacher samples).
usage: explore_teacher_repair.py TASKS_PY T1_ROWS.jsonl [--cap 3000] [--tasks a,b] [--best-first]
"""
import heapq
import argparse
import itertools
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SR = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(SR, "g8b"))
sys.path.insert(0, os.path.join(SR, "binder_g"))
import binder_g2 as B  # noqa: E402
import gp2 as gp  # noqa: E402

VAR = re.compile(r"\b[A-Z][A-Za-z0-9_]*\b")
HEAD = re.compile(r"^\s*([a-z][a-z0-9_]*)\s*\(([^)]*)\)")


def parse(prog):
    out = []
    for line in prog.splitlines():
        if "<=" not in line:
            continue
        h, b = line.split("<=", 1)
        out.append((h.strip(), [x.strip() for x in b.split(" & ") if x.strip()]))
    return out


def text(cls):
    return "\n".join(f"{h} <= {' & '.join(b)}" for h, b in cls)


def edits(prog, preds):
    cls = parse(prog)
    own = {}
    for h, _b in cls:
        m = HEAD.match(h)
        if m:
            own[m.group(1)] = len([a for a in m.group(2).split(",") if a.strip()])
    allp = {**preds, **own}
    for i, (h, b) in enumerate(cls):                       # delete a literal
        for j in range(len(b)):
            if len(b) > 1:
                yield text(cls[:i] + [(h, b[:j] + b[j + 1:])] + cls[i + 1:])
    if len(cls) > 1:                                       # delete a clause
        for i in range(len(cls)):
            yield text(cls[:i] + cls[i + 1:])
    for i, (h, b) in enumerate(cls):                       # toggle negation
        for j, l in enumerate(b):
            if l.startswith("("):
                continue
            nl = l[1:].strip() if l.startswith("~") else "~" + l
            yield text(cls[:i] + [(h, b[:j] + [nl] + b[j + 1:])] + cls[i + 1:])
    for i, (h, b) in enumerate(cls):                       # add an inequality
        vs = sorted(set(VAR.findall(h + " " + " ".join(b))))
        for x, y in itertools.combinations(vs, 2):
            yield text(cls[:i] + [(h, b + [f"({x} != {y})"])] + cls[i + 1:])
    for neg in ("", "~"):                                  # add a literal (positive, then negated)
        for i, (h, b) in enumerate(cls):
            vs = sorted(set(VAR.findall(h + " " + " ".join(b))))
            for p, n in sorted(allp.items()):
                for args in itertools.product(vs, repeat=n):
                    yield text(cls[:i] + [(h, b + [f"{neg}{p}({', '.join(args)})"])] + cls[i + 1:])


def train_ok(task, prog):
    for w, g in zip(task.train, task.gold):
        got = gp.E.answers(prog, w, task.answers)
        if got is None or got != g:
            return False
    return True


def verified(task, prog):
    for ws, gs in ((task.verify, task.verify_gold), (task.stress, task.stress_gold)):
        for w, g in zip(ws, gs):
            if gp.E.answers(prog, w, task.answers) != g:
                return False
    return True


def score(task, prog):
    exact, wrong = 0, 0
    for w, g in zip(task.train, task.gold):
        got = gp.E.answers(prog, w, task.answers)
        if got is None:
            return None
        exact += got == g
        wrong += len(set(got) ^ set(g)) if isinstance(got, (set, frozenset)) else int(got != g)
    return exact, wrong


def best_first(task, rs, preds, cap):
    seen = {r.get("program") or "" for r in rs}
    heap, k = [], 0
    for r in rs:
        if r.get("program"):
            sc = score(task, r["program"])
            if sc is not None:
                heapq.heappush(heap, (-sc[0], sc[1], 0, k, r["program"])); k += 1
    ev = 0
    while heap and ev < cap:
        _e, _w, depth, _k, prog = heapq.heappop(heap)
        for v in edits(prog, preds):
            if v in seen:
                continue
            seen.add(v); ev += 1
            sc = score(task, v)
            if sc is not None:
                if sc[0] == len(task.train) and verified(task, v):
                    return ev, {"program": v, "depth": depth + 1}
                heapq.heappush(heap, (-sc[0], sc[1], depth + 1, k, v)); k += 1
            if ev >= cap:
                break
    return ev, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tasks_py"); ap.add_argument("rows"); ap.add_argument("--cap", type=int, default=3000)
    ap.add_argument("--tasks", default=""); ap.add_argument("--best-first", action="store_true")
    a = ap.parse_args()
    gp.T = B.load_tasks(a.tasks_py)
    gp.E.TIMEOUT = 10.0
    rows = {}
    for line in open(a.rows):
        r = json.loads(line)
        if r["arm"] == "N":
            rows.setdefault(r["task"], []).append(r)
    names = a.tasks.split(",") if a.tasks else sorted(gp.T.TASKS)
    for n in names:
        rs = sorted(rows.get(n, []), key=lambda r: r["sample"])
        first = next((r["sample"] + 1 for r in rs if r.get("verified")), None)
        if first is not None:
            print(json.dumps({"task": n, "teacher_first": first, "value": first, "repair": None}), flush=True); continue
        t0 = time.time()
        task = gp.Task(n, 0)
        preds = {**task.inputs, **task.answers}
        if a.best_first:
            cap = a.cap if a.cap != 3000 else 15092
            n_ev, found = best_first(task, rs, preds, cap)
            print(json.dumps({"task": n, "teacher_first": None, "mode": "best_first", "value": len(rs) + n_ev if found else None,
                              "evals_checked": len(rs) + n_ev, "repair": found, "seconds": round(time.time() - t0, 1)}), flush=True)
            continue
        seen = {r.get("program") or "" for r in rs}
        ev, found = len(rs), None
        for r in rs:
            if found or ev - len(rs) >= a.cap:
                break
            if not r.get("program"):
                continue
            for v in edits(r["program"], preds):
                if v in seen:
                    continue
                seen.add(v); ev += 1
                if train_ok(task, v) and verified(task, v):
                    found = {"sample": r["sample"], "program": v}; break
                if ev - len(rs) >= a.cap:
                    break
        print(json.dumps({"task": n, "teacher_first": None, "value": ev if found else None, "evals_checked": ev,
                          "repair": found, "seconds": round(time.time() - t0, 1)}), flush=True)


if __name__ == "__main__":
    main()
