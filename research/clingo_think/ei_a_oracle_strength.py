"""PREREG_CT_EI_A post hoc diagnosis (not registered): how often the gold program's answer set is EMPTY on verify()'s 20 sparse
fact sets and on audit()'s 200 dense sets, for the stage A training questions. Two programs that both answer nothing agree
trivially, so empty gold answers make a fact set uninformative.
usage: ei_a_oracle_strength.py TRAIN.jsonl [N]"""
import json
import random
import sys

import ei_verifier as V
import s2_score


def main():
    items = [json.loads(x) for x in open(sys.argv[1], encoding="utf-8")][: int(sys.argv[2]) if len(sys.argv) > 2 else 200]
    sp_empty = sp_n = de_empty = de_n = 0
    for it in items:
        rnd = random.Random(f"s2-diff:{it['id']}:0")
        sparse = [V.signature_facts(rnd, it) for _ in range(V.K_FACTS)]
        rnd = random.Random(f"ct-ei:audit:{it['id']}")
        dense = [V.dense_facts(rnd, it) for _ in range(V.AUDIT_FACTS)]
        for f in sparse:
            st, ans = V._solve_one(it["G"] + "\n" + f)
            sp_n += 1; sp_empty += st == "ok" and not ans
        for f in dense:
            st, ans = V._solve_one(it["G"] + "\n" + f)
            de_n += 1; de_empty += st == "ok" and not ans
    print(json.dumps({"items": len(items), "sparse_sets": sp_n, "sparse_gold_empty": sp_empty, "sparse_empty_share": round(sp_empty / sp_n, 4),
                      "dense_sets": de_n, "dense_gold_empty": de_empty, "dense_empty_share": round(de_empty / de_n, 4)}, indent=1))


if __name__ == "__main__":
    main()
