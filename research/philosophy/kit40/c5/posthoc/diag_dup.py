"""descriptive, after scoring: why do changed F1/F3 items miss facts_exact on the split prompts?"""
import json, sys
from collections import Counter
sys.path.insert(0, sys.argv[1] + "/research/philosophy/kit40")
import score_k40 as K
S = K.S
base = {r["id"]: r for r in S.load(sys.argv[2])}
c5 = [r for r in S.load(sys.argv[3])]
kinds = Counter(); shown = 0
for name in sys.argv[5:]:
    ans = {r["id"]: r for r in S.load(f"{sys.argv[4]}/answers_c5_reader_{name}.jsonl")}
    for it in c5:
        x = base[it["meta"].get("base_id", it["id"])] if it["meta"].get("base_id") in base else None
        x = x or next(b for b in base.values() if b["meta"]["facts"] == it["meta"]["facts"] and b["meta"]["family"] == it["meta"]["family"])
        if x["meta"]["family"] not in ("F1", "F3"):
            continue
        world = S.gold_atoms(x["meta"]["facts"])
        got = S.atoms_of(ans[it["id"]].get("tuned", ""))
        if got == world:
            kinds[(name, x["meta"]["family"], "exact")] += 1
            continue
        gw, gg = Counter(world) if not isinstance(world, Counter) else world, Counter(got) if not isinstance(got, Counter) else got
        extra, miss = gg - gw, gw - gg
        k = "dup-only" if not miss and set(extra) <= set(gw) else ("set-equal" if set(gg) == set(gw) else "other")
        kinds[(name, x["meta"]["family"], k)] += 1
        if shown < 2:
            shown += 1
            print(it["id"], "extra", dict(extra), "missing", dict(miss))
            print(ans[it["id"]]["tuned"].split("Statements:")[0][:900]); print("----")
for k, v in sorted(kinds.items()): print(k, v)
