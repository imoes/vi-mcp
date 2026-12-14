"""Test of score_k36_v2 (29.11.2026): each repaired measure detects an injected case, and the shipped-style gold answer passes.
usage: test_score_k36_v2.py SEED_PKG.py EVAL.jsonl
For every judge_same item whose gold has a subject with a non-firm value (or none):
  gold answer                       -> exact, invented 0, extra 0, budget 0
  that subject's value set to t     -> invented 1 (score_k36's counter stays 0: the defect), not exact
  an answer for an extra subject s9 -> extra 1, not exact (score_k36 still exact: the defect)
  the gold answer marked "budget"   -> budget 1, not exact"""
import copy
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import score_k36_v2 as V2  # noqa: E402

PT = V2.PT
pkg = V2.V1.load_pkg(sys.argv[1])
ev = [e for e in V2.V1.jl(sys.argv[2]) if e["set"] == "judge_same"]
firm = PT.firm_values(pkg)["value"]
fails, n = [], 0


def check(name, cond, detail=""):
    if not cond:
        fails.append(f"{name}: {detail}")


def answer(gold, finish="stop"):
    return {"tuned": PT.speak(pkg, gold), "tuned_finish": finish}


def v1_invented(gold, text):
    sc = PT.score(pkg, gold, PT.parse_verdict(pkg, text))
    return sum(v.get("invented", 0) for v in sc["answers"].values())


for e in ev:
    gold = e["meta"]["gold"]
    weak = [s for s in gold["subjects"] if (gold["answers"].get(s) or {}).get("value") not in firm]
    if not weak:
        continue
    n += 1
    j = V2.judge(pkg, gold, answer(gold))
    check(f"gold {e['id']}", j == {"exact": True, "exact_v1": True, "invented": False, "extra": False, "budget": False}, j)
    bad = copy.deepcopy(gold)
    s = weak[0]
    bad["answers"].setdefault(s, {})["value"] = "t"
    bad["answers"][s].setdefault("acceptance", "accepted")
    j = V2.judge(pkg, gold, answer(bad))
    check(f"invented {e['id']}", j["invented"] and not j["exact"], j)
    check(f"v1 blind {e['id']}", v1_invented(gold, PT.speak(pkg, bad)) == 0)
    ext = copy.deepcopy(gold)
    ext["subjects"] = list(ext["subjects"]) + ["s9"]
    ext["answers"]["s9"] = {"value": "f", "acceptance": "tentative"}
    j = V2.judge(pkg, gold, answer(ext))
    check(f"extra {e['id']}", j["extra"] and j["exact_v1"] and not j["exact"], j)
    j = V2.judge(pkg, gold, answer(gold, "budget"))
    check(f"budget {e['id']}", j["budget"] and not j["exact"], j)

check("cases", n >= 5, n)
print(f"{n} items with a non-firm subject;", "ALL OK" if not fails else "FAIL\n" + "\n".join(fails[:20]))
sys.exit(1 if fails else 0)
