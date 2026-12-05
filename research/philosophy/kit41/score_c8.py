"""kit41 C8 scorer (PREREG_kit41_c8): a seed-selection rule on a blind literal validation set V, tested on a blind literal test set T.

usage: score_c8.py EVAL_C8_V.jsonl EVAL_C8_T.jsonl NAME=READER_V.jsonl,READER_T.jsonl [...]   -> JSON on stdout

facts_exact(item) = the reader answer's Facts-block atoms equal the world's facts as a multiset (score_k37.atoms_of / gold_atoms,
the same measure as kit40's facts_exact). A missing answer counts as not exact and is counted.
Rule (frozen): a seed is ACCEPTED iff facts_exact on V >= 136 of 160 (the kit40 A1 bar, 0.85).
Test: a seed PASSES T iff facts_exact on T >= 136 of 160.
Prediction: every accepted seed passes T and every rejected seed fails T. "confirmed" iff no seed is off the diagonal; otherwise
"not confirmed", with the off-diagonal seeds named. Descriptive: per seed the C3 error classes on V and T (posthoc_k40.classify).
No solver is needed; no timings in the output."""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "kit40"))
import posthoc_k40 as P  # noqa: E402

S, K = P.S, P.K
BAR = 136


def score(items, answers):
    exact, missing, classes = 0, 0, Counter()
    for x in items:
        a = answers.get(x["id"])
        missing += a is None
        text = (a or {}).get("tuned", "")
        exact += S.atoms_of(text) == S.gold_atoms(x["meta"]["facts"])
        rows, _ = P.sentence_rows(x, text)
        for row in rows:
            cls, pos = P.classify(row)
            classes[cls if cls != "substituted" else f"substituted:{','.join(map(str, pos))}"] += 1
    return {"n": len(items), "facts_exact": exact, "ci95": K.clopper_pearson(exact, len(items)), "missing": missing,
            "sentence_classes": dict(sorted(classes.items()))}


def main():
    V, T = S.load(sys.argv[1]), S.load(sys.argv[2])
    assert len(V) == 160 and len(T) == 160 and not ({x["meta"]["world"] for x in V} & {x["meta"]["world"] for x in T})
    runs, table = {}, Counter()
    for arg in sys.argv[3:]:
        name, paths = arg.split("=", 1)
        pv, ptst = paths.split(",")
        rv = score(V, {r["id"]: r for r in S.load(pv)})
        rt = score(T, {r["id"]: r for r in S.load(ptst)})
        accepted, passed = rv["facts_exact"] >= BAR, rt["facts_exact"] >= BAR
        table[f"{'accepted' if accepted else 'rejected'}/{'passes' if passed else 'fails'}_T"] += 1
        runs[name] = {"V": rv, "T": rt, "accepted": accepted, "passes_T": passed, "on_diagonal": accepted == passed}
    off = sorted(n for n, r in runs.items() if not r["on_diagonal"])
    print(json.dumps({"bar": BAR, "runs": runs, "table": dict(sorted(table.items())),
                      "verdict": "confirmed" if runs and not off else "not confirmed", "off_diagonal": off}, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
