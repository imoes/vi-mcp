#!/usr/bin/env python3
"""Z13 small §7.3: the latency per question of the frozen configuration on one host's CPU (D8 F9).

  python -I scripts/z13small_cpu.py QUESTIONS_DIR OUT --x-dir DIR [--warmup 20]

QUESTIONS_DIR holds a questions.jsonl of z13small_dev/z13small_gate (id, question, cands). Per question the clock
(time.perf_counter) covers what production would do inside a request: the length check (D6 H7), the scoring of every candidate
sentence, the aggregation and the §2 decision. Loading the model and the tokenizer is outside the clock. The first WARMUP questions
are timed but not counted. One process, sequential, the scorer's batch of 32 sentences, torch threads = min(4, OMP_NUM_THREADS).

Writes OUT/latency.jsonl (id, ms, candidates, health, counted) and OUT/cpu.json: n, p50, the nearest-rank p95 with a
distribution-free 95 % interval, max, the model's file size and sha256, the CPU model, the load average before and after, the peak
RSS. It never writes the host name; the caller keeps that apart. Refuses an existing OUT/latency.jsonl.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import resource
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import z13small_dev as dev  # noqa: E402
import z13small_gate as gate  # noqa: E402


def nearest_rank(sorted_ms: list[float], p: float) -> float:
    return sorted_ms[max(0, math.ceil(p * len(sorted_ms)) - 1)]


def p95_interval(sorted_ms: list[float]) -> dict:
    """Distribution-free 95 % interval for the 0.95 quantile from order statistics: ranks l, u (1-based) with
    l = Binomial(n, 0.95) 2.5 % point and u = its 97.5 % point + 1, clipped to [1, n]."""
    from scipy.stats import binom
    n = len(sorted_ms)
    lo = max(1, int(binom.ppf(0.025, n, 0.95)))
    hi = min(n, int(binom.ppf(0.975, n, 0.95)) + 1)
    return {"lo": sorted_ms[lo - 1], "hi": sorted_ms[hi - 1], "ranks": [lo, hi]}


def cpu_model() -> str:
    try:
        for line in open("/proc/cpuinfo", encoding="utf-8"):
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return "unknown"


def time_one(scorer, q: dict) -> tuple[float, str, tuple | None]:
    """ms for one question, its health, its decision — the same steps as score_questions + decide."""
    sents = [s for c in q["cands"] for s in c.sentences]
    t0 = time.perf_counter()
    health, goal = "ok", None
    try:
        if any(scorer.too_long(q["question"], s) for s in sents):
            health = "too_long"
        else:
            flat = [float(x) for x in scorer.score(q["question"], sents)]
            if len(flat) != len(sents) or not all(math.isfinite(x) for x in flat):
                health = "non_finite"
            else:
                goal, _why = dev.decide(q["cands"], dev.aggregate(flat), gate.FROZEN["tau"], gate.FROZEN["mu"])
    except Exception as e:  # noqa: BLE001 — §2 health: scorer_error, timed as it happened
        health = f"error:{type(e).__name__}"
    return (time.perf_counter() - t0) * 1000.0, health, goal


def summary(rows: list[dict]) -> dict:
    ms = sorted(r["ms"] for r in rows if r["counted"])
    return {"n": len(ms), "p50_ms": nearest_rank(ms, 0.5), "p95_ms": nearest_rank(ms, 0.95), "p95_interval": p95_interval(ms),
            "max_ms": ms[-1], "mean_ms": sum(ms) / len(ms)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("questions_dir")
    ap.add_argument("out")
    ap.add_argument("--x-dir", dest="x_dir", required=True)
    ap.add_argument("--warmup", type=int, default=20)
    a = ap.parse_args()
    dev.require_frozen()
    import z13small_dev_models as M
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    qs = dev.load_questions(Path(a.questions_dir) / "questions.jsonl")
    if len(qs) <= a.warmup:
        raise gate.stop(stop="fewer questions than the warm-up")
    d = gate.frozen_x_dir(a.x_dir)
    load_before = os.getloadavg()
    t_load = time.perf_counter()
    scorer = M.make(gate.FROZEN["arm"], str(d))
    load_s = time.perf_counter() - t_load
    rows = []
    with open(out / "latency.jsonl", "x", encoding="utf-8") as f:
        for i, q in enumerate(qs):
            ms, health, _goal = time_one(scorer, q)
            r = {"id": q["id"], "ms": ms, "candidates": len(q["cands"]), "health": health, "counted": i >= a.warmup}
            rows.append(r)
            f.write(json.dumps(r) + "\n")
    import torch
    import transformers
    model = d / "model.safetensors"
    res = {**summary(rows), "warmup": a.warmup, "health": gate.count(rows, lambda r: r["health"]),
           "model_sha256": gate.FROZEN["model_sha256"], "model_bytes": model.stat().st_size, "model_load_s": load_s,
           "limits": {"p95_ms": gate.CPU_P95_MS, "model_bytes": gate.MODEL_MAX_BYTES},
           "threads": torch.get_num_threads(), "torch": torch.__version__, "transformers": transformers.__version__,
           "python": sys.version.split()[0], "cpu_model": cpu_model(), "cpus": os.cpu_count(),
           "loadavg_before": load_before, "loadavg_after": os.getloadavg(),
           "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
           "questions_sha256": dev.sha256_file(Path(a.questions_dir) / "questions.jsonl"),
           "latency_sha256": dev.sha256_file(out / "latency.jsonl")}
    res["state"] = "pass" if res["p95_ms"] <= gate.CPU_P95_MS and res["model_bytes"] <= gate.MODEL_MAX_BYTES else "fail"
    dev.write_new(out / "cpu.json", json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ("n", "p50_ms", "p95_ms", "max_ms", "model_bytes", "threads", "state")}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
