"""kit41 C10 scorer (PREREG_kit41_c10): does a non-polar "Against expectations, " in front of a positive fact sentence change how the
reader reads it?

usage: score_c10.py EVAL_C10.jsonl NAME=READER_ANSWERS.jsonl [...]   -> JSON on stdout
  NAME is run35, run35s43, s44, s45 or s46 (phil_answers_k40.py reader).

Per answer, per rewritten sentence (meta.changed): the class of posthoc_k40.classify on posthoc_k40.sentence_rows (one gold atom per
sentence): correct, omitted, extra, wrong_predicate, substituted (with the differing argument positions; position 1 = polarity),
other. A reader answer that did not end at its block (tuned_finish other than "block_end") or is missing counts every sentence as
not correct, and is counted.
A world-arm is "right" when every rewritten sentence of it is correct.
H10 (primary), per adapter, paired by world: b = P right and Q not, c = Q right and P not, exact McNemar.
  "holds" b > c, p < 0.05, b + c >= 10; "reverse" c > b, p < 0.05, b + c >= 10; "no effect" otherwise; "not decided" b + c < 10.
  Over five adapters (C4's rule): "holds" >= 4; "seed-dependent" 2-3; "does not hold" <= 1 holding with >= 4 decided; else
  "not decided".
Gate (pre-stated): H10 "holds" -> G1 (cue word); "does not hold" -> G2 (vocabulary); "seed-dependent" or "not decided" -> G3
  (report and go back to the user).
Descriptive: sentence classes in P and in Q, by verb; Q sentences read with the polarity flipped (substituted at position 1 only);
the unchanged sentences' correct rate in P and in Q (does the prefix spill over?)."""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "kit40"))
import posthoc_k40 as P  # noqa: E402

K, S = P.K, P.S
NAMES = ("run35", "run35s43", "s44", "s45", "s46")
MIN_DISCORDANT = 10


def label(b, c):
    if b + c < MIN_DISCORDANT:
        return "not decided"
    p = K.mcnemar(b, c)
    return "holds" if b > c and p < K.ALPHA else ("reverse" if c > b and p < K.ALPHA else "no effect")


def cls(row):
    c, pos = P.classify(row)
    return "substituted:polarity" if c == "substituted" and pos == [1] else (f"substituted:{pos}" if c == "substituted" else c)


def main():
    items = S.load(sys.argv[1])
    runs = {}
    for arg in sys.argv[2:]:
        name, path = arg.split("=", 1)
        if name not in NAMES or name in runs:
            sys.exit(f"{name}: not one of {NAMES} or given twice")
        ans = {r["id"]: r for r in S.load(path)}
        right, classes, by_verb, rest, missing, unfinished = {}, {}, {}, {}, 0, 0
        for x in items:
            a, m = ans.get(x["id"]), x["meta"]
            missing += a is None
            ok_finish = a is not None and a.get("tuned_finish") == "block_end"
            unfinished += a is not None and not ok_finish
            rows, _ = P.sentence_rows(x, (a or {}).get("tuned", "")) if ok_finish else ([], None)
            changed = set(m["changed"])
            world_right = ok_finish
            for i in m["changed"]:
                c = cls(rows[i - 1]) if ok_finish else "no answer"
                world_right &= c == "correct"
                classes.setdefault(m["arm"], Counter())[c] += 1
                by_verb.setdefault(f"{m['arm']}:{m['verbs'][str(i)]}", Counter())[c] += 1
            if ok_finish:
                for r in rows:
                    if r["i"] not in changed:
                        rest.setdefault(m["arm"], Counter())["correct" if P.classify(r)[0] == "correct" else "not correct"] += 1
            right.setdefault(m["world"], {})[m["arm"]] = world_right
        b = sum(1 for d in right.values() if d["P"] and not d["Q"])
        c = sum(1 for d in right.values() if d["Q"] and not d["P"])
        runs[name] = {"missing_answers": missing, "not_ended_at_block": unfinished,
                      "H10": {"P_only": b, "Q_only": c, "P_right": sum(d["P"] for d in right.values()),
                              "Q_right": sum(d["Q"] for d in right.values()), "n": len(right), "p": K.mcnemar(b, c),
                              "verdict": label(b, c)},
                      "sentence_classes": {k: dict(sorted(v.items())) for k, v in sorted(classes.items())},
                      "by_verb": {k: dict(sorted(v.items())) for k, v in sorted(by_verb.items())},
                      "unchanged_sentences": {k: dict(sorted(v.items())) for k, v in sorted(rest.items())}}
    out = {"runs": runs, "worlds": len({x["meta"]["world"] for x in items})}
    if len(runs) == len(NAMES):
        v = [runs[n]["H10"]["verdict"] for n in NAMES]
        k, decided = v.count("holds"), sum(x != "not decided" for x in v)
        h10 = "holds" if k >= 4 else "seed-dependent" if k >= 2 else "does not hold" if decided >= 4 else "not decided"
        gate = ("G1: cue word (A)" if h10 == "holds" else "G2: vocabulary (B)" if h10 == "does not hold"
                else "G3: report and go back to the user")
        out["decision"] = {"H10": h10, "H10_counts": dict(Counter(v)), "gate": gate}
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
