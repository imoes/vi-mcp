"""DEVELOPMENT (g8h is development material since the user's decision of 2026-12-04; decides nothing): a teacher LIBRARY for the binder.

The teacher's failed samples often define the right helper predicates (a transitive closure, "is superseded", "qualified") even when
the whole program fails. This script collects, for one (task, seed), every helper predicate the teacher's samples define, with its
dependency closure, and keeps the distinct useful ones as extra background predicates for binder-G2 (z2/tl_tasks.py adds their
derived facts to every world). It is the "prior below the vocabulary" of RESEARCH_Z2_2026-12-04 §4, made concrete: the teacher
supplies predicates, the binder searches clauses over them.

Per sample program (gp2 notation, one rule per line): helpers = head predicates that are neither inputs nor answers. A helper is
kept with all rules of the helpers it uses; it is dropped if that closure uses an answer predicate, does not evaluate on a training
world, has arity outside 1..3, or has the extension of an input predicate on every training world. Helpers with equal extensions on
all training worlds are merged (count = number of samples defining it). At most CAP helpers, most frequent first, ties by first
appearance. Uncounted, like the binder's own ranking statistics: it reads only the samples' text and the training worlds.

usage: tl_helpers.py TASKS_PY TASK SEED OUT.json TEACHER.jsonl [TEACHER2.jsonl ...] [--cap 6]
"""
import argparse
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "g8b"))
sys.path.insert(0, os.path.join(HERE, "..", "g8"))
import gp2 as gp  # noqa: E402

PRED = re.compile(r"\b([a-z][a-z0-9_]*)\s*\(")
RULE = re.compile(r"^[a-z][a-z0-9_]*\([^()]*\)\s*(<=\s*[^`]*)?$")


def load_tasks(path):
    spec = importlib.util.spec_from_file_location("blind_tasks", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    sys.modules["blind_tasks"] = mod
    return mod


def rules_of(program):
    out = []
    for line in program.splitlines():
        line = line.strip().rstrip(".")
        if not RULE.match(line):  # prose, markdown or numbered echo lines in the sample text are not rules
            continue
        head = line.split("<=", 1)[0]
        m = PRED.search(head)
        if not m:
            continue
        arity = head.count(",") + 1 if "(" in head else 0
        out.append((m.group(1), arity, line))
    return out


def closure(h, rules, helpers):
    need, seen = [h], set()
    while need:
        p = need.pop()
        if p in seen:
            continue
        seen.add(p)
        for hp, _, text in rules:
            if hp == p:
                body = text.split("<=", 1)[1] if "<=" in text else ""
                need += [q for q in PRED.findall(body) if q in helpers]
    return seen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tasks_py"); ap.add_argument("task"); ap.add_argument("seed", type=int); ap.add_argument("out")
    ap.add_argument("teachers", nargs="+"); ap.add_argument("--cap", type=int, default=6)
    a = ap.parse_args()
    gp.T = load_tasks(a.tasks_py)
    task = gp.Task(a.task, a.seed)
    inputs, answers = task.inputs, task.answers
    samples = []
    for f in a.teachers:
        for line in open(f):
            r = json.loads(line)
            if r["task"] == a.task and r["seed"] == a.seed and r.get("program"):
                samples.append((os.path.basename(f), r["sample"], r["program"]))
    in_ext = {}
    for p, n in inputs.items():
        in_ext[p] = tuple(frozenset(l.replace(" ", "") for l in w.splitlines() if l.startswith(p + "(")) for w in task.train)
    kept, order, dropped = {}, [], {"uses_answer": 0, "no_eval": 0, "arity": 0, "equals_input": 0}
    for j, (src, k, prog) in enumerate(samples):
        rules = rules_of(prog)
        heads = {h for h, _, _ in rules}
        helpers = heads - set(inputs) - set(answers)
        for h in sorted(helpers):
            ar = next(n for hp, n, _ in rules if hp == h)
            if not 1 <= ar <= 3:
                dropped["arity"] += 1; continue
            cl = closure(h, rules, helpers)
            texts = list(dict.fromkeys(t for hp, _, t in rules if hp in cl))  # samples sometimes repeat a rule
            body_preds = {q for t in texts for q in PRED.findall(t.split("<=", 1)[1] if "<=" in t else "")}
            if body_preds & set(answers):
                dropped["uses_answer"] += 1; continue
            new = f"tlh{j}_{h}"
            ren = {q: f"tlh{j}_{q}" for q in cl}
            texts = [PRED.sub(lambda m: ren.get(m.group(1), m.group(1)) + "(", t) for t in texts]
            prog_h = "\n".join(texts)
            ext = []
            for w in task.train:
                got = gp.E.answers(prog_h, w, {new: ar})
                if got is None:
                    break
                ext.append(frozenset(x.replace(new + "(", "@(") for x in got))
            if len(ext) < len(task.train):
                dropped["no_eval"] += 1; continue
            ext = tuple(ext)
            if any(ext == tuple(frozenset(x.replace(p + "(", "@(") for x in e) for e in in_ext[p])
                   for p, n in inputs.items() if n == ar):
                dropped["equals_input"] += 1; continue
            if ext in kept:
                kept[ext]["freq"] += 1
                continue
            kept[ext] = {"name": new, "arity": ar, "rules": texts, "freq": 1, "from": [src, k, h]}
            order.append(ext)
    ranked = sorted(order, key=lambda e: (-kept[e]["freq"], order.index(e)))[: a.cap]
    out = []
    for i, e in enumerate(ranked):
        h = kept[e]
        name = f"tlh{i}"
        texts = [re.sub(r"\btlh\d+_", f"{name}_", t) for t in h["rules"]]
        top = re.sub(r"\btlh\d+_", f"{name}_", h["name"])
        texts = [re.sub(r"\b" + re.escape(top) + r"\(", name + "(", t) for t in texts]
        out.append({"name": name, "arity": h["arity"], "rules": texts, "freq": h["freq"], "from": h["from"]})
    res = {"task": a.task, "seed": a.seed, "samples": len(samples), "distinct": len(kept), "dropped": dropped, "helpers": out}
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1)


if __name__ == "__main__":
    main()
