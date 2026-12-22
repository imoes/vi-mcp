"""PREREG_CT_Z12_L1B §6: the frozen s2.py eval of arm GR with two differences: every repair round is stored ("info_rounds": [program, report,
budget hit] per call after the first), and the "perm" condition (another item's report) is not run. usage: as `s2.py eval`"""
import random
import sys

import s2 as S


def repair(items, recs, cond, generate, t):
    if cond == "perm":
        return
    SC = S.SC
    st = {i: {"prog": r["gen"], "report": r["report"], "calls": 1, "rounds": [], "done": r["report"] == "budget" or not S.flagged(r["report"])}
          for i, r in enumerate(recs)}
    for rd in range(1, S.REPAIR_ROUNDS + 1):
        todo = [i for i, s in st.items() if not s["done"]]
        if not todo:
            break
        prompts = [S.repair_prompt(items[i]["problem"], S.mask(st[i]["prog"], random.Random(f"mask:{items[i]['id']}:{rd}")), st[i]["report"]) for i in todo]
        for i, (text, hit) in zip(todo, generate(prompts)):
            s, it = st[i], items[i]
            s["calls"] += 1
            if hit:
                s["done"] = True; s["budget"] = True; s["rounds"].append([text, "budget", True]); continue
            s["prog"] = text
            s["report"] = SC.report(it, text)
            s["rounds"].append([text, s["report"], False])
            s["done"] = not S.flagged(s["report"])
    for i, s in st.items():
        recs[i][cond] = (not s.get("budget")) and SC.semantic(items[i], s["prog"])["semantic"]
        recs[i][cond + "_calls"], recs[i][cond + "_rounds"] = s["calls"], s["rounds"]


if __name__ == "__main__":
    assert sys.argv[1] == "eval"
    S.repair = repair
    S.main()
