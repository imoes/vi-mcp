"""CT S1 part A evaluation (PREREG_CT_S1.md): one trained model, all its test conditions, results as JSON (no weights).

Conditions per arm (greedy; budget per call = 2 × the longest gold target of the arm over training and eval files, Amendment 1;
a call that reaches it fails):
- D   : `answer: eN` of the generation.
- F   : clingo runs the generated program; its single answer.
- G   : "none" — clingo runs facts + the generated rules once; "rep" — up to 3 calls: if the run is not exactly one answer, the
        next prompt is the repair prompt (problem, the failed program with 30 % of its tokens masked, the label-free report).
- GR  : "none", "rep" as for G, and "perm" — the same loop, but the report shown is drawn (seeded) from the first-call reports
        of OTHER items of the same test file (the model's own run still decides when to stop).
The mask at test uses a seeded random stream per (item, round), so every model sees the same masking positions for the same text.

usage: s1a_eval.py --data DIR --model RUN.final.pt --arm ARM --out RUN.eval.json [--device cuda] [--sets testI,testD5,testD7]"""
from __future__ import annotations

import argparse
import json
import random
import re
import time
from pathlib import Path

import torch

import gpt
from s1a_common import detok, feedback, mask, repair_prompt, run_clingo
from s1a_train import load, tokens

ANS = re.compile(r"answer\s*:\s*(e\d+)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True); ap.add_argument("--model", required=True)
    ap.add_argument("--arm", required=True, choices=["D", "F", "G", "GR"]); ap.add_argument("--out", required=True)
    ap.add_argument("--device", default="cuda"); ap.add_argument("--sets", default="testI,testD5,testD7")
    ap.add_argument("--max-items", type=int, default=0); ap.add_argument("--rounds", type=int, default=3)
    a = ap.parse_args()
    t0 = time.time()
    ck = torch.load(a.model, map_location="cpu", weights_only=False)
    vocab, cfg = ck["vocab"], ck["cfg"]
    ix = {t: i for i, t in enumerate(vocab)}
    BOS, EOS, SEP = 1, 2, 4
    dev = torch.device(a.device)
    model = gpt.GPT(len(vocab), cfg["d"], cfg["layers"], cfg["heads"], cfg["maxlen"], "rope", 0).to(dev)
    model.load_state_dict(ck["model"]); model.eval()
    # Amendment 1 (PREREG_CT_S1): budget = 2 x the longest GOLD target of the arm over its training file AND the eval files (the
    # training target alone is depth 1-3; a correct depth-7 derivation is about 2.3 x longer and would hit a training-based budget)
    gold_key = {"D": "D", "F": "F", "G": "G", "GR": "G"}[a.arm]
    gold_max = max(len(tokens(it[gold_key])) + 1 for sp in ("dev", "testI", "testD5", "testD7") for it in load(Path(a.data) / f"{sp}.jsonl"))
    max_new = 2 * max(ck["max_target"], gold_max)

    def enc(s):
        return [BOS] + [ix.get(t, 3) for t in tokens(s)] + [SEP]

    @torch.no_grad()
    def generate(prompts):
        """batched greedy; returns (text, budget_hit) per prompt"""
        ids = [enc(p) for p in prompts]
        order = sorted(range(len(ids)), key=lambda i: len(ids[i]))
        res = [None] * len(ids)
        for b in range(0, len(ids), 32):
            idxs = order[b:b + 32]
            for i, g in zip(idxs, gpt.greedy(model, [ids[i] for i in idxs], EOS, max_new)):  # RoPE: no position table, no truncation
                hit = len(g) >= max_new  # gpt.greedy stops at eos and never returns it
                g = [t for t in g if t != EOS]
                res[i] = (detok([vocab[t] for t in g]), hit)
        return res

    def run_prog(it, prog):
        full = prog if a.arm == "F" else prog + "\n" + it["facts_prog"]  # program first: report line numbers match the program
        run = run_clingo(full)
        return run, feedback(run)

    out = {"args": vars(a), "max_new": max_new, "sets": {}}
    for sname in a.sets.split(","):
        items = load(Path(a.data) / f"{sname}.jsonl")
        if a.max_items:
            items = items[:a.max_items]
        first = generate([it["problem"] for it in items])
        recs = []
        for it, (text, hit) in zip(items, first):
            r = {"id": it["id"], "depth": it["depth"], "answer": it["answer"], "gen": text, "budget_hit": hit}
            if a.arm == "D":
                m = ANS.findall(text)
                r["none"] = (not hit) and bool(m) and m[-1] == it["answer"]
            else:
                run, fb = (run_prog(it, text) if not hit else ({"status": "budget"}, "budget"))
                r["run"], r["report"] = run, fb
                r["none"] = fb is None and run["answers"] == [it["answer"]]
            recs.append(r)
        if a.arm in ("G", "GR"):
            pool = [(j, r["report"]) for j, r in enumerate(recs) if r["report"] not in (None, "budget")]
            for cond in (("rep",) if a.arm == "G" else ("rep", "perm")):
                active = {i: {"prog": r["gen"], "report": r["report"], "calls": 1, "done": r["report"] is None,
                              "ok": r["none"], "trace": []} for i, r in enumerate(recs)}
                for rnd_ in range(1, a.rounds):
                    todo = [i for i, s in active.items() if not s["done"] and s["report"] != "budget"]
                    if not todo:
                        break
                    prompts = []
                    for i in todo:
                        s, it = active[i], items[i]
                        rep = s["report"]
                        if cond == "perm":
                            others = [p for j, p in pool if j != i]
                            rep = random.Random(f"perm:{it['id']}:{rnd_}").choice(others) if others else rep
                        prompts.append(repair_prompt(it["problem"], mask(s["prog"], random.Random(f"mask:{it['id']}:{rnd_}")), rep))
                    gens = generate(prompts)
                    for i, (text, hit) in zip(todo, gens):
                        s, it = active[i], items[i]
                        s["calls"] += 1
                        if hit:
                            s["report"], s["done"] = "budget", True
                            s["trace"].append({"gen": text, "report": "budget"}); continue
                        run, fb = run_prog(it, text)
                        s["prog"], s["report"] = text, fb
                        s["trace"].append({"gen": text, "report": fb})
                        if fb is None:
                            s["done"], s["ok"] = True, run["answers"] == [it["answer"]]
                for i, s in active.items():
                    recs[i][cond] = s["ok"]
                    recs[i][cond + "_calls"] = s["calls"]
                    recs[i][cond + "_trace"] = s["trace"]
        summary = {c: sum(1 for r in recs if r.get(c)) for c in ("none", "rep", "perm") if c in recs[0]}
        out["sets"][sname] = {"n": len(recs), "solved": summary, "budget_hits": sum(r["budget_hit"] for r in recs), "items": recs}
        print(a.arm, sname, len(recs), summary, flush=True)
    out["seconds"] = round(time.time() - t0, 1)
    Path(a.out).write_text(json.dumps(out))


if __name__ == "__main__":
    main()
