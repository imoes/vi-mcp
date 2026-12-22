"""Descriptive numbers of RESULT_Z13_2P's post hoc section ("Where the 35B's loss is"), recomputed from the rows. Analysis
outside the frozen scorer, read after scoring; counts only. Standard library only. Works on the internal rows and on the
pseudonymised rows of the examiner artifact alike (it reads types, languages, goal types, check codes and scores, never a name).
Not reproducible from the artifact: the split by "docker" in the host name (the pseudonyms do not keep names).

  python3 z13_2p_extra.py ITEMS_P1 ITEMS_P2 ARMS_DIR > extra_2p.json
  ARMS_DIR holds test_s_t, test_s_p1, test_s_p2, test_s_small_p1, test_s_small_p2, test_rf_t, test_rf_p1, test_rf_p2 (.jsonl)
"""
import json
import sys
from collections import Counter
from pathlib import Path

TYPE = "count_containers"


def jl(p):
    return [json.loads(x) for x in open(p)]


def first_type(r):
    """Internal rows keep the rounds; artifact rows keep goal_first and round_errors."""
    g = r["goal_first"] if "goal_first" in r else (r["rounds"][0].get("goal") if r.get("rounds") else None)
    return (g or ["none"])[0]


def errors(r):
    return r["round_errors"] if "round_errors" in r else [x.get("error") for x in r.get("rounds") or []]


def main(p1, p2, arms):
    A = Path(arms)
    lang = {r["id"]: r["lang"] for r in jl(p1)}
    assert lang == {r["id"]: r["lang"] for r in jl(p2)}
    out = {"type": TYPE}
    for arm in ("test_s_t", "test_s_p1", "test_s_p2", "test_s_small_p1", "test_s_small_p2", "test_rf_t", "test_rf_p1", "test_rf_p2"):
        rows = jl(A / f"{arm}.jsonl")
        t = [r for r in rows if r["id"].split("-")[1] == TYPE]
        o = [r for r in rows if r["id"].split("-")[1] != TYPE]
        right = lambda rr: sum(1 for r in rr if r.get("valid") and r.get("score") == "right")  # noqa: E731
        out[arm] = {"type_n": len(t), "type_right": right(t), "other_n": len(o), "other_right": right(o)}
        if arm.startswith("test_s"):
            out[arm]["type_right_by_lang"] = dict(sorted(Counter(lang[r["id"]] for r in t if r.get("goal_right")).items()))
            out[arm]["type_n_by_lang"] = dict(sorted(Counter(lang[r["id"]] for r in t).items()))
            if arm != "test_s_t":
                fail = [r for r in t if not r.get("goal_right")]
                out[arm]["first_round_type_all"] = dict(sorted(Counter(first_type(r) for r in t).items()))
                out[arm]["first_round_type_failed"] = dict(sorted(Counter(first_type(r) for r in fail).items()))
                out[arm]["failed_round_errors"] = dict(sorted(Counter(json.dumps(errors(r)) for r in fail).items()))
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main(*sys.argv[1:4])
