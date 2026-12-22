"""PREREG_CT_EI_A_AMEND1 check of the mutation test's own power: the same mutants (ei_mutants.mutate, same seeds) judged by stage
A's old verify() (20 sparse fact sets). If the old verifier lets semantically different mutants through and the new one does not,
the mutation test can tell them apart. usage: ei_mutants_oldverify.py QUESTIONS.jsonl N -> JSON"""
import collections
import json
import random
import re
import sys

import ei_mutants as M
import ei_verifier as V


def main():
    items = [json.loads(x) for x in open(sys.argv[1], encoding="utf-8")][: int(sys.argv[2])]
    cnt = collections.Counter()
    for it in items:
        rnd = random.Random(f"ct-ei:mutant:{it['id']}")
        item_q = sorted(set(re.findall(r"\b(q\d+)\(", it["facts_prog"])))
        sets, _ = V.audit2_sets(it)
        for kind in M.KINDS:
            m = M.mutate(it["G"], kind, rnd, item_q)
            if m is None:
                continue
            st, ans = V._solve_one(m + "\n" + it["facts_prog"])
            diff = (st, ans) != ("ok", [it["answer"]]) or not V._decide(it, m, sets, "x", 60, item_first=False)["accept"]
            if diff:
                cnt[(kind, "old_accepts" if V.verify(it, m)["accept"] else "old_refuses")] += 1
    out = {k: {"different": cnt[(k, "old_accepts")] + cnt[(k, "old_refuses")], "old_verify_accepts": cnt[(k, "old_accepts")]} for k in M.KINDS}
    out["total_different"] = sum(v["different"] for v in out.values())
    out["total_old_accepts"] = sum(v["old_verify_accepts"] for k, v in out.items() if isinstance(v, dict))
    print(json.dumps({"items": len(items), "by_kind": out}, indent=1))


if __name__ == "__main__":
    main()
