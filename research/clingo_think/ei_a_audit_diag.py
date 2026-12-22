"""PREREG_CT_EI_A post hoc diagnosis (not registered; decides nothing): which kept programs fail audit(), per seed and arm, and how
they differ from the gold program. Reads the stage A results and the training questions only. For each audit failure:
- the first dense fact set where it differs (from audit()'s reason);
- the rule-level difference to G: per head predicate, rules only in G ("missing"), only in the program ("extra"), after
  normalising variable names per rule (X/Y/Z… renamed by first occurrence), whitespace removed;
- whether the program and G differ on the 20 sparse sets of verify() (they must not: the program was accepted).
usage: ei_a_audit_diag.py TRAIN.jsonl RESULTS_DIR OUT.json [--procs 6]"""
import argparse
import collections
import gzip
import json
import re
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

VAR = re.compile(r"\b[A-Z][A-Za-z0-9_]*\b")


def norm_rule(r):
    m = {}
    r = re.sub(r"\s+", "", r)
    return VAR.sub(lambda x: m.setdefault(x.group(0), f"V{len(m)}"), r)


def rules(prog):
    out = collections.defaultdict(set)
    for line in prog.splitlines():
        line = line.strip()
        if ":-" in line and not line.startswith("#"):
            out[line.split("(")[0].split(":-")[0].strip()].add(norm_rule(line))
    return out


def diff(gold, prog):
    g, p = rules(gold), rules(prog)
    d = {}
    for h in sorted(set(g) | set(p)):
        miss, extra = sorted(g.get(h, set()) - p.get(h, set())), sorted(p.get(h, set()) - g.get(h, set()))
        if miss or extra:
            d[h] = {"missing": miss, "extra": extra}
    return d


def work(task):
    import ei_verifier as V  # noqa: PLC0415
    seed, arm, item, prog = task
    a = V.audit(item, prog)
    if a["accept"]:
        return None
    return {"seed": seed, "arm": arm, "id": item["id"], "reason": a["reason"], "diff": diff(item["G"], prog),
            "verify_again": V.verify(item, prog)["accept"], "program": prog, "gold": item["G"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("train"); ap.add_argument("results"); ap.add_argument("out"); ap.add_argument("--procs", type=int, default=6)
    a = ap.parse_args()
    items = {(j := json.loads(x))["id"]: j for x in open(a.train, encoding="utf-8")}
    tasks, n = [], collections.Counter()
    for s in range(10):
        for arm in ("b", "c"):
            with gzip.open(Path(a.results) / f"s{s}" / f"kept_{arm}.jsonl.gz", "rt", encoding="utf-8") as f:
                for line in f:
                    r = json.loads(line)
                    if r["id"] == "variant":
                        continue
                    for p in r["programs"]:
                        tasks.append((s, arm, items[r["id"]], p))
                        n[(s, arm)] += 1
    # ProcessPoolExecutor workers are not daemonic, so audit() may start its own isolated child per program
    with ProcessPoolExecutor(a.procs, mp_context=get_context("forkserver")) as ex:
        fails = [x for x in ex.map(work, tasks, chunksize=20) if x]
    per = collections.Counter((f["seed"], f["arm"]) for f in fails)
    kinds = collections.Counter()
    for f in fails:
        for h, d in f["diff"].items():
            kinds["answer rule" if h == "answer" else ("missing rule" if d["missing"] and not d["extra"] else
                                                      "extra rule" if d["extra"] and not d["missing"] else "changed rule")] += 1
        if not f["diff"]:
            kinds["no rule difference after normalising"] += 1
    out = {"note": "post hoc, not registered", "audited": len(tasks), "failures": len(fails),
           "per_seed_arm": {f"s{s}:{arm}": {"kept": n[(s, arm)], "audit_failures": per[(s, arm)]} for s in range(10) for arm in ("b", "c")},
           "difference_kinds (per differing head)": dict(kinds),
           "verify_again_accepts": sum(f["verify_again"] for f in fails),
           "failures": sorted(fails, key=lambda f: (f["seed"], f["arm"], f["id"]))}
    Path(a.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k != "failures"}, indent=1))


if __name__ == "__main__":
    main()
