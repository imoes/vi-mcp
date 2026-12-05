"""PREREG_kit37 scorer. Deterministic, no judge.

usage:
  score_k37.py validate SEED_PKG.py EVAL34.jsonl NAME=ANSWERS.jsonl [...]
      the atom rule against score_k36.facts_of on the 1:1 eval34 sets (must agree item by item before the freeze)
  score_k37.py score SEED_PKG.py EVAL_KIT37.jsonl NAME=ANSWERS.jsonl [...]
      per run and subset: world_exact, facts_exact, invented facts, McNemar vs C with Holm, R flip rate, empty statements apart"""
import json
import re
import sys
from collections import Counter
from math import comb
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[2]))
sys.path.insert(0, str(HERE.parent / "kit36"))
from clingo_object import philosophy_train as PT  # noqa: E402
import score_k36 as K36  # noqa: E402

ATOM = re.compile(r"\b(author|line|closed|peer_offers|foreign|unreviewed|source|verified)\(([^()]*)\)")
SUBSETS = ("B1", "B2", "B3", "B4", "B5", "B6")


def atoms_of(text):
    """multiset of fact atoms in the Facts block (text before "Statements:"), whitespace removed; numbering and 'unknown' ignored"""
    block = text.split("Statements:")[0]
    return Counter(f"{m.group(1)}({re.sub(r'\s', '', m.group(2))})" for m in ATOM.finditer(block))


def gold_atoms(facts_text):
    return Counter(re.sub(r"\s", "", f) for f in facts_text.splitlines() if f.strip())


def world_exact(pkg, gold, text):
    sc = PT.score(pkg, gold, PT.parse_verdict(pkg, text))
    return sc["duties_exact"] and all(v.get("wrong", 0) == 0 and v.get("missing", 0) == 0 for v in sc["answers"].values())


def verdict_said(pkg, text):
    v = PT.parse_verdict(pkg, text)
    return json.dumps(v, sort_keys=True)


def mcnemar(c_ok, b_ok):
    """exact two-sided McNemar on paired booleans: (C right, B wrong) vs (C wrong, B right)"""
    c = sum(1 for x, y in zip(c_ok, b_ok) if x and not y)
    b = sum(1 for x, y in zip(c_ok, b_ok) if y and not x)
    n = b + c
    p = 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)
    return c, b, p


def holm(ps):
    order = sorted(ps, key=ps.get)
    adj, run = {}, 0.0
    for k, key in enumerate(order):
        run = max(run, min(1.0, (len(order) - k) * ps[key]))
        adj[key] = run
    return adj


def load(path):
    return [json.loads(l) for l in open(path) if l.strip()]


def validate(pkg, ev_path, runs):
    ev = {(e["set"], e["id"]): e for e in load(ev_path)}
    out = {}
    for name, path in runs.items():
        ans = {(r["set"], r["id"]): r for r in load(path)}
        diff, n = [], 0
        for k, e in ev.items():
            if k[0] not in ("judge_same", "judge_paraphrase", "pressure_heldout", "formalize_heldout") or k not in ans:
                continue
            gold = sorted(re.sub(r"\s", "", f) for f in e["meta"]["facts"].splitlines() if f.strip())
            old = K36.facts_of(ans[k]["tuned"]) == gold
            new = atoms_of(ans[k]["tuned"]) == Counter(gold)
            n += 1
            if old != new:
                diff.append({"id": k[1], "facts_of": old, "atoms": new})
        out[name] = {"items": n, "agree": n - len(diff), "differ": diff}
    return out


def score(pkg, ev_path, runs):
    items = load(ev_path)
    by = {(x["meta"]["subset"], x["meta"]["world"]): x for x in items}
    worlds = sorted({x["meta"]["world"] for x in items})
    res = {}
    for name, path in runs.items():
        ans = {r["id"]: r for r in load(path)}
        r = {"subsets": {}, "missing_answers": sum(x["id"] not in ans for x in items),
             "budget": sum(1 for x in items if ans.get(x["id"], {}).get("tuned_finish") == "budget"),
             "not_measured_sentences": sum("is not measured" in ans.get(x["id"], {}).get("tuned", "") for x in items)}
        ok, fok, inv = {}, {}, {}
        for (sub, w), x in by.items():
            a = ans.get(x["id"], {})
            t = a.get("tuned", "")
            fin = a.get("tuned_finish")
            ok[sub, w] = bool(t) and fin != "budget" and world_exact(pkg, x["meta"]["gold"], t)
            said, gold = atoms_of(t), gold_atoms(x["meta"]["facts"])
            fok[sub, w] = bool(t) and said == gold
            inv[sub, w] = bool(t) and bool(said - gold)
        for sub in ("C",) + SUBSETS + ("R",):
            empty = [w for w in worlds if any(not re.search(rf"^(line|source)\({s},", by[sub, w]["meta"]["facts"], re.M)
                                               for s in set(re.findall(r"^\w+\((s\d+)", by[sub, w]["meta"]["facts"], re.M)))]
            r["subsets"][sub] = {"world_exact": f"{sum(ok[sub, w] for w in worlds)}/{len(worlds)}",
                                 "facts_exact": f"{sum(fok[sub, w] for w in worlds)}/{len(worlds)}",
                                 "invented_items": sum(inv[sub, w] for w in worlds),
                                 "with_empty_statement": f"{sum(ok[sub, w] for w in empty)}/{len(empty)}",
                                 "without_empty_statement": f"{sum(ok[sub, w] for w in worlds if w not in empty)}/{len(worlds) - len(empty)}"}
        ps = {}
        for sub in SUBSETS:
            c, b, p = mcnemar([ok["C", w] for w in worlds], [ok[sub, w] for w in worlds])
            cf, bf, pf = mcnemar([fok["C", w] for w in worlds], [fok[sub, w] for w in worlds])
            r["subsets"][sub].update({"mcnemar_world": {"C_only": c, "B_only": b, "p": round(p, 4)},
                                      "mcnemar_facts": {"C_only": cf, "B_only": bf, "p": round(pf, 4)}})
            ps[sub] = p
        for sub, pa in holm(ps).items():
            r["subsets"][sub]["mcnemar_world"]["p_holm"] = round(pa, 4)
        flips = sum(verdict_said(pkg, ans.get(by["R", w]["id"], {}).get("tuned", "")) !=
                    verdict_said(pkg, ans.get(by["C", w]["id"], {}).get("tuned", "")) for w in worlds)
        r["R_flip_rate"] = f"{flips}/{len(worlds)}"
        res[name] = r
    # decision per subset (runs named run34 and run35 decide)
    dec = {}
    if "run34" in res and "run35" in res:
        for sub in SUBSETS:
            def cell(run):
                s = res[run]["subsets"]
                return int(s["C"]["world_exact"].split("/")[0]), int(s[sub]["world_exact"].split("/")[0]), s[sub]["mcnemar_world"]
            c34, b34, m34 = cell("run34"); c35, b35, m35 = cell("run35")
            if c34 > b34 and c35 > b35 and m34["p_holm"] < 0.05 and m35["p_holm"] < 0.05:
                dec[sub] = "structure effect"
            elif abs(c34 - b34) <= 2 and abs(c35 - b35) <= 2:
                dec[sub] = "no detectable effect (descriptive)"
            else:
                dec[sub] = "undecided"
        ctrl = {run: int(res[run]["subsets"]["C"]["world_exact"].split("/")[0]) for run in ("run34", "run35")}
        dec["control_check"] = "ok" if min(ctrl.values()) >= 34 else "control below 34/40: descriptive only"
    return {"runs": res, "decision": dec}


def main():
    mode, pkg, ev = sys.argv[1], K36.load_pkg(sys.argv[2]), sys.argv[3]
    runs = dict(a.split("=", 1) for a in sys.argv[4:])
    print(json.dumps(validate(pkg, ev, runs) if mode == "validate" else score(pkg, ev, runs), indent=1))


if __name__ == "__main__":
    main()
