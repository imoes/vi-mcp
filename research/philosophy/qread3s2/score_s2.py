"""qread3 stage 2 scorer (PREREG_qread3_stage2). No model, no timings in the output.

usage: score_s2.py PKG_1_2_0.py TEXTS_DIR RUN_QWEN4_DIR [NAME=RUN_DIR ...]
TEXTS_DIR holds worlds.jsonl, texts_{T,W,K}.jsonl, failed_{W,K}.jsonl and audit.jsonl; NAME=RUN_DIR are the D4 readers' run directories.

Exact item: the facts read equal the world's (multiset, copies not removed; score_qread3's `exact`). Right verdict: kollektiv 1.2.0 on the
facts read gives the gold verdict (kit 40's arm 2, as in stage 1). Only the complete attempt of a block counts; void attempts are counted.
Deciding worlds: T all; W and K those that passed the code check and the audit. A writer's rung is "not measurable" if more than 20 % of its
80 worlds are excluded (code check failed, audit fail or unreadable).
D1 W on L10+L20 (deciding worlds): reads >= ceil(0.85 n); partly >= 0.50 n; fails below; T on L10+L20 must reach ceil(0.85 n), else
"no reading (control)". D2 per reader and block: L40 against ceil(0.85 n), Fisher exact two-sided L10 vs L40; "length hurts" if in T or W
L40 is below its bar, below L10's rate, and p < 0.05. D3 W vs K on worlds deciding in both: exact McNemar per rung and pooled; "undetermined"
below 10 discordant pairs pooled. D4 per small reader, T on L10+L20: reads >= ceil(0.85 n), fails < 0.50 n, partly between.
Refusals: 2 clingo missing; 3 the package is not its pin; 4 a needed block (W or T) has no complete attempt for Qwen4."""
import json
import math
import re
import sys
from collections import Counter
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "qread2"), str(HERE.parent / "kit40")]
try:
    import clingo  # noqa: F401
except ImportError:
    sys.stderr.write("refused: clingo cannot be imported\n")
    sys.exit(2)
import s2_common as C  # noqa: E402
import score_k40 as K  # noqa: E402  (arm2; it imports kit 37's atoms_of / gold_atoms as K.S)
from run_qread2 import complete  # noqa: E402

S = K.S
SHARE, HALF_SHARE, MAX_EXCLUDED, MIN_DISCORDANT = 0.85, 0.50, 0.20, 10
ATOM = re.compile(r"\b(author|line|closed|peer_offers|foreign|unreviewed|source|verified)\(([^()]*)\)")


def rows(path):
    p = Path(path)
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


def bar(n):
    return math.ceil(SHARE * n)


def answers(run_dir, block):
    """(answers by id from the complete attempt or None, number of void attempts)"""
    tried = sorted(Path(run_dir).glob(f"{block}.*.jsonl"))
    done = [p for p in tried if complete(p)]
    if not done:
        return None, len(tried)
    return {r["id"]: r for r in rows(done[0]) if r.get("kind") == "answer"}, len(tried) - 1


def per_line(text):
    block = text.split("Statements:")[0]
    out = {}
    for m in re.finditer(r"^\[(\d+)\]\s*(.*)$", block, re.M):
        out[int(m.group(1))] = Counter(f"{a.group(1)}({re.sub(r'\s', '', a.group(2))})" for a in ATOM.finditer(m.group(2)))
    return out


def item(pkg, world, text, ans):
    gold_facts = "\n".join(world["facts"])
    if ans is None:
        return {"answered": False, "exact": False, "right": False}
    exact = S.atoms_of(ans["tuned"]) == S.gold_atoms(gold_facts)
    right = K.arm2(pkg, world["gold"], ans)[0]
    want, got = S.gold_atoms(gold_facts), S.atoms_of(ans["tuned"])
    lines = per_line(ans["tuned"])
    sent = Counter()
    for i, s in enumerate(text["sentences"], 1):
        g = Counter(re.sub(r"\s", "", f) for f in s["facts"])
        sent[f"{len(g)}:n"] += 1
        sent[f"{len(g)}:right"] += int(lines.get(i, Counter()) == g)
    return {"answered": True, "exact": exact, "right": right, "left_out": sum((want - got).values()), "too_many": sum((got - want).values()),
            "sentences": dict(sent)}


def summary(recs):
    out = {"n": len(recs), "exact": sum(r["exact"] for r in recs), "right_verdicts": sum(r["right"] for r in recs),
           "unanswered": sum(not r["answered"] for r in recs), "facts_left_out": sum(r.get("left_out", 0) for r in recs),
           "facts_too_many": sum(r.get("too_many", 0) for r in recs)}
    sent = Counter()
    for r in recs:
        sent.update(r.get("sentences", {}))
    out["sentences_exact_by_facts"] = {k: f"{sent[f'{k}:right']}/{sent[f'{k}:n']}" for k in ("1", "2", "3") if sent[f"{k}:n"]}
    return out


def fisher(a, n1, b, n2):
    """two-sided Fisher exact for a/n1 vs b/n2"""
    k, n = a + b, n1 + n2

    def pr(x):
        return comb(n1, x) * comb(n2, k - x) / comb(n, k)
    obs = pr(a)
    return min(1.0, sum(pr(x) for x in range(max(0, k - n2), min(k, n1) + 1) if pr(x) <= obs * (1 + 1e-9)))


def mcnemar(first_only, second_only):
    n = first_only + second_only
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(first_only, second_only) + 1)) / 2 ** n)


def reading(exact, n, need_bar=True):
    if n == 0:
        return "not measurable"
    return "reads" if exact >= bar(n) else "partly" if exact >= HALF_SHARE * n else "fails"


def score_reader(pkg, worlds, texts, deciding, run_dir, blocks):
    res, recs, voids = {}, {}, {}
    for b in blocks:
        ans, voids[b] = answers(run_dir, b)
        if ans is None:
            res[b] = "no complete attempt"
            continue
        recs[b] = {wid: item(pkg, worlds[wid], t, ans.get(wid)) for wid, t in texts[b].items()}
        res[b] = {}
        for rung in C.RUNGS:
            dec = [recs[b][w] for w in recs[b] if worlds[w]["rung"] == rung and w in deciding[b]]
            exc = [recs[b][w] for w in recs[b] if worlds[w]["rung"] == rung and w not in deciding[b]]
            res[b][rung] = {"deciding": summary(dec), "excluded_worlds": summary(exc)}
    return res, recs, voids


def main():
    pkg = C.load_pkg(sys.argv[1])
    d, qwen4 = Path(sys.argv[2]), sys.argv[3]
    small = dict(a.split("=", 1) for a in sys.argv[4:])
    worlds = {w["id"]: w for w in rows(d / "worlds.jsonl")}
    texts = {b: {t["id"]: t for t in rows(d / f"texts_{b}.jsonl")} for b in ("T", "W", "K")}
    audit = {(a["writer"], a["id"]): a["audit"] for a in rows(d / "audit.jsonl")}
    deciding = {"T": set(texts["T"]), **{b: {w for w in texts[b] if audit.get((b, w)) == "pass"} for b in ("W", "K")}}
    excluded = {b: {rung: 80 - sum(1 for w in deciding[b] if worlds[w]["rung"] == rung) for rung in C.RUNGS} for b in ("W", "K")}
    measurable = {b: {rung: excluded[b][rung] <= MAX_EXCLUDED * C.PER_RUNG for rung in C.RUNGS} for b in ("W", "K")}
    reasons = {b: dict(sorted(Counter([f["why"] for f in rows(d / f"failed_{b}.jsonl")] +
                                      [f"audit {a}" for (wb, _), a in audit.items() if wb == b and a != "pass"]).items())) for b in ("W", "K")}

    q4, recs, voids = score_reader(pkg, worlds, texts, deciding, qwen4, ("W", "T", "K"))
    if not isinstance(q4.get("W"), dict) or not isinstance(q4.get("T"), dict):
        sys.stderr.write("refused: W or T has no complete attempt for Qwen4\n")
        sys.exit(4)

    def low(block, res):
        e = sum(res[block][r]["deciding"]["exact"] for r in ("L10", "L20"))
        n = sum(res[block][r]["deciding"]["n"] for r in ("L10", "L20"))
        return e, n

    w_e, w_n = low("W", q4)
    t_e, t_n = low("T", q4)
    if t_e < bar(t_n):
        d1 = "no reading (control T below its bar)"
    elif not (measurable["W"]["L10"] and measurable["W"]["L20"]):
        d1 = "not measurable"
    else:
        d1 = {"reads": "reads text of another family", "partly": "partly", "fails": "fails"}[reading(w_e, w_n)]

    def d2(res):
        out, hurts = {}, False
        for b in ("T", "W", "K"):
            if not isinstance(res.get(b), dict):
                continue
            l10, l40 = res[b]["L10"]["deciding"], res[b]["L40"]["deciding"]
            p = fisher(l10["exact"], l10["n"], l40["exact"], l40["n"]) if l10["n"] and l40["n"] else None
            below = l40["n"] > 0 and l40["exact"] < bar(l40["n"])
            lower = l10["n"] > 0 and l40["n"] > 0 and l40["exact"] / l40["n"] < l10["exact"] / l10["n"]
            out[b] = {"L40": f"{l40['exact']}/{l40['n']}", "bar": bar(l40["n"]), "L10": f"{l10['exact']}/{l10['n']}", "fisher_p": p,
                      "measurable": b == "T" or measurable[b]["L40"] and measurable[b]["L10"]}
            if b in ("T", "W") and below and lower and p is not None and p < 0.05 and out[b]["measurable"]:
                hurts = True
        return out, "length hurts" if hurts else "length not shown to hurt"

    d2_q4, d2_verdict = d2(q4)
    pairs = {}
    if isinstance(q4.get("K"), dict):
        both = deciding["W"] & deciding["K"]
        for rung in (*C.RUNGS, "pooled"):
            ws = [w for w in both if rung == "pooled" or worlds[w]["rung"] == rung]
            wo = sum(1 for w in ws if recs["W"][w]["exact"] and not recs["K"][w]["exact"])
            ko = sum(1 for w in ws if recs["K"][w]["exact"] and not recs["W"][w]["exact"])
            pairs[rung] = {"n": len(ws), "W": sum(recs["W"][w]["exact"] for w in ws), "K": sum(recs["K"][w]["exact"] for w in ws),
                           "W_only": wo, "K_only": ko, "p": mcnemar(wo, ko)}
        pd = pairs["pooled"]
        d3 = ("undetermined (fewer than 10 discordant pairs)" if pd["W_only"] + pd["K_only"] < MIN_DISCORDANT else
              (f"the writer's family matters ({'K' if pd['K_only'] > pd['W_only'] else 'W'} higher)" if pd["p"] < 0.05 else
               "the writer's family not shown to matter"))
    else:
        d3 = "not measured (K has no complete attempt)"

    d4 = {}
    for name, run in sorted(small.items()):
        res, _, v = score_reader(pkg, worlds, texts, deciding, run, ("W", "T"))
        if not isinstance(res.get("T"), dict):
            d4[name] = {"reading": "not measured", "voids": v}
            continue
        e, n = low("T", res)
        we, wn = low("W", res) if isinstance(res.get("W"), dict) else (None, None)
        d4[name] = {"reading": {"reads": "small reads", "partly": "small partly", "fails": "small fails"}[reading(e, n)],
                    "T_L10_L20": f"{e}/{n}", "bar": bar(n), "W_L10_L20": None if we is None else f"{we}/{wn}", "blocks": res,
                    "length": d2(res)[0], "voids": v}

    print(json.dumps({"decision": {"D1": d1, "D2": d2_verdict, "D3": d3, "D4": {k: v["reading"] for k, v in d4.items()}},
                      "D1_counts": {"W_L10_L20": f"{w_e}/{w_n}", "W_bar": bar(w_n), "W_half": HALF_SHARE * w_n,
                                    "T_L10_L20": f"{t_e}/{t_n}", "T_bar": bar(t_n)},
                      "exclusions": {"excluded_of_80": excluded, "measurable": measurable, "reasons": reasons},
                      "qwen4": q4, "qwen4_voids": voids, "D2": d2_q4, "D3": pairs, "D4": d4}, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
