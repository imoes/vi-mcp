#!/usr/bin/env python3
"""Z13 small attempt 2 (PREREG_Z13_SMALL_2): the language rule, one-rendering scoring, the holder's split, the W3′ training rows,
the §5 choice on the calibration part with the Learn-then-Test report, and the CPU timing of either arm.

Reuses z13small_dev (candidates, decide, measure, cp_upper, write_new), z13small_gate (fresh rows, gold, gazetteer) and
z13small_cpu (percentiles) unchanged. The calibration part is turned into questions by `z13small_gate.py fresh PART OUT --sha256`.

  split ALL OUT --sha256 FULL                 holder: calibration.jsonl and gate.jsonl, 50/50 by item, stratified by writer × kind
  train-rows W3 OUT --sha256 FULL             training rows of W3′ in the teacher row format, and their own gazetteer
  score OUT --x-dir DIR --model-sha SHA       scores_flat_<tag>.jsonl: every rendering's score, so both arms come from one run
  choose OUT --scores TAG=FILE ... --cpu ARM=cpu.json ...   configs_a2.jsonl, choice_a2.json (§5) and ltt_a2.json (§5.5)
  cpu QDIR OUT --x-dir DIR --model-sha SHA --arm X1-2|X1-L [--warmup 20]   §5.1 / §7.3 timing on one host
  freeze OUT --choice choice_a2.json --choice-sha256 FULL --x-dir DIR   §5.4: frozen_a2.json (arm, seed, τ, μ, model sha)
  canary-questions OUT                        the three inventory_auto.CANARY questions as questions.jsonl, for `score`
  gate GATE_OUT Z13_6_OUT CANARY_OUT --frozen F --frozen-sha256 FULL [--cpu cpu.json]   §7 verdict (holder)
  report GATE_OUT --frozen F --frozen-sha256 FULL   AMEND 1 A1/A2 for the frozen configuration (reported only)

The gate reuses z13small_gate's decision path unchanged: its functions read z13small_gate.FROZEN at call time, so `frozen_as`
sets the attempt-2 configuration for the duration of one call and restores attempt 1's afterwards. X1-2 and X1-L differ only in the
aggregation computed before (`aggs_from_flat`). One decision path, two attempts; z13small_gate.py stays byte-identical.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import math
import os
import random
import re
import sys
import time
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import z13small_dev as dev  # noqa: E402
import z13small_gate as gate  # noqa: E402
from z13small_dupcheck import norm as norm_v1  # noqa: E402  (NORM_V1, pinned 7ca8b374)

# §2.1 the language rule
GERMAN_WORDS = frozenset("der die das den dem des ein eine einen wie viele welche welcher welches auf läuft laufen hat haben nicht kein "
                         "keine ist sind von mit und oder gestoppt gäste knoten rechner betriebssystem".split())
GERMAN_CHARS = frozenset("äöüß")
LANG_INDEX = {"en": 0, "de": 1}          # Cand.sentences = (EN, DE): z13small_dev.NONE_SENT = ("none of these", "keiner davon")
ARMS = ("X1-2", "X1-L")
SPLIT_SEED, CAL_WRITERS, TRAIN_WRITER = 20261224, ("W1", "W2"), "W3"
TAU_Q = tuple(round(0.05 * k, 2) for k in range(1, 20))     # §4: 19 quantiles of the calibration s1
MU, BOUND, MIN_ANSWERED, CPU_P95_MS = 0.0, 0.01, 500, 300.0
LTT_ALPHA, LTT_DELTA = 0.01, 0.05


def question_lang(q: str) -> str:
    """de if the NFKC lower-cased question holds ä, ö, ü or ß (casefold would turn ß into ss), or a word of GERMAN_WORDS after NORM_V1;
    else en."""
    if GERMAN_CHARS & set(unicodedata.normalize("NFKC", q).lower()):
        return "de"
    return "de" if GERMAN_WORDS & set(re.findall(r"[^\W\d_]+", norm_v1(q))) else "en"


def aggregate(flat: list[float], arm: str, question: str) -> list[float]:
    """X1-2: the max over the two renderings (attempt 1 §2); X1-L: the question-language rendering's score."""
    if arm == "X1-2":
        return dev.aggregate(flat)
    i = LANG_INDEX[question_lang(question)]
    return [flat[2 * k + i] for k in range(len(flat) // 2)]


# ── holder: the split, and the W3′ training rows ────────────────────────────────────────────────────────────────────────────────
def split_parts(rows: list[dict], seed: int = SPLIT_SEED) -> tuple[list[dict], list[dict]]:
    """§3.4: per writer × kind cell (sorted), the ids sorted then shuffled by ONE random.Random(seed); the first ⌊n/2⌋ go to
    calibration, the rest to the gate. Only W1/W2 rows."""
    bad = {r["writer"] for r in rows} - set(CAL_WRITERS)
    if bad:
        raise gate.stop(stop="split takes W1/W2 rows only", writers=sorted(bad))
    cells: dict = {}
    for r in rows:
        cells.setdefault((r["writer"], gate.fresh_kind(r)), []).append(r)
    rng = random.Random(seed)
    cal, gat = [], []
    for key in sorted(cells):
        part = sorted(cells[key], key=lambda r: r["id"])
        rng.shuffle(part)
        h = len(part) // 2
        cal += part[:h]
        gat += part[h:]
    return cal, gat


def train_rows(rows: list[dict]) -> list[dict]:
    """W3′ items as teacher-format TRAIN rows: label kind is the type name (or none) with the brief's slot keys (D6 H3b applies)."""
    out = []
    for r in rows:
        if r["writer"] != TRAIN_WRITER:
            raise gate.stop(stop="training rows come from W3 only", id=r.get("id"))
        k = gate.fresh_kind(r)
        label = {"kind": "none"} if k == "none" else {"kind": gate.FRESH_KIND[int(k)],
                                                      **{s: r[s] for s in ("node", "host", "guest", "unit", "image") if s in r}}
        if k != "none":
            gate.fresh_gold(r)           # a missing slot stops here, by its class
        out.append({"id": r["id"], "family": "w3", "split": "train", "lang": r["lang"], "source": "w3", "question": r["question"],
                    "label": label})
    return out


def cmd_split(a) -> int:
    dev.require_frozen()
    gate.check_sha(Path(a.all), a.sha256, "the kept W1′ + W2′ items (holder)")
    rows = gate.fresh_rows(Path(a.all))
    cal, gat = split_parts(rows)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    res = {}
    for name, part in (("calibration", cal), ("gate", gat)):
        text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in part)
        dev.write_new(out / f"{name}.jsonl", text)
        res[name] = {"n": len(part), "sha256": hashlib.sha256(text.encode()).hexdigest(),
                     "by_writer_kind": gate.count(part, lambda r: f"{r['writer']}|{gate.fresh_kind(r)}")}
    res["f0"] = "F0" if min(res["calibration"]["n"], res["gate"]["n"]) < 450 else "ok"
    dev.write_new(out / "split_meta.json", json.dumps({"seed": SPLIT_SEED, "input_sha256": a.sha256, **res}, indent=1))
    print(json.dumps({k: (v["n"] if isinstance(v, dict) else v) for k, v in res.items()}))
    return 0


def cmd_train_rows(a) -> int:
    dev.require_frozen()
    gate.check_sha(Path(a.w3), a.sha256, "the kept W3′ items (holder)")
    rows = gate.fresh_rows(Path(a.w3))
    gaz = gate.fresh_gazetteer(rows)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    dev.write_new(out / "w3_train_rows.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in train_rows(rows)))
    dev.write_new(out / "w3_gazetteer.json", json.dumps({"names": sorted(gaz.names), "units": sorted(gaz.units),
                                                         "images": sorted(gaz.images)}, indent=1))
    print(json.dumps({"rows": len(rows), "none": sum(1 for r in rows if gate.fresh_kind(r) == "none")}))
    return 0


# ── scoring: every rendering kept, so X1-2 and X1-L come from one run ─────────────────────────────────────────────────────────────
def score_flat(questions: list[dict], scorer, path: Path) -> dict:
    """{id, flat | None, health} per question, resumable; flat = the scores in candidate order, EN then DE per candidate."""
    done = {json.loads(x)["id"] for x in open(path, encoding="utf-8")} if path.exists() else set()
    counts: dict = {}
    with open(path, "a", encoding="utf-8") as f:
        for q in questions:
            if q["id"] in done:
                continue
            sents = [s for c in q["cands"] for s in c.sentences]
            flat, health = None, "ok"
            try:
                if any(scorer.too_long(q["question"], s) for s in sents):
                    health = "too_long"
                else:
                    got = [float(x) for x in scorer.score(q["question"], sents)]
                    if len(got) != len(sents) or not all(math.isfinite(x) for x in got):
                        health = "non_finite"
                    else:
                        flat = got
            except Exception as e:  # noqa: BLE001 — §2 health: scorer_error
                health = f"error:{type(e).__name__}"
            counts[health] = counts.get(health, 0) + 1
            f.write(json.dumps({"id": q["id"], "flat": flat, "health": health}) + "\n")
            f.flush()
    return counts


def model_dir(x_dir: str, sha: str) -> Path:
    import z13small_dev_models as M
    d = M.verified_x_dir(Path(x_dir))
    got = (json.loads((d / "train_meta.json").read_text()).get("files_sha256") or {}).get("model.safetensors")
    if got != sha:
        raise gate.stop(stop="not the named model", want=sha, got=got)
    return d


def cmd_score(a) -> int:
    dev.require_frozen()
    import z13small_dev_models as M
    out = Path(a.out)
    qs = dev.load_questions(out / "questions.jsonl")
    d = model_dir(a.x_dir, a.model_sha)
    path = out / f"scores_flat_{a.tag}.jsonl"
    counts = score_flat(qs, M.make("X1", str(d)), path)
    import torch
    meta = {"tag": a.tag, "x_dir": str(d), "model_sha256": a.model_sha, "health_this_call": counts, "torch": torch.__version__,
            "threads": torch.get_num_threads(), "scores_sha256": dev.sha256_file(path)}
    dev.write_new(out / f"score_flat_{a.tag}_meta.json", json.dumps(meta, indent=1))
    print(json.dumps(meta))
    return 0


# ── §5 on the calibration part ──────────────────────────────────────────────────────────────────────────────────────────────────
def configs(questions: list[dict], flat: dict, arm: str, seed: int) -> list[dict]:
    """One configuration per τ (19 calibration-s1 quantiles of this arm and seed), μ = 0."""
    import numpy as np
    golds = [q["gold"] for q in questions]
    aggs = {q["id"]: (aggregate(flat[q["id"]], arm, q["question"]) if flat.get(q["id"]) is not None else None) for q in questions}
    s1 = [max(v) for v in aggs.values() if v]
    out = []
    for qv, tau in zip(TAU_Q, (float(x) for x in np.quantile(s1, TAU_Q))):
        outs, reasons = [], {}
        for q in questions:
            agg = aggs[q["id"]]
            goal, why = dev.decide(q["cands"], agg, tau, MU) if agg is not None else (None, "scorer_error")
            outs.append(goal)
            reasons[why] = reasons.get(why, 0) + 1
        out.append({"arm": arm, "seed": seed, "tau_q": qv, "tau": tau, "mu": MU, **dev.measure(golds, outs), "reasons": reasons})
    return out


def choose(cfgs: list[dict], cpu_p95: dict) -> dict:
    """§5.1–5.3. F1: no arm with a measured p95 ≤ 300 ms; F2: no configuration with CP ≤ 1 % and ≥ 500 answered among the
    CPU-eligible arms. A tie on coverage goes to the lower p95, then the lower seed."""
    ok_arms = {a for a in ARMS if a in cpu_p95 and cpu_p95[a] <= CPU_P95_MS}
    if not ok_arms:
        return {"decision": "F1", "cpu_p95": cpu_p95}
    el = [c for c in cfgs if c["arm"] in ok_arms and c["wrong_cp95"] <= BOUND and c["answered"] >= MIN_ANSWERED]
    if not el:
        return {"decision": "F2", "cpu_p95": cpu_p95, "configs": len(cfgs), "cpu_eligible_arms": sorted(ok_arms)}
    best = sorted(el, key=lambda c: (-c["coverage"], cpu_p95[c["arm"]], c["seed"], -c["tau"]))[0]
    return {"decision": "chosen", "chosen": best, "eligible": len(el), "configs": len(cfgs), "cpu_p95": cpu_p95,
            "note": "the calibration bound is biased low by the selection; only the gate's bound is a guarantee (§5.3)"}


def ltt_report(cfgs: list[dict], alpha: float = LTT_ALPHA, delta: float = LTT_DELTA) -> dict:
    """§5.5, reported only: Bonferroni over the arm × seed families, fixed-sequence testing over τ from strict to lenient, exact
    binomial p = P(Bin(answered, α) ≤ wrong); a family stops at its first non-rejection."""
    from scipy.stats import binom
    fams: dict = {}
    for c in cfgs:
        fams.setdefault((c["arm"], c["seed"]), []).append(c)
    level = delta / len(fams)
    passing = []
    for key in sorted(fams):
        for c in sorted(fams[key], key=lambda c: -c["tau"]):
            p = float(binom.cdf(c["wrong"], c["answered"], alpha)) if c["answered"] else 1.0
            if p > level:
                break
            passing.append({**c, "ltt_p": p})
    usable = [c for c in passing if c["answered"] >= MIN_ANSWERED]
    pick = sorted(usable, key=lambda c: (-c["coverage"], c["seed"]))[0] if usable else None
    return {"families": len(fams), "level": level, "passing": len(passing), "pick": pick, "decides": "nothing"}


def load_flat(path: Path) -> dict:
    return {d["id"]: d["flat"] for d in map(json.loads, open(path, encoding="utf-8"))}


def cmd_choose(a) -> int:
    dev.require_frozen()
    out = Path(a.out)
    qs = dev.load_questions(out / "questions.jsonl")
    cfgs = []
    for spec in a.scores:                       # SEED=path
        seed, path = spec.split("=", 1)
        flat = load_flat(Path(path))
        missing = [q["id"] for q in qs if q["id"] not in flat]
        if missing:
            raise gate.stop(stop="scores incomplete", seed=seed, missing=len(missing))
        for arm in ARMS:
            cfgs += configs(qs, flat, arm, int(seed))
    cpu_p95 = {}
    for spec in a.cpu:                          # ARM=cpu.json
        arm, path = spec.split("=", 1)
        cpu_p95[arm] = json.loads(Path(path).read_text())["p95_ms"]
    dev.write_new(out / "configs_a2.jsonl", "".join(json.dumps(c) + "\n" for c in cfgs))
    res = choose(cfgs, cpu_p95)
    dev.write_new(out / "choice_a2.json", json.dumps(res, indent=1))
    dev.write_new(out / "ltt_a2.json", json.dumps(ltt_report(cfgs), indent=1))
    print(json.dumps({"decision": res["decision"], "configs": len(cfgs)}))
    return 0


# ── §5.1 / §7.3 CPU timing ──────────────────────────────────────────────────────────────────────────────────────────────────────
def time_one(scorer, q: dict, arm: str, tau: float) -> tuple[float, str]:
    """ms for one question as production would run the arm: X1-L scores only the question-language rendering."""
    t0 = time.perf_counter()
    if arm == "X1-2":
        sents = [s for c in q["cands"] for s in c.sentences]
    else:
        i = LANG_INDEX[question_lang(q["question"])]
        sents = [c.sentences[i] for c in q["cands"]]
    health = "ok"
    try:
        if any(scorer.too_long(q["question"], s) for s in sents):
            health = "too_long"
        else:
            got = [float(x) for x in scorer.score(q["question"], sents)]
            if len(got) != len(sents) or not all(math.isfinite(x) for x in got):
                health = "non_finite"
            else:
                agg = dev.aggregate(got) if arm == "X1-2" else got
                dev.decide(q["cands"], agg, tau, MU)
    except Exception as e:  # noqa: BLE001
        health = f"error:{type(e).__name__}"
    return (time.perf_counter() - t0) * 1000.0, health


def cmd_cpu(a) -> int:
    dev.require_frozen()
    import resource
    import z13small_cpu as cpu
    import z13small_dev_models as M
    qs = dev.load_questions(Path(a.qdir) / "questions.jsonl")
    if len(qs) <= a.warmup:
        raise gate.stop(stop="fewer questions than the warm-up")
    d = model_dir(a.x_dir, a.model_sha)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    before = os.getloadavg()
    t = time.perf_counter()
    scorer = M.make("X1", str(d))
    load_s = time.perf_counter() - t
    rows = []
    with open(out / "latency.jsonl", "x", encoding="utf-8") as f:
        for i, q in enumerate(qs):
            ms, health = time_one(scorer, q, a.arm, a.tau)
            r = {"id": q["id"], "ms": ms, "candidates": len(q["cands"]), "health": health, "counted": i >= a.warmup}
            rows.append(r)
            f.write(json.dumps(r) + "\n")
    import torch
    res = {**cpu.summary(rows), "arm": a.arm, "warmup": a.warmup, "tau_for_decide": a.tau,
           "health": gate.count(rows, lambda r: r["health"]), "model_sha256": a.model_sha,
           "model_bytes": (d / "model.safetensors").stat().st_size, "model_load_s": load_s, "threads": torch.get_num_threads(),
           "torch": torch.__version__, "cpu_model": cpu.cpu_model(), "cpus": os.cpu_count(), "loadavg_before": before,
           "loadavg_after": os.getloadavg(), "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
           "questions_sha256": dev.sha256_file(Path(a.qdir) / "questions.jsonl"),
           "latency_sha256": dev.sha256_file(out / "latency.jsonl")}
    res["state"] = "pass" if res["p95_ms"] <= CPU_P95_MS and res["model_bytes"] <= gate.MODEL_MAX_BYTES else "fail"
    dev.write_new(out / "cpu.json", json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ("arm", "n", "p50_ms", "p95_ms", "max_ms", "state")}))
    return 0


# ── §5.4 freeze and the §7 gate (attempt 2) ─────────────────────────────────────────────────────────────────────────────────────
@contextlib.contextmanager
def frozen_as(cfg: dict):
    """z13small_gate.FROZEN = the attempt-2 configuration for one call; attempt 1's is restored afterwards, also on an error."""
    old = gate.FROZEN
    gate.FROZEN = {k: cfg[k] for k in ("arm", "seed", "tau", "mu", "model_sha256")}
    try:
        yield
    finally:
        gate.FROZEN = old


def aggs_from_flat(questions: list[dict], flat: dict, arm: str) -> dict:
    """{id: aggregated scores or None} for the arm; a missing id stops."""
    out = {}
    for q in questions:
        if q["id"] not in flat:
            raise gate.stop(stop="scores incomplete", missing=q["id"])
        f = flat[q["id"]]
        out[q["id"]] = aggregate(f, arm, q["question"]) if f is not None else None
    return out


def load_frozen(path: str, sha: str) -> dict:
    gate.check_sha(Path(path), sha, "frozen_a2.json (§5.4)")
    f = json.loads(Path(path).read_text())
    if f.get("arm") not in ARMS or f.get("mu") != MU:
        raise gate.stop(stop="frozen_a2.json not understood")
    return f


def cmd_freeze(a) -> int:
    dev.require_frozen()
    gate.check_sha(Path(a.choice), a.choice_sha256, "choice_a2.json")
    ch = json.loads(Path(a.choice).read_text())
    if ch.get("decision") != "chosen":
        raise gate.stop(stop="nothing to freeze", decision=ch.get("decision"))
    c = ch["chosen"]
    import z13small_dev_models as M
    d = M.verified_x_dir(Path(a.x_dir))
    meta = json.loads((d / "train_meta.json").read_text())
    if meta.get("seed") != c["seed"] or meta.get("arm") != "X1":
        raise gate.stop(stop="the x-dir is not the chosen seed's X1 model", want_seed=c["seed"], got_seed=meta.get("seed"))
    frozen = {"arm": c["arm"], "seed": c["seed"], "tau": c["tau"], "mu": c["mu"],
              "model_sha256": meta["files_sha256"]["model.safetensors"], "choice_sha256": a.choice_sha256,
              "calibration": {k: c[k] for k in ("n", "answerable", "answered", "correct", "wrong", "wrong_cp95", "coverage")}}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    dev.write_new(out / "frozen_a2.json", json.dumps(frozen, indent=1))
    print(json.dumps({**{k: frozen[k] for k in ("arm", "seed", "tau", "mu")}, "frozen_sha256": dev.sha256_file(out / "frozen_a2.json")}))
    return 0


def cmd_canary_questions(a) -> int:
    dev.require_frozen()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    dev.write_new(out / "questions.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in gate.canary_items()))
    return 0


def cpu_part(path: str | None, frozen: dict) -> dict:
    if not path:
        return {"state": "not_measured"}
    d = json.loads(Path(path).read_text())
    if d.get("model_sha256") != frozen["model_sha256"] or d.get("arm") != frozen["arm"]:
        return {"state": "fail", "reason": "measured another model or arm", "arm": d.get("arm")}
    ok = d["p95_ms"] <= CPU_P95_MS and d["model_bytes"] <= gate.MODEL_MAX_BYTES
    return {"state": "pass" if ok else "fail", "p95_ms": d["p95_ms"], "model_bytes": d["model_bytes"], "n": d["n"], "arm": d["arm"]}


def gate_verdict(frozen: dict, fq, fflat, p_outs, zq, zflat, cq, cflat, cpu: dict) -> dict:
    """§7 for the frozen attempt-2 configuration, through z13small_gate's own functions (frozen_as)."""
    arm = frozen["arm"]
    with frozen_as(frozen):
        canary = gate.canary_verdict(cq, aggs_from_flat(cq, cflat, arm))
        res = gate.gate(fq, aggs_from_flat(fq, fflat, arm), p_outs, zq, aggs_from_flat(zq, zflat, arm), canary, cpu)
    res["frozen"] = frozen
    cal, s = frozen["calibration"], res["safety"]
    res["calibration_to_gate"] = {   # §5.3: the calibration bound is biased low by the selection; this is the gap
        "wrong_per_answered": {"calibration": cal["wrong"] / cal["answered"] if cal["answered"] else None,
                               "gate": s["wrong"] / s["answered"] if s["answered"] else None},
        "coverage": {"calibration": cal["coverage"], "gate": s["coverage"]}}
    return res


def cmd_gate(a) -> int:
    dev.require_frozen()
    frozen = load_frozen(a.frozen, a.frozen_sha256)
    fo, zo, co = Path(a.fresh), Path(a.z13_6), Path(a.canary)
    fq, zq, cq = (dev.load_questions(p / "questions.jsonl") for p in (fo, zo, co))
    res = gate_verdict(frozen, fq, load_flat(fo / "scores_flat_frozen.jsonl"), gate.load_p_outputs(fo / "p_plus_outputs.jsonl", fq),
                       zq, load_flat(zo / "scores_flat_frozen.jsonl"), cq, load_flat(co / "scores_flat_frozen.jsonl"),
                       cpu_part(a.cpu, frozen))
    paths = [fo / "questions.jsonl", fo / "scores_flat_frozen.jsonl", fo / "p_plus_outputs.jsonl", zo / "questions.jsonl",
             zo / "scores_flat_frozen.jsonl", co / "questions.jsonl", co / "scores_flat_frozen.jsonl"]
    res["inputs"] = {p.name if p.parent == fo else f"{p.parent.name}/{p.name}": dev.sha256_file(p) for p in paths}
    res["frozen_sha256"] = a.frozen_sha256
    dev.write_new(fo / "gate.json", json.dumps(res, indent=1))
    print(json.dumps({"verdict": res["verdict"], **{k: res[k]["state"] for k in ("safety", "use", "cpu")},
                      **{f"guard_{k}": v["state"] for k, v in res["guards"].items()}}))
    return 0


def report(frozen: dict, fq, fflat, p_outs) -> dict:
    aggs = aggs_from_flat(fq, fflat, frozen["arm"])
    golds = [q["gold"] for q in fq]
    with frozen_as(frozen):
        chosen, _ = gate.frozen_outputs(fq, aggs)
        perm, single = gate.perm_outputs(fq, aggs)
        boot = gate.bootstrap(fq, {"chosen": chosen, "PERM": perm, "P+": p_outs})
        reading = gate.a1_reading(fq, chosen, perm, boot)
    ss = set(single)
    return {"a1": {"perm": dev.measure(golds, perm), "single_atom_questions": len(single),
                   "single_atom": dev.measure([q["gold"] for q in fq if q["id"] in ss], [o for q, o in zip(fq, chosen) if q["id"] in ss]),
                   "reading": reading},
            "a2": boot, "note": "reported only: neither changes the §7 verdict (AMEND_Z13_SMALL_1)"}


def cmd_report(a) -> int:
    dev.require_frozen()
    frozen = load_frozen(a.frozen, a.frozen_sha256)
    fo = Path(a.fresh)
    fq = dev.load_questions(fo / "questions.jsonl")
    res = report(frozen, fq, load_flat(fo / "scores_flat_frozen.jsonl"), gate.load_p_outputs(fo / "p_plus_outputs.jsonl", fq))
    dev.write_new(fo / "report.json", json.dumps(res, indent=1))
    print(json.dumps({"a1_reading": res["a1"]["reading"], "cells": res["a2"]["cells"]}))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("split")
    s.add_argument("all")
    s.add_argument("out")
    s.add_argument("--sha256", required=True)
    s = sub.add_parser("train-rows")
    s.add_argument("w3")
    s.add_argument("out")
    s.add_argument("--sha256", required=True)
    s = sub.add_parser("score")
    s.add_argument("out")
    s.add_argument("--x-dir", dest="x_dir", required=True)
    s.add_argument("--model-sha", dest="model_sha", required=True)
    s.add_argument("--tag", required=True, help="the seed, e.g. 1")
    s = sub.add_parser("choose")
    s.add_argument("out")
    s.add_argument("--scores", nargs="+", required=True, help="SEED=scores_flat file")
    s.add_argument("--cpu", nargs="+", required=True, help="ARM=cpu.json")
    s = sub.add_parser("cpu")
    s.add_argument("qdir")
    s.add_argument("out")
    s.add_argument("--x-dir", dest="x_dir", required=True)
    s.add_argument("--model-sha", dest="model_sha", required=True)
    s.add_argument("--arm", choices=ARMS, required=True)
    s.add_argument("--tau", type=float, default=0.5, help="τ for the decide step only; its cost does not depend on τ")
    s.add_argument("--warmup", type=int, default=20)
    s = sub.add_parser("freeze")
    s.add_argument("out")
    s.add_argument("--choice", required=True)
    s.add_argument("--choice-sha256", dest="choice_sha256", required=True)
    s.add_argument("--x-dir", dest="x_dir", required=True)
    s = sub.add_parser("canary-questions")
    s.add_argument("out")
    s = sub.add_parser("gate")
    s.add_argument("fresh")
    s.add_argument("z13_6")
    s.add_argument("canary")
    s.add_argument("--frozen", required=True)
    s.add_argument("--frozen-sha256", dest="frozen_sha256", required=True)
    s.add_argument("--cpu")
    s = sub.add_parser("report")
    s.add_argument("fresh")
    s.add_argument("--frozen", required=True)
    s.add_argument("--frozen-sha256", dest="frozen_sha256", required=True)
    a = ap.parse_args()
    return {"split": cmd_split, "train-rows": cmd_train_rows, "score": cmd_score, "choose": cmd_choose, "cpu": cmd_cpu,
            "freeze": cmd_freeze, "canary-questions": cmd_canary_questions, "gate": cmd_gate, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
