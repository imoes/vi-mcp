"""PREREG_CT_Z12_RLVR (draft) §3 signal check of 07.12.2026, per pool: mixed groups, semantic and item-only reward, hack rate, truncation,
s/step. Training prompts only, nothing scored. Each generation holds 2 groups of 8 samples and serves 2 optimizer steps (mu = 2); TRL
logs the reward fields once per generation, and frac_reward_zero_std is the share of its groups with equal rewards. The rewards have
weight only on the first function, so the group spread is the semantic reward's.
usage: rlvr_signal_table.py DIR   (DIR/P0..P2/log.jsonl + done.json)"""
import json
import sys
from pathlib import Path

from analyze_s2 import wilson

for p in ("P0", "P1", "P2"):
    d = Path(sys.argv[1]) / p
    rows = [json.loads(x) for x in open(d / "log.jsonl")]
    gens = [r for r in rows if "frac_reward_zero_std" in r]
    mixed = sum(round(2 * (1 - r["frac_reward_zero_std"])) for r in gens); n = 2 * len(gens)
    lo, hi = wilson(mixed, n)
    done = json.loads((d / "done.json").read_text())
    print(p, json.dumps({
        "generations": len(gens), "samples": 8 * n, "mixed_groups": f"{mixed}/{n} = {mixed / n:.2f} (Wilson {lo:.3f}-{hi:.3f})",
        "signal_ok (>= 0.30)": mixed / n >= 0.30,
        "semantic": [r["rewards/reward_V/mean"] for r in gens], "item": [r["rewards/item_monitor/mean"] for r in gens],
        "hack": [r.get("hack_rate") for r in gens], "truncation_max": max(r.get("truncation_rate", 0) for r in gens),
        "mean_length": [round(r["completions/mean_length"]) for r in gens], "grad_nonzero_steps": sum(r.get("grad_norm", 0) > 0 for r in rows if "loss" in r),
        "semantic_mean": round(sum(r["rewards/reward_V/mean"] for r in gens) / len(gens), 4),
        "item_mean": round(sum(r["rewards/item_monitor/mean"] for r in gens) / len(gens), 4),
        "s_per_step": done["s_per_step"], "peak_mem_gb": done["peak_mem_gb"], "pool_size": done["pool_size"], "collapsed": done["collapsed"]}))
