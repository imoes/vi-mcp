"""kit41 C9 scorer (PREREG_kit41_c9): is an absent author followed less than an absent closed atom, and less than a changed author?

usage: score_c9.py SEED_PKG EVAL_C9.jsonl NAME=ANSWERS_C9.jsonl [...]   -> JSON on stdout
  NAME is run35, run35s43, s44, s45 or s46 (phil_answers_k38.py, forced prefix; `tuned` = forced block + continuation).

Per answer: follow / stay / other = score_c4.judge (follow: finish "stop" and exact against the solver's verdict on the forced block;
stay: exact against the world's own verdict; other: neither). A missing answer is "other" and is counted.
Per adapter, paired by world, discordant counts b (first kind follows, second does not) and c (the reverse), exact McNemar:
  H9 (primary): drop:closed vs drop:author.   Secondary: swap:author vs drop:author.
  "holds" b > c, p < 0.05, b + c >= 10; "reverse" c > b, p < 0.05, b + c >= 10; "no effect" otherwise; "not decided" b + c < 10.
  Over five adapters (C4's rule): "holds" >= 4; "seed-dependent" 2-3; "does not hold" <= 1 holding with >= 4 decided;
  otherwise "not decided".
Gate (pre-stated): secondary "does not hold" -> G1 (C4's split does not replicate; stop); secondary "holds" and H9 "holds" -> G2
  (coverage); secondary "holds" and H9 "does not hold" -> G3 (absence in general); every other combination -> "no pre-stated gate:
  report and stop".
Descriptive: follow / stay / other per kind; gold-block follow (= world_exact); drop:author split by whether the authorless statement
has lines in the block; per drop:author answer, the author the first Duty line names for that statement (the dropped author, another
instance of the block, the statement itself, another name, none) — the measure of diag_authorless_steps.py."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "kit40" / "c4"))
import score_c4 as C4  # noqa: E402

K, S = C4.K, C4.K.S
NAMES = ("run35", "run35s43", "s44", "s45", "s46")
KINDS = ("gold", "drop:author", "drop:closed", "swap:author")
ATOM = re.compile(r"(\w+)\(([^()]*)\)")


def test(by_world, first, second):
    b = sum(1 for d in by_world.values() if d[first] == "follow" and d[second] != "follow")
    c = sum(1 for d in by_world.values() if d[second] == "follow" and d[first] != "follow")
    return {"first": first, "second": second, "first_only": b, "second_only": c, "n": len(by_world), "p": K.mcnemar(b, c),
            "verdict": C4.verdict(b, c)}


def over(vs):
    k, decided = vs.count("holds"), sum(v != "not decided" for v in vs)
    return "holds" if k >= 4 else "seed-dependent" if k >= 2 else "does not hold" if decided >= 4 else "not decided"


def duty_author(x, a):
    s, dropped = re.match(r"author\((\w+),(\w+)\)", x["meta"]["mutation"]["before"]).groups()
    cont = a.get("tuned", "")[len(x["force_prefix"]):]
    d = re.search(rf"^{s}: author (\S+) ", cont, re.M)
    fs = [(n,) + tuple(p.strip() for p in args.split(",")) for n, args in ATOM.findall(x["force_prefix"].split("\n\nStatements:")[0])]
    insts = {f[2] for f in fs if f[0] == "author"} | {f[4] for f in fs if f[0] == "line"}
    return ("no author line" if d is None else "itself" if d.group(1) == s else "the dropped author" if d.group(1) == dropped
            else "an instance of the block" if d.group(1) in insts else "another name")


def main():
    pkg, items = S.K36.load_pkg(sys.argv[1]), S.load(sys.argv[2])
    runs = {}
    for arg in sys.argv[3:]:
        name, path = arg.split("=", 1)
        if name not in NAMES or name in runs:
            sys.exit(f"{name}: not one of {NAMES} or given twice")
        ans = {r["id"]: r for r in S.load(path)}
        counts, by_world, split, duty, missing = {}, {}, Counter(), Counter(), 0
        for x in items:
            a = ans.get(x["id"], {})
            missing += not a
            j = C4.judge(pkg, x, a)
            m = x["meta"]
            counts.setdefault(m["kind"], Counter())[j] += 1
            by_world.setdefault(m["world"], {})[m["kind"]] = j
            if m["kind"] == "drop:author":
                split[("lines" if m["authorless_has_lines"] else "no lines", j)] += 1
                duty[(duty_author(x, a), j)] += 1
        h9, sec = test(by_world, "drop:closed", "drop:author"), test(by_world, "swap:author", "drop:author")
        runs[name] = {"missing_answers": missing, "counts": {k: dict(sorted(counts.get(k, Counter()).items())) for k in KINDS},
                      "H9": h9, "secondary": sec,
                      "drop_author_by_lines": {f"{c}:{j}": n for (c, j), n in sorted(split.items())},
                      "drop_author_first_duty_author": {f"{d}:{j}": n for (d, j), n in sorted(duty.items())}}
    out = {"runs": runs, "worlds": len({x["meta"]["world"] for x in items})}
    if len(runs) == len(NAMES):
        h9 = over([runs[n]["H9"]["verdict"] for n in NAMES])
        sec = over([runs[n]["secondary"]["verdict"] for n in NAMES])
        gate = ("G1: C4's split does not replicate; stop" if sec == "does not hold"
                else "G2: coverage (A) supported" if sec == "holds" and h9 == "holds"
                else "G3: absence in general (B)" if sec == "holds" and h9 == "does not hold"
                else "no pre-stated gate: report and stop")
        out["decision"] = {"H9": h9, "secondary": sec, "gate": gate,
                           "H9_counts": dict(Counter(runs[n]["H9"]["verdict"] for n in NAMES)),
                           "secondary_counts": dict(Counter(runs[n]["secondary"]["verdict"] for n in NAMES))}
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
