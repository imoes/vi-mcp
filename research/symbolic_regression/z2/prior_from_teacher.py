"""PREREG_Z2_HY: the teacher's samples for one (task, seed) as a prior in prior_s3.py's JSON format, so the frozen binder_g3_prior.py
(arm TH) and its filter variant (arm TF) read it unchanged.
Programs: the `program` field of every teacher_z2 row of that (task, seed) (t1/teacher.extract output, "<=" notation); a program
that does not parse here is counted as unparsed. Shares use prior_s3.shares' formulas (l1s2/prior_s3.py:37-59), restated:
  pred_share[p]["+"/"-"] = share of parsed programs using input p in some body positively / negated;
  answers[a] = {n: parsed programs defining a, cls: {helper: share of those with a rule whose head is not an answer predicate,
                rec: share with a rule whose head occurs in its own body, neg: share with a negated literal}}.
Smoothing is not needed for TH (its last stage is the full vocabulary, so every predicate stays reachable); TF (the binary
surrogate) uses exactly the predicates with a non-zero share.
usage: prior_from_teacher.py TEACHER.jsonl TASKS_PY TASK SEED OUT.json
"""
import json
import re
import sys

ATOM = re.compile(r"(~?)\s*([a-z_][A-Za-z0-9_]*)\s*\(([^()]*)\)")


def parse_program(text):
    """[((head_pred, args), [(sign, pred, args)])] or None. Only predicate use matters for the shares, so a body is read as its
    atoms (an optional ~ then name(args)); comparisons such as (A != B), A != b or (S == small & ...) carry no predicate and are
    skipped. A line without " <= " or with a head that is not one atom makes the program unparsed."""
    rules = []
    for line in (text or "").splitlines():
        if not line.strip():
            continue
        if " <= " not in line:
            return None
        head, body = line.split(" <= ", 1)
        m = re.fullmatch(r"\s*([a-z_][A-Za-z0-9_]*)\s*\(([^()]*)\)\s*", head)
        if not m:
            return None
        lits = [("-" if g[0] else "+", g[1], tuple(x.strip() for x in g[2].split(","))) for g in ATOM.findall(body)]
        rules.append(((m.group(1), tuple(x.strip() for x in m.group(2).split(","))), lits))
    return rules or None


def shares(programs, inputs, answers):
    parsed = [p for p in (parse_program(t) for t in programs) if p]
    n = len(parsed)
    ps = {p: {"+": 0.0, "-": 0.0} for p in inputs}
    for rules in parsed:
        used = {(l[0], l[1]) for _h, body in rules for l in body if l[0] in ("+", "-")}
        for p in inputs:
            for s in ("+", "-"):
                ps[p][s] += (s, p) in used
    for p in ps:
        for s in ps[p]:
            ps[p][s] = round(ps[p][s] / n, 6) if n else 0.0
    ans = {}
    for a in answers:
        defs = [rules for rules in parsed if any(h[0] == a for h, _b in rules)]
        c = {"helper": 0, "rec": 0, "neg": 0}
        for rules in defs:
            c["helper"] += any(h[0] not in answers for h, _b in rules)
            c["rec"] += any(l[0] != "!=" and l[1] == h[0] for h, body in rules for l in body)
            c["neg"] += any(l[0] == "-" for _h, body in rules for l in body)
        k = len(defs)
        ans[a] = {"n": k, "cls": {b: round(v / k, 6) if k else 0.0 for b, v in c.items()}}
    return n, ps, ans


def main(teacher_jsonl, tasks_py, task, seed, out):
    import importlib.util  # noqa: PLC0415
    spec = importlib.util.spec_from_file_location("blind_tasks", tasks_py)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    t = mod.TASKS[task]
    seed = int(seed)
    progs = [r.get("program") or "" for r in map(json.loads, open(teacher_jsonl)) if r["task"] == task and r["seed"] == seed]
    n, ps, ans = shares(progs, sorted(t["inputs"]), sorted(t["answers"]))
    json.dump({"task": task, "seed": seed, "K": len(progs), "parsed": n, "unparsed": len(progs) - n, "source": "teacher_z2",
               "pred_share": ps, "answers": ans}, open(out, "w"))


if __name__ == "__main__":
    main(*sys.argv[1:6])
