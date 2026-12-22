"""PREREG_Z13_2 §7 reader repeat check (analysis outside the frozen scorer).

Per reader arm, on the 40 repeat items: raw-string identity (the list of all round replies) and parsed-answer identity of each
repeat against the main run, reported separately; right per run over the 4 runs and its max-min.
Usage: reader_repeat.py TEST_DIR
"""
import json
import sys
from pathlib import Path

T = Path(sys.argv[1])
ids = [json.loads(line)["id"] for line in open(T / "test_repeat_items.jsonl")]


def load(p):
    return {r["id"]: r for r in map(json.loads, open(p))}


out = {"items": len(ids)}
for arm in ("rf", "rk"):
    main = load(T / f"test_{arm}.jsonl")
    reps = [load(T / f"test_{arm}_rep{k}.jsonl") for k in (1, 2, 3)]
    runs = [main] + reps
    right = [sum(1 for i in ids if r.get(i, {}).get("valid") and r[i]["score"] == "right") for r in runs]
    per = []
    for k, rep in enumerate(reps, 1):
        raw = sum(1 for i in ids if [x["reply"] for x in main[i]["rounds"]] == [x["reply"] for x in rep[i]["rounds"]])
        first = sum(1 for i in ids if main[i]["rounds"][0]["reply"] == rep[i]["rounds"][0]["reply"])
        parsed = sum(1 for i in ids if main[i].get("parsed") == rep[i].get("parsed"))
        score = sum(1 for i in ids if main[i].get("score") == rep[i].get("score"))
        diff_ids = sorted(i for i in ids if main[i].get("parsed") != rep[i].get("parsed"))
        per.append({"repeat": k, "raw_identical": raw, "first_reply_identical": first, "parsed_identical": parsed,
                    "score_identical": score, "parsed_differs": diff_ids})
    out[arm] = {"right_per_run": right, "max_minus_min": max(right) - min(right),
                "max_minus_min_points": round(100 * (max(right) - min(right)) / len(ids), 2), "repeats": per}
print(json.dumps(out, indent=1))
