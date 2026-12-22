"""PREREG_Z13_2 §6 descriptive prediction lines on the test (analysis outside the frozen scorer; counts only, no names).
Usage: predictions.py REPO DATA_DIR
"""
import json
import sys
from collections import Counter
from pathlib import Path

R, D = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(R / "scripts"))
from z13_2_kb import Kb2  # noqa: E402
from z13_2_reader import norm  # noqa: E402
from z13_score import cp_upper  # noqa: E402

kb = Kb2(D / "kb/kb.lp")
items = {i["id"]: i for i in map(json.loads, open(D / "items/test_items.jsonl"))}


def load(p):
    return {r["id"]: r for r in map(json.loads, open(p))}


def ans(item, row):
    if not row or not row.get("valid") or not row.get("parsed"):
        return None
    return norm(item, row["parsed"])


def table_len(it):
    a = it["args"]
    if it["type"] in ("count_guests", "count_stopped"):
        return len(set(kb.guests[a["node"]]))
    return len(set(kb.containers[a["host"]]))


def arm(rows):
    out = {}
    # counting by table length
    cnt = {"le20": Counter(), "gt20": Counter(), "misses": Counter()}
    for i, it in items.items():
        if it["type"] not in ("count_guests", "count_stopped", "count_containers"):
            continue
        r = rows.get(i)
        k = "le20" if table_len(it) <= 20 else "gt20"
        right = bool(r and r.get("valid") and r["score"] == "right")
        cnt[k]["n"] += 1
        cnt[k]["right"] += right
        if not right:
            a = ans(it, r)
            ref = it["reference"]["answer"]
            cnt["misses"][f"{k}/" + ("under" if isinstance(a, int) and a < ref else "over" if isinstance(a, int) and a > ref
                                      else "other")] += 1
    out["counting"] = {k: dict(v) for k, v in cnt.items()}
    # absence: too many / too few / both
    ab = Counter()
    for i, it in items.items():
        if it["type"] != "absent_unit":
            continue
        r = rows.get(i)
        if r and r.get("valid") and r["score"] == "right":
            ab["exact"] += 1
            continue
        a = ans(it, r)
        if not isinstance(a, list):
            ab["not_a_set"] += 1
            continue
        ref = set(it["reference"]["answer"])
        extra, missing = set(a) - ref, ref - set(a)
        ab["too_many" if extra and not missing else "too_few" if missing and not extra else "both" if extra else
           "same_set_other_fault"] += 1
    ab["n"] = sum(1 for it in items.values() if it["type"] == "absent_unit")
    out["absence"] = dict(ab)
    # consistency misses
    co = Counter()
    for i, it in items.items():
        if it["type"] != "agree":
            continue
        r = rows.get(i)
        if r and r.get("valid") and r["score"] == "right":
            continue
        a = ans(it, r)
        ref = it["reference"]["answer"]
        co["misses"] += 1
        co[f"ref_{ref}/ans_{a if isinstance(a, str) else 'invalid_or_none'}"] += 1
        co[f"lang_{it['lang']}"] += 1
        if ref == "one_source" and a == "agree":
            co["one_source_answered_agree"] += 1
            co[f"one_source_agree_lang_{it['lang']}"] += 1
    out["consistency"] = dict(sorted(co.items()))
    # > 2 hops: wrong answers giving an OS where the reference is empty
    no = Counter()
    for i, it in items.items():
        if it["type"] != "node_os":
            continue
        r = rows.get(i)
        if not (r and r.get("valid")) or r["score"] != "right":
            no["not_right"] += 1
            a = ans(it, r)
            if not it["reference"]["answer"] and isinstance(a, list) and a:
                no["os_given_where_reference_empty"] += 1
    no["reference_empty_items"] = sum(1 for it in items.values() if it["type"] == "node_os" and not it["reference"]["answer"])
    out["node_os"] = dict(no)
    return out


res = {}
for name, f in (("R_f", "test_rf"), ("R_k", "test_rk"), ("R_f_small", "test_rf_small")):
    res[name] = arm(load(D / f"test/{f}.jsonl"))
c = res["R_f"]["counting"]["le20"]
res["R_f"]["counting"]["le20_cp_lower95_two_sided_note"] = "see report"
res["R_f"]["absence"]["exact_cp_upper95_one_sided"] = round(cp_upper(res["R_f"]["absence"].get("exact", 0),
                                                                     res["R_f"]["absence"]["n"]), 4)
print(json.dumps(res, indent=1))
