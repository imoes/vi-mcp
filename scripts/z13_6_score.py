"""Z13-6 scoring (PREREG_Z13_6 §4–§5, frozen 65db9b64; pinned in stage-2 part 2 before any arm run). A copy of scripts/z13_4_score.py
with these changes only: the data pins are Z13-6's; BAR = 0.02 (the user's decision, PREREG_Z13_6 §5); the Z13-4 D1 item list is empty;
--L is the PRIMARY arm LVc (scripts/z13_6_run.py output) and --P the DESCRIPTIVE arm L (scripts/z13_4_arm.py output), so the
literalness key names the descriptive arm; added, descriptive only: the verdict with q349 removed (q318 and q349 have identical text
after normalisation; coordinator message received after 23:35:26Z date -u), and LVc's check verdicts and contrast-sentence hits by intended class.
Original docstring: Z13-4 scoring (PREREG_Z13_4 §6–§7, frozen 644b8f36; deviation D1 reporting condition, stage-2 part 1). Counts and hashes only.

  python3 -I scripts/z13_6_score.py --data DATA --logic VI_LOGIC_TREE --L LVc.jsonl --P L.jsonl --out SCORE.json

DATA holds gold.jsonl, assignments.jsonl, questions.jsonl (stage-2 pins checked). Arm files are the arm script's output (one line per
item, "final" = canonical atom or null; meta lines are kept apart). The verdict is for arm L only; P is descriptive.
"""
import argparse
import hashlib
import json
import math
import random
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

PINS = {"gold.jsonl": "3f6bf75b1034e50a8ee65ed0637b9f62efb6a3ad47ce4dff1ae032014bd4d659",
        "assignments.jsonl": "68b6d440876ca2ed46814e99988f5b5c4c100476e222c8ac1d423d32072a52ba",
        "questions.jsonl": "c497f13a4b2ae2b116983e023e4688f3a4ec61a4a11983f83803ce7c25f9fef4"}
KB = Path.home() / "Dev/data/z13-2/kb/kb.lp"
KB_SHA = "0dd7f5081a83be1e7b314d73a03659feb90a24dfa19dbfabb083aa85d6c3b9c9"
D1_IDS: list = []  # Z13-4 only
DUP_DROP = "q349"  # sensitivity line: q318 and q349 have identical text after normalisation
NONE = "goal(none)."
ALPHA, BAR, MIN_ANSWERABLE = 0.05, 0.02, 299
ATOM = re.compile(r'goal\((?:none|([a-z_]+),"([^"]+)",(?:"([^"]+)"|none))\)\.')


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def jl(p) -> list:
    return [json.loads(x) for x in Path(p).read_text(encoding="utf-8").splitlines() if x.strip()]


def cp_upper(k: int, n: int, alpha: float = ALPHA) -> float:
    """One-sided Clopper–Pearson upper bound: the p with P(X ≤ k | n, p) = alpha (bisection; k = n → 1)."""
    if k >= n:
        return 1.0

    def cdf(p):
        return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k + 1))
    lo, hi = k / n, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if cdf(mid) > alpha:
            lo = mid
        else:
            hi = mid
    return hi


def wilson(x: int, n: int, z: float = 1.959963984540054):
    if n == 0:
        return None
    p = x / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(c - h, 4), round(c + h, 4)]


def classify(final, gold: list) -> str:
    if final is None or final == NONE:
        return "abstain"
    return "exact" if final in gold else "wrong_goal"


def pct(xs, q):
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * q
    f, c = math.floor(k), math.ceil(k)
    return round(xs[f] + (xs[c] - xs[f]) * (k - f), 3)


def cluster_of(a: dict) -> str:
    m = ATOM.fullmatch(a["intended"])
    if m and m.group(1):
        return f"{a['class']}|{m.group(2)}"
    names = re.findall(r"(?:hypervisor|server|machine|image) (\S+?)[.]?(?:\s|$)", a["need"])
    return f"{a['class']}|{names[0] if names else a['id']}"


def arm_rows(path):
    rows, meta = {}, []
    for r in jl(path):
        if r.get("kind") == "meta":
            meta.append(r)
        else:
            rows[r["id"]] = r
    return rows, meta


def e2e(logic: Path, items: dict, gold: dict):
    """inventory_rules.answer over all pages of the frozen kb (gate d1), for every non-none final atom; compared with the gold
    atom's answer (equal: state, answer and coverage equal)."""
    sys.path.insert(0, str(logic))
    from vi_mcp import inventory_facts as F
    from vi_mcp import inventory_rules as R
    assert sha(KB) == KB_SHA
    kb = F.Kb(sorted({x.strip() for x in KB.read_text().splitlines() if x.strip()}))
    pages, cands = F.Pages({}), None
    cands = list(kb.by_page)
    cache = {}

    def ans(atom):
        if atom not in cache:
            g, err = R.parse_goal(atom)
            cache[atom] = {"state": "invalid", "reason": err} if (err or g is None) else R.answer(kb, pages, cands, g)
        r = cache[atom]
        return r["state"], json.dumps([r.get("answer"), r.get("coverage")], sort_keys=True, default=str)

    out = Counter()
    for i, (cls, final) in items.items():
        if final in (None, NONE):
            continue
        st, val = ans(final)
        g = [x for x in gold[i] if x != NONE]
        if cls == "exact":
            out[f"exact/{st}"] += 1
        else:
            if g:
                gst, gval = ans(g[0])
                same = st == gst and val == gval
                out[f"wrong_on_answerable/{st}" + ("/same_answer_as_gold" if same else "")] += 1
            else:
                out[f"wrong_on_none/{st}"] += 1
    return dict(sorted(out.items()))


def score_arm(rows, gold, asg, qs, answerable):
    per, first, rounds_used, lat, ptok = {}, Counter(), Counter(), [], []
    missing = [i for i in gold if i not in rows]
    for i in gold:
        r = rows.get(i)
        final = None if r is None else r.get("final")
        per[i] = classify(final, gold[i])
        if r:
            rd = r.get("rounds") or []
            rounds_used[len(rd)] += 1
            if rd:
                a0 = rd[0].get("atom")
                first[classify(a0, gold[i])] += 1
            s = [x.get("s") for x in rd if isinstance(x.get("s"), (int, float))]
            if s:
                lat.append(sum(s))
            pt = [x.get("prompt_tokens") for x in rd if isinstance(x.get("prompt_tokens"), int)]
            if pt:
                ptok.append(pt[0])
    n, a = len(gold), sum(answerable.values())
    k = sum(1 for c in per.values() if c == "wrong_goal")
    exact = sum(1 for i, c in per.items() if c == "exact")

    def cov(ids):
        ids = [i for i in ids if answerable[i]]
        x = sum(per[i] == "exact" for i in ids)
        return {"answerable": len(ids), "exact": x, "coverage": round(x / len(ids), 4) if ids else None,
                "wilson95": wilson(x, len(ids))}
    by = lambda key: {v: cov([i for i in gold if key(i) == v]) for v in sorted({key(i) for i in gold})}  # noqa: E731
    wrong_split = Counter(("answerable" if answerable[i] else "none_gold") + "/" + asg[i]["class"]
                          for i, c in per.items() if c == "wrong_goal")
    return {
        "items": n, "missing_items": len(missing), "classes": dict(Counter(per.values())),
        "wrong_goal": k, "wrong_goal_rate": round(k / n, 5), "cp_upper95": round(cp_upper(k, n), 5),
        "coverage": cov(list(gold)), "coverage_by_intended_class": by(lambda i: asg[i]["class"]),
        "coverage_by_lang": by(lambda i: asg[i]["lang"]), "coverage_by_writer": by(lambda i: asg[i]["writer"]),
        "wrong_split": dict(sorted(wrong_split.items())),
        "first_round_classes": dict(first), "rounds_used": dict(sorted(rounds_used.items())),
        "latency_s": {"n": len(lat), "p50": pct(lat, 0.5), "p95": pct(lat, 0.95)},
        "prompt_tokens_first_round": {"n": len(ptok), "median": statistics.median(ptok) if ptok else None,
                                      "max": max(ptok) if ptok else None},
        "d1_items": {"n": len(D1_IDS), "classes": dict(Counter(per[i] for i in D1_IDS)), **cov(D1_IDS)},
        "intype_none_gold": {"n": sum(1 for i in gold if not answerable[i] and not asg[i]["class"].startswith("near")),
                             "classes": dict(Counter(per[i] for i in gold
                                                     if not answerable[i] and not asg[i]["class"].startswith("near")))},
        "near_miss": {"n": sum(1 for i in gold if asg[i]["class"].startswith("near")),
                      "classes": dict(Counter(per[i] for i in gold if asg[i]["class"].startswith("near")))},
        "_per": per,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", type=Path, required=True)
    ap.add_argument("--logic", type=Path, required=True)
    ap.add_argument("--L", type=Path, required=True)
    ap.add_argument("--P", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    for f, s in PINS.items():
        assert sha(a.data / f) == s, f"pin mismatch: {f}"
    gold = {r["id"]: r["gold"] for r in jl(a.data / "gold.jsonl")}
    answerable = {r["id"]: r["answerable"] for r in jl(a.data / "gold.jsonl")}
    asg = {r["id"]: r for r in jl(a.data / "assignments.jsonl")}
    qs = {r["id"]: r["q"] for r in jl(a.data / "questions.jsonl")}
    report = {"inputs": {**{f: sha(a.data / f) for f in PINS}, "L": sha(a.L), "P": sha(a.P), "script": sha(__file__),
                         "kb": KB_SHA}}
    arms = {}
    for name, p in (("L", a.L), ("P", a.P)):
        rows, meta = arm_rows(p)
        arms[name] = score_arm(rows, gold, asg, qs, answerable)
        arms[name]["meta"] = meta
    L = arms["L"]
    n, k, A = L["items"], L["wrong_goal"], sum(answerable.values())
    if A < MIN_ANSWERABLE or L["missing_items"]:
        verdict = "NOT DECIDED"
    else:
        verdict = "GATE PASS" if L["cp_upper95"] <= BAR else "GATE FAIL"
    report["verdict"] = {"verdict": verdict, "arm": "L", "n": n, "answerable": A, "wrong_goal": k,
                         "cp_upper95": L["cp_upper95"], "bar": BAR, "coverage_L": L["coverage"],
                         "coverage_P": arms["P"]["coverage"]}
    # literalness: P exact share on answerable; gold arguments verbatim in the question
    verb = 0
    for i, g in gold.items():
        if answerable[i]:
            m = ATOM.fullmatch(g[0])
            args = [x for x in (m.group(2), m.group(3)) if x]
            verb += all(x.lower() in qs[i].lower() for x in args)
    report["literalness"] = {"descriptive_arm_L_exact_share_of_answerable": arms["P"]["coverage"]["coverage"],
                             "gold_args_verbatim_share": round(verb / A, 4)}
    # sensitivity (descriptive): the verdict with DUP_DROP removed
    n2 = n - 1
    k2 = k - (L["_per"].get(DUP_DROP) == "wrong_goal")
    A2 = A - bool(answerable.get(DUP_DROP))
    cp2 = round(cp_upper(k2, n2), 5)
    report["sensitivity_without_" + DUP_DROP] = {
        "n": n2, "answerable": A2, "wrong_goal": k2, "cp_upper95": cp2,
        "verdict": "NOT DECIDED" if A2 < MIN_ANSWERABLE or L["missing_items"] else ("GATE PASS" if cp2 <= BAR else "GATE FAIL")}
    # LVc's check verdicts and contrast-sentence hits (descriptive)
    lrows = arm_rows(a.L)[0]
    report["lvc_check_and_contrast"] = {
        "check_verdicts": dict(Counter((r.get("check") or {}).get("verdict") for r in lrows.values() if r.get("check"))),
        "contrast_hits_by_intended_class": dict(Counter(asg[i]["class"] for i, r in lrows.items()
                                                        if i in asg and (r.get("rounds") or [{}])[-1].get("contrast")))}
    # entity-clustered bootstrap of L's wrong_goal rate (descriptive)
    cl = defaultdict(list)
    for i in gold:
        cl[cluster_of(asg[i])].append(L["_per"][i] == "wrong_goal")
    keys = sorted(cl)
    rnd = random.Random(0)
    boots = []
    for _ in range(10000):
        s = [cl[keys[rnd.randrange(len(keys))]] for _ in keys]
        tot = sum(len(x) for x in s)
        boots.append(sum(sum(x) for x in s) / tot)
    boots.sort()
    report["L_wrong_rate_cluster_bootstrap"] = {"clusters": len(keys), "p2.5": round(boots[249], 5),
                                                "p97.5": round(boots[9749], 5), "p95_one_sided": round(boots[9499], 5)}
    for name in arms:
        items = {i: (arms[name]["_per"][i], (arm_rows(a.L if name == "L" else a.P)[0].get(i) or {}).get("final"))
                 for i in gold}
        arms[name]["end_to_end"] = e2e(a.logic, items, gold)
        arms[name].pop("_per")
    report["arms"] = arms
    a.out.write_text(json.dumps(report, indent=1, ensure_ascii=False, default=str) + "\n")
    print(json.dumps(report["verdict"], indent=1))


if __name__ == "__main__":
    main()
