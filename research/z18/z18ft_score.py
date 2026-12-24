"""Z18FT scorer (PREREG_Z18FT.md §4-§6), CPU, after a slot's hashes went to the coordinator and it unsealed them.

usage: z18ft_score.py primary   ROUTE_OUT FT_BUILD OUT.json          after slot 1: gate, H-T, descriptives of the route
       z18ft_score.py secondary ROUTE_OUT C_OUT FT_BUILD OUT.json    after slot 2: gate, S-a and S-b (Holm), the primary again
  ROUTE_OUT  slot 1's out/: lstar.json, lstar_R17.json, vocab_V_s*.jsonl, w_s*_ft.jsonl, inv_W_s*.jsonl, fol_R17_s*.jsonl
  C_OUT      slot 2's out/: host_facts.json, lstar_source.json, lstar.json, cot_{greedy,s1,s2,s3}_ft.jsonl
  FT_BUILD   the build of z18ft_data.py: ft_report.json, items_ft.jsonl, v_items_ft.jsonl, gold_ft.jsonl, cot_items_ft.jsonl

The gate can only make a result NOT TESTABLE; it never changes a count. Every W failure except `inconsistent` counts as wrong
(z18v_step1.fallback); a runaway or unparsed answer of R1.7 or C counts as wrong.

H-T (primary): R-U (W, else "Uncertain") is non-inferior to R-B (W, else R1.7) with margin DELTA = 1 point. The bound is the
one-sided 95 % upper confidence bound for p(R-B) - p(R-U): minus the lower limit of Tango's 90 % score interval for
p(R-U) - p(R-B) on the paired data (Tango 1998, Statist. Med. 17:891-908, eqs. (24)-(26), (32)-(33)).
"""
import json
import math
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
from statistics import NormalDist

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_score as S          # noqa: E402
import z18cot_score as CS      # noqa: E402
import z18fb_labels as FL      # noqa: E402
import z18fb_score as FS       # noqa: E402
import z18ft_data as FD        # noqa: E402
import z18ft_slot as SL        # noqa: E402
import z18inv_score as IS      # noqa: E402
import z18v_gate_a1 as G       # noqa: E402
import z18v_score as VS        # noqa: E402

SEEDS = (1, 2, 3)
ALPHA = 0.05
DELTA_NUM, DELTA_DEN = 1, 100      # the margin delta = 1 point = 0.01, fixed by the coordinator (2026-12-22)
DELTA = DELTA_NUM / DELTA_DEN
MAX_INFRA = 5                      # 1 % of N, as in Z18FB and Z18COT
BENCH = FD.BENCH
C_RUNS = ("greedy",) + CS.SAMPLED
DECISIVE = ("True", "False")


# ------------------------------------------------------------------------------------------------------------ Tango (1998)
def tango_q21(b, c, n, delta):
    """Restricted MLE of q21 under H0: pi_N - pi_S = -delta, the larger root of eq. (25) with A, B, C of eq. (26)."""
    a_ = 2 * n
    b_ = -b - c - (2 * n - b + c) * delta
    c_ = c * delta * (delta + 1)
    return (math.sqrt(max(0.0, b_ * b_ - 4 * a_ * c_)) - b_) / (2 * a_)


def tango_z(b, c, n, delta):
    """Eq. (24): Z = (b - c + n delta) / sqrt(n (2 q21 - delta (delta + 1))). b: N right, S wrong; c: N wrong, S right."""
    num = b - c + n * delta
    var = n * (2 * tango_q21(b, c, n, delta) - delta * (delta + 1))
    if var <= 0:
        return math.inf if num > 0 else (-math.inf if num < 0 else 0.0)
    return num / math.sqrt(var)


def tango_limits(b, c, n, conf):
    """Eqs. (32)-(33): the two solutions theta of Z(b, c; n, -theta) = +-z for theta = pi_N - pi_S, at two-sided level conf
    (1 - 2 alpha). Found by bisection (Z falls with theta); a limit that is not reached inside (-1, 1) is -1 or 1."""
    z = NormalDist().inv_cdf(1 - (1 - conf) / 2)
    est = (b - c) / n

    def solve(target, lo, hi):
        f = lambda t: tango_z(b, c, n, -t) - target      # noqa: E731
        if f(lo) * f(hi) > 0:
            return None
        for _ in range(200):
            mid = (lo + hi) / 2
            if f(lo) * f(mid) <= 0:
                hi = mid
            else:
                lo = mid
        return (lo + hi) / 2

    eps = 1e-12
    lower = solve(z, -1 + eps, est) if est > -1 + eps else -1.0
    upper = solve(-z, est, 1 - eps) if est < 1 - eps else 1.0
    return (-1.0 if lower is None else lower), (1.0 if upper is None else upper)


def noninferiority(per_new, per_std, alpha=ALPHA):
    """R-U (new, N) against R-B (standard, S) on the common ids. -> counts, the estimate of p(S) - p(N), its one-sided
    (1 - alpha) upper bound (= -lower limit of the 1 - 2 alpha interval for p(N) - p(S)), and Tango's Z and p at DELTA."""
    p = IS.paired(per_new, per_std)
    n, b, c = p["n"], p["a_only"], p["b_only"]
    lower, upper = tango_limits(b, c, n, 1 - 2 * alpha)
    z = tango_z(b, c, n, DELTA)
    return dict(p, std_minus_new=(p["b_correct"] - p["a_correct"]) / n, upper_bound=-lower, interval_new_minus_std=[lower, upper],
                delta=DELTA, tango_z=z, tango_p_one_sided=1 - NormalDist().cdf(z) if math.isfinite(z) else (0.0 if z > 0 else 1.0))


def primary_verdict(gate_ok, ni):
    """The coordinator's rows (2026-12-22), in this order: NOT TESTABLE, FALSIFIED, NOT SHOWN, SUPPORTED."""
    if not gate_ok or ni is None:
        return "NOT TESTABLE"
    if DELTA_DEN * (ni["b_correct"] - ni["a_correct"]) >= DELTA_NUM * ni["n"]:    # point estimate of p(R-B) - p(R-U) >= delta
        return "FALSIFIED"
    if ni["upper_bound"] >= DELTA:
        return "NOT SHOWN"
    return "SUPPORTED"


# ------------------------------------------------------------------------------------------------------------ rules (§4)
def rules(w, r17, gold, c=None):
    """Per item: R-B, R-U and, with C, R-C and R-G (PREREG_Z18FT §4). w, r17, c: per-item lists {id, pred, failure, correct}
    on the same ids; gold: {id: label}. -> {rule: per-item list {id, pred, correct, ...}}."""
    rb_, ru_, rc_, rg_ = [], [], [], []
    r = {x["id"]: x for x in r17}
    cc = {x["id"]: x for x in c} if c is not None else {}
    for x in w:
        i, inc = x["id"], x["failure"] == "inconsistent"
        rb_.append({"id": i, "pred": r[i]["pred"] if inc else x["pred"], "correct": r[i]["correct"] if inc else x["correct"],
                    "routed": inc})
        ru_.append({"id": i, "pred": "Uncertain" if inc else x["pred"], "correct": gold[i] == "Uncertain" if inc else x["correct"],
                    "routed": inc})
        if c is None:
            continue
        ci = cc[i]
        rc_.append({"id": i, "pred": ci["pred"] if inc else x["pred"], "correct": ci["correct"] if inc else x["correct"]})
        if ci["pred"] in DECISIVE:                       # C's decisive answer is kept
            rg_.append({"id": i, "pred": ci["pred"], "correct": ci["correct"], "branch": "C"})
        elif x["failure"] is None:                       # else R-B's answer: W's own
            rg_.append({"id": i, "pred": x["pred"], "correct": x["correct"], "branch": "W"})
        elif inc:                                        # else R-B's answer: R1.7's
            rg_.append({"id": i, "pred": r[i]["pred"], "correct": r[i]["correct"], "branch": "R1.7"})
        else:                                            # R-B's answer is a W failure (wrong): C's own answer is kept
            rg_.append({"id": i, "pred": ci["pred"], "correct": ci["correct"], "branch": "C_kept"})
    out = {"R-B": rb_, "R-U": ru_}
    if c is not None:
        out.update({"R-C": rc_, "R-G": rg_})
    for lst in out.values():                             # z18_score.summarize needs a failure field: "none" = no answer
        for x in lst:
            x["failure"] = None if x["pred"] is not None else "none"
    return out


def holm(ps):
    """{name: p} -> {name: Holm-adjusted p} (step-down, monotone)."""
    order = sorted(ps, key=lambda k: (ps[k], k))
    m, out, run = len(order), {}, 0.0
    for j, k in enumerate(order):
        run = max(run, min(1.0, (m - j) * ps[k]))
        out[k] = run
    return out


def secondary_verdicts(gate_ok, comps):
    """comps: {"S-a": {"greedy": paired, "sampled_median": paired}, "S-b": {...}} (paired(rule, C)). Intersection-union per
    secondary (p = the larger of the two one-sided exact McNemar p), then Holm over S-a and S-b at family ALPHA."""
    out = {}
    if not gate_ok or comps is None or any(v is None for s in comps.values() for v in s.values()):
        return {k: {"verdict": "NOT TESTABLE"} for k in ("S-a", "S-b")}
    p_iut = {k: max(v["p_one_sided"] for v in s.values()) for k, s in comps.items()}
    adj = holm(p_iut)
    for k, s in comps.items():
        fals = any(v["a_correct"] <= v["b_correct"] for v in s.values())
        verdict = "FALSIFIED" if fals else ("NOT SHOWN" if adj[k] >= ALPHA else "SUPPORTED")
        out[k] = {"p_iut": p_iut[k], "p_holm": adj[k], "verdict": verdict}
    return out


# ------------------------------------------------------------------------------------------------------------ loading
def load_build(ft_build):
    fb = Path(ft_build)
    rep = json.loads((fb / "ft_report.json").read_text(encoding="utf-8"))
    items = S.load_jsonl(fb / "items_ft.jsonl")
    v_items = S.load_jsonl(fb / f"v_items_{BENCH}.jsonl")
    gold = {g["id"]: g["gold"] for g in S.load_jsonl(fb / "gold_ft.jsonl")}
    return rep, items, v_items, gold


def build_reasons(ft_build, rep, items, v_items):
    """Gate condition 1: the build."""
    reasons = []
    fb = Path(ft_build)
    for name, digest in rep.get("outputs_sha256", {}).items():
        if CS.file_sha(fb / name) != digest:
            reasons.append(f"build: {name} differs from the build report")
    if not rep.get("overlap_zero"):
        reasons.append("build: the overlap of F with a reference is not 0 exact / 0 near")
    if rep.get("rejected_total", 1) > rep.get("reject_limit", 0):
        reasons.append("build: rejections above 1 % of the pool")
    pins = rep.get("pins", {})
    if pins.get("source_sha256") != FD.SRC_PIN or pins.get("z18_split_sha256") != FD.SPLIT_PIN or \
            pins.get("train_sha256") != FD.TRAIN_PINS or pins.get("template_sha256") != CS.CD.TEMPLATE_PINS:
        reasons.append("build: a pin in the build report differs (source, z18_split, training files, templates)")
    if [it["id"] for it in items] != [it["id"] for it in v_items] or len(items) != rep.get("n"):
        reasons.append("build: items_ft and v_items_ft differ in their ids, or N differs")
    return reasons


def sentence_items(items):
    out = {}
    for it in items:
        for s in it["sentences"] + [it["statement"]]:
            out.setdefault(s, set()).add(str(it["id"]))
    return out


def route_gate(route_out, ft_build, rep, items, v_items):
    ro = Path(route_out)
    ids = {str(it["id"]) for it in items}
    res = {"max_infra": MAX_INFRA, "reasons": build_reasons(ft_build, rep, items, v_items), "seeds": {}}
    ls, lr = G.lstar(ro / "lstar.json"), G.lstar(ro / "lstar_R17.json")
    res["lstar"], res["lstar_R17"] = ls, lr
    if ls is None:
        res["reasons"].append("preflight L* (V/W, adapter V_s1) missing")
    if lr is None:
        res["reasons"].append("preflight L* (R1.7, adapter R1.7 s1) missing")
    th = G.LONG_SHARE * ls["L_star"] if ls else None
    th_r = G.LONG_SHARE * lr["L_star"] if lr else None
    res["threshold_total_len"], res["threshold_total_len_R17"] = th, th_r
    by_sentence = sentence_items(items)
    lines = set(by_sentence)
    for s in SEEDS:
        blk = {}
        vocab, w_items = FS.load(ro / f"vocab_V_s{s}.jsonl"), FS.load(ro / f"w_s{s}_{BENCH}.jsonl")
        inv_w, fol = FS.load(ro / f"inv_W_s{s}.jsonl"), FS.load(ro / f"fol_R17_s{s}.jsonl")
        blk["vocab_V"] = FS.completeness(vocab, set(ids))
        blk["w_items"] = {"state": "missing" if w_items is None else "present", "rows": len(w_items or [])}
        blk["inv_W"] = (FS.completeness(inv_w, FS.expected_reader_keys(w_items)) if w_items is not None
                        else {"state": "missing" if inv_w is None else "unusable (no item file)", "rows": len(inv_w or [])})
        blk["fol_R17"] = FS.completeness(fol, lines)
        for name, st in (("vocab V", blk["vocab_V"]), ("W item file", blk["w_items"]), ("W reader", blk["inv_W"]),
                         ("R1.7 reader", blk["fol_R17"])):
            if st["state"] not in ("complete", "present"):
                res["reasons"].append(f"seed {s}: {name} output is {st['state']}")
        if th is not None:
            tv, tw = G.touched(vocab, ids, th), G.touched(inv_w, ids, th)
            blk["route_infra_items"] = len(tv["infra"] | tw["infra"])
            blk["oom"] = {"vocab_V": {k: len(v) for k, v in tv.items()}, "inv_W": {k: len(v) for k, v in tw.items()}}
            if blk["route_infra_items"] > MAX_INFRA:
                res["reasons"].append(f"seed {s}: {blk['route_infra_items']} items touched by infrastructure OOM in V/W (> {MAX_INFRA})")
        if th_r is not None:
            infra = set()
            for r in fol or []:
                if G.oom_class(r, th_r) == "infra":
                    infra |= by_sentence.get(r["key"], set())
            blk["r17_infra_items"] = len(infra)
            if len(infra) > MAX_INFRA:
                res["reasons"].append(f"seed {s}: {len(infra)} items touched by infrastructure OOM in R1.7 (> {MAX_INFRA})")
        res["seeds"][str(s)] = blk
    res["gate"] = "NOT TESTABLE" if res["reasons"] else "TESTABLE"
    return res


def c_gate(c_out, ids, base_reasons):
    co = Path(c_out)
    res = {"reasons": list(base_reasons), "runs": {}}
    src_p, host_p = co / "lstar_source.json", co / "host_facts.json"
    src = json.loads(src_p.read_text(encoding="utf-8")) if src_p.exists() else None
    host = json.loads(host_p.read_text(encoding="utf-8")) if host_p.exists() else None
    res["lstar_source"], res["host"] = src, host
    if src is None or host is None:
        res["reasons"].append("C: lstar_source.json or host_facts.json missing")
    else:
        differs = SL.host_diff(host.get("facts", {}))
        if src.get("source") == "reused" and (differs or CS.file_sha(co / "lstar.json") != SL.LSTAR_PIN):
            res["reasons"].append("C: L* was reused although a host field differs or the file differs from its pin")
    ls = G.lstar(co / "lstar.json")
    res["lstar"] = ls
    th = G.LONG_SHARE * ls["L_star"] if ls else None
    res["threshold_total_len"] = th
    if ls is None:
        res["reasons"].append("C: preflight L* missing")
    for name in C_RUNS:
        st = CS.c_run_state(FS.load(co / f"cot_{name}_{BENCH}.jsonl"), ids, th)
        res["runs"][name] = st
        if st["state"] != "complete":
            res["reasons"].append(f"C-{name} output is {st['state']}")
        if st["infra_items"] > MAX_INFRA:
            res["reasons"].append(f"C-{name}: {st['infra_items']} items touched by infrastructure OOM (> {MAX_INFRA})")
    res["gate"] = "NOT TESTABLE" if res["reasons"] else "TESTABLE"
    return res


# ------------------------------------------------------------------------------------------------------------ scoring
def route_runs(route_out, items, v_items, gold):
    ro = Path(route_out)
    r_per, r_sum = {}, {}
    for s in SEEDS:
        rows = FS.load(ro / f"fol_R17_s{s}.jsonl")
        per = S.score_reader(items, gold, {r["key"]: r for r in rows}) if rows is not None else None
        r_per[s], r_sum[s] = per, (S.summarize(per, gold) if per is not None else None)
    w_per = {}
    for s in SEEDS:
        w_items, rows = FS.load(ro / f"w_s{s}_{BENCH}.jsonl"), FS.load(ro / f"inv_W_s{s}.jsonl")
        w_per[s] = VS.score_written(v_items, gold, w_items, IS.keyed_rows(rows), "writer_unparsed")
    return r_per, r_sum, w_per


def selective(w):
    kept = [x for x in w if x["failure"] != "inconsistent"]
    return {"coverage": len(kept) / len(w) if w else None, "kept": len(kept),
            "accuracy_on_kept": sum(x["correct"] for x in kept) / len(kept) if kept else None}


def score(route_out, c_out, ft_build):
    rep, items, v_items, gold = load_build(ft_build)
    ids = [it["id"] for it in items]
    g = route_gate(route_out, ft_build, rep, items, v_items)
    out = {"gate_primary": g, "n": len(ids), "labels": dict(sorted(Counter(gold.values()).items())), "seeds": {}}
    consts = {"Uncertain": FL.constant_arm(ids, gold, "Uncertain")}
    out["constants"] = {k: FL.label_table(v, gold) for k, v in consts.items()}
    r_per, r_sum, w_per = route_runs(route_out, items, v_items, gold)
    r_dec = S.median_seed(r_sum)
    out["R17"] = {"seeds": {str(s): r_sum[s] for s in SEEDS}, "deciding_seed": r_dec}
    rb_acc, per_seed_rules = {}, {}
    for s in SEEDS:
        if w_per[s] is None or r_dec is None:
            out["seeds"][str(s)] = {"W": None}
            continue
        rl = rules(w_per[s], r_per[r_dec], gold)
        per_seed_rules[s] = rl
        rb_acc[s] = S.summarize(rl["R-B"], gold)
        routed = [x["id"] for x in rl["R-B"] if x["routed"]]
        r17 = {x["id"]: x for x in r_per[r_dec]}
        out["seeds"][str(s)] = {"W": S.summarize(w_per[s], gold), "R-B": FL.label_table(rl["R-B"], gold),
                                "R-U": FL.label_table(rl["R-U"], gold), "routed": len(routed),
                                "R17_on_routed": dict(sorted(Counter(r17[i]["pred"] or "none" for i in routed).items())),
                                "routed_gold": dict(sorted(Counter(gold[i] for i in routed).items())),
                                "W_selective": selective(w_per[s]),
                                "R-B_vs_R-U_superiority": IS.paired(rl["R-B"], rl["R-U"])}
    w_dec = S.median_seed({s: rb_acc.get(s) for s in SEEDS})
    out["deciding_W_seed"] = w_dec
    ni = noninferiority(per_seed_rules[w_dec]["R-U"], per_seed_rules[w_dec]["R-B"]) if w_dec else None
    out["H_T"] = {"R-U_vs_R-B": ni, "verdict": primary_verdict(g["gate"] == "TESTABLE", ni),
                  "descriptive_superiority_R-B_vs_R-U": IS.paired(per_seed_rules[w_dec]["R-B"], per_seed_rules[w_dec]["R-U"])
                  if w_dec else None}
    if c_out is None:
        return out
    cg = c_gate(c_out, ids, g["reasons"])
    out["gate_secondary"] = cg
    c_per, c_sum = {}, {}
    out["C"] = {}
    for name in C_RUNS:
        rows = FS.load(Path(c_out) / f"cot_{name}_{BENCH}.jsonl")
        if rows is None:
            out["C"][name] = {"state": "missing"}
            continue
        c_per[name] = CS.per_item_c(rows, ids, gold)
        out["C"][name] = dict(CS.c_block(c_per[name], gold, consts), state=cg["runs"][name]["state"])
    sm = S.median_seed({int(n[1:]): (S.summarize(c_per[n], gold) if n in c_per else None) for n in CS.SAMPLED})
    out["C_sampled_deciding_seed"] = sm
    dec_runs = {"greedy": c_per.get("greedy"), "sampled_median": c_per.get(f"s{sm}") if sm else None}
    comps, desc = None, {}
    if w_dec and all(v is not None for v in dec_runs.values()):
        comps = {"S-a": {}, "S-b": {}}
        for d, cp in dec_runs.items():
            rl = rules(w_per[w_dec], r_per[r_dec], gold, cp)
            comps["S-a"][d] = IS.paired(rl["R-C"], cp)
            comps["S-b"][d] = IS.paired(rl["R-G"], cp)
            desc[d] = {"R-G_branches": dict(sorted(Counter(x["branch"] for x in rl["R-G"]).items())),
                       "C_vs_R17": CS.compare(cp, r_per[r_dec]), "C_vs_R-B": CS.compare(cp, per_seed_rules[w_dec]["R-B"]),
                       "per_W_seed": {str(s): {"R-C": sum(x["correct"] for x in rules(w_per[s], r_per[r_dec], gold, cp)["R-C"]),
                                               "R-G": sum(x["correct"] for x in rules(w_per[s], r_per[r_dec], gold, cp)["R-G"])}
                                      for s in SEEDS if w_per[s] is not None}}
    out["secondary"] = {"comparisons": comps, "verdicts": secondary_verdicts(cg["gate"] == "TESTABLE", comps),
                        "descriptive": desc}
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) == 4 and argv[0] == "primary":
        res = score(argv[1], None, argv[2])
        dest = argv[3]
        summary = {"gate": res["gate_primary"]["gate"], "H_T": res["H_T"]["verdict"]}
    elif len(argv) == 5 and argv[0] == "secondary":
        res = score(argv[1], argv[2], argv[3])
        dest = argv[4]
        summary = {"gate": res["gate_secondary"]["gate"], "H_T": res["H_T"]["verdict"],
                   "secondary": {k: v["verdict"] for k, v in res["secondary"]["verdicts"].items()}}
    else:
        raise SystemExit(__doc__)
    Path(dest).write_text(json.dumps(res, indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
