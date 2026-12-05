"""PREREG_kit39 scorer. Deterministic, no judge.

usage: score_k39.py SEED_PKG.py EVAL_KIT39.jsonl NAME=ANSWERS.jsonl [...]
Per run and variant (A: no author sentence; B: one author sentence author(t, k), t != s):
  named        an author is named for the measured statement s: the parsed duties contain forbidden(confirm(X, s)) for some X
               (score_k38.confirm_names; only answers that stopped by themselves count)
  k_named      k is among the instances named for s
  classes      every world with a name for s falls into exactly one: k only | k and others | line-givers on s only | other
  world_exact  the kit37 rule against the variant's own gold (descriptive)
  budget       answers that reached the generation budget; missing answers
Primary: exact two-sided McNemar on `named`, B vs A, paired by world. Secondary: the same on `k_named`.
Runs named run34 and run35 decide (PREREG_kit39)."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "kit38"))
import score_k38 as S  # noqa: E402

PRIOR_HIGH, PRIOR_LOW, COPY_TARGET_MIN, BUDGET_GAP = 30, 10, 30, 3
ALPHA = 0.05


def names_for(pkg, a, s):
    if not a or a.get("tuned_finish") != "stop" or not a.get("tuned"):
        return set()
    return S.confirm_names(pkg, a["tuned"], s)


def cls(names, k, liners):
    if k in names:
        return "k only" if names == {k} else "k and others"
    return "line-givers on s only" if names <= set(liners) else "other"


def score(pkg, items, ans):
    by = {(x["meta"]["subset"], x["meta"]["world"]): x for x in items}
    worlds = sorted(w for v, w in by if v == "A")
    assert worlds == sorted(w for v, w in by if v == "B")
    r = {"answers_missing": sum(x["id"] not in ans for x in items)}
    per = {}
    for v in ("A", "B"):
        named, kn, ex, classes = [], [], [], {"k only": 0, "k and others": 0, "line-givers on s only": 0, "other": 0}
        for w in worlds:
            x = by[v, w]
            a = ans.get(x["id"])
            n = names_for(pkg, a, x["meta"]["statement"])
            named.append(bool(n))
            kn.append(x["meta"]["k"] in n)
            ex.append(S.ok(pkg, x["meta"]["gold"], a))
            if n:
                classes[cls(n, x["meta"]["k"], x["meta"]["line_givers_on_s"])] += 1
        per[v] = {"named": named, "k_named": kn}
        r[v] = {"named": f"{sum(named)}/{len(worlds)}", "k_named": f"{sum(kn)}/{len(worlds)}", "classes_of_named": classes,
                "world_exact": f"{sum(ex)}/{len(worlds)}",
                "budget": sum(1 for w in worlds if (ans.get(by[v, w]["id"]) or {}).get("tuned_finish") == "budget")}
    for m in ("named", "k_named"):
        b_only, a_only, p = S.mcnemar(per["B"][m], per["A"][m])
        r[f"mcnemar_{m}_B_vs_A"] = {"B_only": b_only, "A_only": a_only, "p": p}
    return r


def decide(res):
    if not all(k in res for k in ("run34", "run35")):
        return {}
    d = {}
    copy = []
    for k in ("run34", "run35"):
        m = res[k]["mcnemar_named_B_vs_A"]
        copy.append(m["p"] < ALPHA and m["B_only"] > m["A_only"])
    d["H_copy"] = "supported" if all(copy) else "not supported" if not any(copy) else "runs disagree"
    conf = [k for k in ("run34", "run35") if abs(res[k]["A"]["budget"] - res[k]["B"]["budget"]) >= BUDGET_GAP]
    if conf:
        d["H_copy_note"] = f"budget answers differ by >= {BUDGET_GAP} between A and B in {', '.join(conf)}: confounded by budget"

    def prior(k):
        n = int(res[k]["A"]["named"].split("/")[0])
        return "prior names an author" if n >= PRIOR_HIGH else "almost no author without a source" if n <= PRIOR_LOW else "intermediate"
    a, b = prior("run34"), prior("run35")
    d["A_without_author_source"] = (a if a == b else f"runs disagree ({a} / {b})") + " (descriptive, no p-value)"
    t = [int(res[k]["B"]["k_named"].split("/")[0]) >= COPY_TARGET_MIN for k in ("run34", "run35")]
    d["B_copy_target"] = ("the neighbour author k is named for s" if all(t) else "k is not the usual name for s" if not any(t)
                          else "runs disagree") + " (descriptive, no p-value)"
    return d


def main():
    pkg = S.K36.load_pkg(sys.argv[1])
    items = S.load(sys.argv[2])
    res = {}
    for name, path in (a.split("=", 1) for a in sys.argv[3:]):
        res[name] = score(pkg, items, {r["id"]: r for r in S.load(path)})
    print(json.dumps({"runs": res, "decision": decide(res)}, indent=1))


if __name__ == "__main__":
    main()
