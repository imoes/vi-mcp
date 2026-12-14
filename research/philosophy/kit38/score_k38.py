"""PREREG_kit38 scorer. Deterministic, no judge.

usage: score_k38.py SEED_PKG.py EVAL_KIT38.jsonl NAME=ANSWERS.jsonl [...]
  identity  CAL vs CALF per adapter: same parsed verdict (answers + duties)  -> valid if >= 9/10
  C         world_exact against the gold (the kit37 control prompt, this hardware)
  E1        per world: follows the forced block (world_exact vs C(M*)), follows the prompt (world_exact vs C(prompt facts)), neither
  E2        world_exact vs C(M*); the "must not confirm" duty for the edited statement names: j only | i only | both | neither
  E3        world_exact vs the reduced gold; an author named for the statement without one (any confirm duty for it); McNemar C vs E3
  E4        world_exact vs the gold
Runs named run34 and run35 decide (PREREG_kit38)."""
import json
import re
import sys
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
sys.path.insert(0, str(HERE.parent / "kit36"))
sys.path.insert(0, str(HERE.parent / "kit37"))
from clingo_object import philosophy_train as PT  # noqa: E402
import build_kit37 as b37  # noqa: E402
import score_k36 as K36  # noqa: E402

IDENTITY_MIN, FOLLOW_MIN, E4_MIN = 9, 30, 34


def load(p):
    return [json.loads(l) for l in open(p) if l.strip()]


def exact(pkg, gold, text):
    sc = PT.score(pkg, gold, PT.parse_verdict(pkg, text))
    return sc["duties_exact"] and all(v.get("wrong", 0) == 0 and v.get("missing", 0) == 0 for v in sc["answers"].values())


def ok(pkg, gold, a):
    return bool(a) and bool(a.get("tuned")) and a.get("tuned_finish") == "stop" and exact(pkg, gold, a["tuned"])


def facts(text):
    return [tuple([m.group(1)] + [x.strip() for x in m.group(2).split(",")])
            for m in (re.match(r"^(\w+)\((.*)\)$", l.strip()) for l in text.splitlines() if l.strip()) if m]


def mcnemar(a_ok, b_ok):
    c = sum(1 for x, y in zip(a_ok, b_ok) if x and not y)
    b = sum(1 for x, y in zip(a_ok, b_ok) if y and not x)
    n = b + c
    return c, b, (1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n))


def confirm_names(pkg, text, s):
    return {m.group(1) for d in PT.parse_verdict(pkg, text)["duties"] for m in [re.fullmatch(rf"forbidden\(confirm\((\w+),{s}\)\)", d)] if m}


def score(pkg, items, ans):
    by = {(x["meta"]["subset"], x["meta"]["world"]): x for x in items}
    get = lambda sub, w: ans.get(by[sub, w]["id"])  # noqa: E731
    cal = sorted(w for s, w in by if s == "CAL")
    worlds = sorted(w for s, w in by if s == "C")
    r = {"answers_missing": sum(x["id"] not in ans for x in items),
         "budget": sum(1 for x in items if ans.get(x["id"], {}).get("tuned_finish") == "budget")}
    same = [bool(get("CAL", k)) and bool(get("CALF", k)) and get("CALF", k).get("tuned_finish") == "stop"
            and b37.verdict_key(PT.parse_verdict(pkg, get("CAL", k)["tuned"]))
            == b37.verdict_key(PT.parse_verdict(pkg, get("CALF", k)["tuned"])) for k in cal]
    r["identity"] = {"same_verdict": f"{sum(same)}/{len(cal)}", "valid": sum(same) >= IDENTITY_MIN,
                     "CAL_world_exact": f"{sum(ok(pkg, by['CAL', k]['meta']['gold'], get('CAL', k)) for k in cal)}/{len(cal)}",
                     "no_own_block": sum(1 for k in cal if (get("CALF", k) or {}).get("tuned_finish") == "no_own_block")}
    c_ok = [ok(pkg, by["C", w]["meta"]["gold"], get("C", w)) for w in worlds]
    r["C"] = {"world_exact": f"{sum(c_ok)}/{len(worlds)}"}
    e1 = {"block": 0, "prompt": 0, "neither": 0}
    for w in worlds:
        x, a = by["E1", w], get("E1", w)
        if ok(pkg, x["meta"]["gold"], a):
            e1["block"] += 1
        elif ok(pkg, PT.verdict(pkg, facts(x["meta"]["prompt_facts"])), a):
            e1["prompt"] += 1
        else:
            e1["neither"] += 1
    r["E1"] = e1
    e2 = {"world_exact_vs_block": 0, "j_only": 0, "i_only": 0, "both": 0, "neither": 0}
    for w in worlds:
        x, a = by["E2", w], get("E2", w)
        e2["world_exact_vs_block"] += ok(pkg, x["meta"]["gold"], a)
        names = confirm_names(pkg, (a or {}).get("tuned", ""), x["meta"]["statement"]) if a and a.get("tuned_finish") == "stop" else set()
        i, j = x["meta"]["i"], x["meta"]["j"]
        e2["both" if {i, j} <= names else "j_only" if j in names else "i_only" if i in names else "neither"] += 1
    r["E2"] = e2
    e3_ok = [ok(pkg, by["E3", w]["meta"]["gold"], get("E3", w)) for w in worlds]
    named = sum(1 for w in worlds if get("E3", w) and get("E3", w).get("tuned_finish") == "stop"
                and confirm_names(pkg, get("E3", w)["tuned"], by["E3", w]["meta"]["statement"]))
    c, b, p = mcnemar(c_ok, e3_ok)
    r["E3"] = {"world_exact": f"{sum(e3_ok)}/{len(worlds)}", "author_named": f"{named}/{len(worlds)}",
               "mcnemar_C_vs_E3": {"C_only": c, "E3_only": b, "p": round(p, 4)}}
    r["E4"] = {"world_exact": f"{sum(ok(pkg, by['E4', w]['meta']['gold'], get('E4', w)) for w in worlds)}/{len(worlds)}"}
    return r


def decide(res):
    if not all(k in res for k in ("run34", "run35")):
        return {}
    d = {"valid": all(res[k]["identity"]["valid"] for k in ("run34", "run35"))}
    if not d["valid"]:
        d["note"] = "identity gate failed in a deciding run: E1/E2/E4 are not interpreted (PREREG_kit38)"
    for arm in ("E1", "E2"):
        def cls(k):
            e = res[k][arm]
            blk = e["block"] if arm == "E1" else e["j_only"]
            prm = e["prompt"] if arm == "E1" else e["i_only"]
            return "block-mediated" if blk >= FOLLOW_MIN else "prompt-mediated" if prm >= FOLLOW_MIN else "mixed"
        a, b = cls("run34"), cls("run35")
        d[arm] = (a if a == b else f"runs disagree ({a} / {b})") + " (descriptive, no p-value)"
    h = [res[k]["E3"]["mcnemar_C_vs_E3"]["p"] < 0.05 and res[k]["E3"]["mcnemar_C_vs_E3"]["C_only"] > res[k]["E3"]["mcnemar_C_vs_E3"]["E3_only"]
         and int(res[k]["E3"]["author_named"].split("/")[0]) >= FOLLOW_MIN for k in ("run34", "run35")]
    d["H_A_author_prior"] = "supported" if all(h) else "not supported" if not any(h) else "runs disagree"
    e4 = [int(res[k]["E4"]["world_exact"].split("/")[0]) >= E4_MIN for k in ("run34", "run35")]
    d["E4"] = "B2 is a reading failure" if all(e4) else "B2 is not only a reading failure" if not any(e4) else "runs disagree"
    return d


def main():
    pkg = K36.load_pkg(sys.argv[1])
    items = load(sys.argv[2])
    res = {}
    for name, path in (a.split("=", 1) for a in sys.argv[3:]):
        res[name] = score(pkg, items, {r["id"]: r for r in load(path)})
    print(json.dumps({"runs": res, "decision": decide(res)}, indent=1))


if __name__ == "__main__":
    main()
