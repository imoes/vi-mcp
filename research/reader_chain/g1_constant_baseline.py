"""G1's constant-verdict baseline (docs/PREREG_reader_chain_G1.md), counted from gold only. CPU, no model, and no answer file is read.

usage: g1_constant_baseline.py DATA_DIR OUT.json

The items are G1's deciding items: the stage-4 W worlds whose text passed the audit (qread3s4/texts/{worlds,texts_W,audit}.jsonl).
A constant answer gives every item the same spoken verdict. The candidates are the spoken gold verdicts of these items
(philosophy_train.speak of each world's gold). For each candidate, the baseline counts the items it gets right by the scorer's own
comparison (score_k40.exact, the comparison behind score_s2.item's right verdict). The reported baseline is the best candidate's count.
That is an upper bound for any constant answer drawn from the gold verdicts, because the best candidate is chosen after seeing every
item's gold.
A second trivial baseline is a reader that reads nothing ("unknown" on every line): clingo on the empty fact list, compared the same way.
OUT.json holds counts and hashes only.
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "research" / "philosophy" / "kit40")]
import reader_chain as RC  # noqa: E402

PINS = {"qread3s4/texts/worlds.jsonl": None, "qread3s4/texts/texts_W.jsonl": None, "qread3s4/texts/audit.jsonl": None}


def rows(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    data, out = Path(sys.argv[1]), Path(sys.argv[2])
    from score_k40 import exact as verdict_exact
    from clingo_object import philosophy_train as PT
    pkg = RC.load_program(data / "kit42/b2in/kollektiv120.py")
    shas = {k: hashlib.sha256((data / k).read_bytes()).hexdigest() for k in PINS}
    worlds = {w["id"]: w for w in rows(data / "qread3s4/texts/worlds.jsonl")}
    texts = {t["id"] for t in rows(data / "qread3s4/texts/texts_W.jsonl")}
    audit = {a["id"]: a["audit"] for a in rows(data / "qread3s4/texts/audit.jsonl") if a.get("writer") == "W"}
    deciding = sorted(w for w in worlds if w in texts and audit.get(w) == "pass")
    spoken = {w: PT.speak(pkg, worlds[w]["gold"]) for w in deciding}
    candidates = sorted(set(spoken.values()))
    counts = Counter()
    for j, c in enumerate(candidates):
        counts[j] = sum(1 for w in deciding if verdict_exact(pkg, worlds[w]["gold"], c))
    best = max(counts.values()) if counts else 0
    by_rung = {}
    if counts:
        j_best = min(j for j, n in counts.items() if n == best)
        for r in ("L10", "L20", "L40"):
            ids = [w for w in deciding if worlds[w]["rung"] == r]
            by_rung[r] = {"n": len(ids), "right": sum(1 for w in ids if verdict_exact(pkg, worlds[w]["gold"], candidates[j_best]))}
    # second trivial baseline: a reader that reads nothing ("unknown" on every line) -> clingo on the empty fact list
    empty = RC.derive_facts([], pkg)
    empty_right = 0 if empty.failure else sum(1 for w in deciding if verdict_exact(pkg, worlds[w]["gold"], empty.spoken))
    res = {"baseline": "constant verdict (best single spoken gold verdict, chosen after seeing all gold)", "deciding_items": len(deciding),
           "empty_reading_right": empty_right, "empty_reading_failure": empty.failure,
           "distinct_gold_verdicts": len(candidates), "best_constant_right": best,
           "candidates_reaching_best": sum(1 for n in counts.values() if n == best), "best_by_rung": by_rung,
           "count_distribution": dict(sorted(Counter(counts.values()).items())), "inputs_sha256": shas,
           "program_sha256": RC.CHAIN["program"]["sha256"], "answers_read": 0}
    out.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({k: res[k] for k in ("deciding_items", "distinct_gold_verdicts", "best_constant_right", "candidates_reaching_best",
                                          "empty_reading_right", "empty_reading_failure")}))


if __name__ == "__main__":
    main()
