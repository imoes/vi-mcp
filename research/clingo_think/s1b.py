"""CT S1 part B (PREREG_CT_S1B.md): Qwen3-0.6B + LoRA, the Z3-2 recipe of research/symbolic_regression/z3/z3q.py UNCHANGED (its
tok_and_model, render, encode, env_info and cmd_train are imported; only the training rows are CT's). Subcommands:
  data  A_DATA OUT     from part A's frozen data (DATA_S1A.sha256): train items train-0..train-9999 with the surface alternating
                       (even index sym, odd index nl; nl rendered from the sym problem); arms D, G, GR; tests testI/testD5/testD7
                       in both surfaces (ids suffixed -sym / -nl); repair rows of GR taken from part A's GR rows of the same items
                       (their problem part in the item's surface)
  audit --data D       every row renders, prompt is a prefix of the full text; budget = 2 x the longest target per arm
  train --arm D|G|GR --seed S --data D --out O [--max-steps N]     = z3q cmd_train (LoRA r16/a32 all linear, AdamW 2e-4, 5 % warm-up,
                       cosine, 1 epoch, effective batch 16, fp32, loss on assistant tokens) on CT rows
  eval --arm D|G|GR --adapter O/adapter --data D --out F [--limit N]  greedy, thinking off; D: `answer: eN`; G: none + rep; GR: none +
                       rep + perm (as part A: up to 3 calls, label-free report, failed program masked 30 %, permuted report from
                       another item of the same test file); program first, facts after."""
import argparse
import gc
import json
import random
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "symbolic_regression" / "z3"))
sys.path.insert(0, str(HERE))
import z3q  # noqa: E402
from s1a_common import feedback, mask, repair_prompt, run_clingo  # noqa: E402

N_ITEMS = 10000
ANS = re.compile(r"answer\s*:\s*(e\d+)")
TESTS = ("testI", "testD5", "testD7")


def rows(p):
    return [json.loads(l) for l in open(p)]


def sym_to_nl(problem):
    """part A's sym problem text -> the nl surface of ct_items.render (same facts, rules, goal)"""
    import ct_items as CI  # noqa: PLC0415  (pure text helpers; imports the generator, only used in `data`)
    facts = re.search(r"^Facts: (.*)$", problem, re.M).group(1).split("; ")
    rules = re.search(r"\nRules:\n(.*)\nGoal: ", problem, re.S).group(1).splitlines()
    goal = re.search(r"Goal: answer\(Y\) <= (.*)$", problem, re.M).group(1)
    return ("Facts:\n" + "\n".join(CI.nl_atom(f) + "." for f in facts) + "\nRules:\n" + "\n".join(CI.nl_rule(r) for r in rules)
            + "\nQuestion: " + CI.nl_goal(goal))


def cmd_data(a):
    A, out = Path(a.a_data), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    items = {r["id"]: r for r in rows(A / "train_G.jsonl")}  # ids train-<k>; prompt = sym problem
    D = {r["id"]: r for r in rows(A / "train_D.jsonl")}
    gr = rows(A / "train_GR.jsonl")
    ids = [f"train-{k}" for k in range(N_ITEMS)]
    surf = {i: ("sym" if k % 2 == 0 else "nl") for k, i in enumerate(ids)}
    prob = {i: (items[i]["prompt"] if surf[i] == "sym" else sym_to_nl(items[i]["prompt"])) for i in ids}
    arms = {"D": [{"id": i, "surface": surf[i], "prompt": prob[i], "target": D[i]["target"]} for i in ids],
            "G": [{"id": i, "surface": surf[i], "prompt": prob[i], "target": items[i]["target"]} for i in ids]}
    keep = set(ids)
    grb = []
    for r in gr:
        base = r["id"][:-4] if r["id"].endswith("-rep") else r["id"]
        if base not in keep:
            continue
        p = r["prompt"]
        if r["id"].endswith("-rep"):
            sym_prob = items[base]["prompt"]
            assert p.startswith(sym_prob)
            p = prob[base] + p[len(sym_prob):]
        else:
            p = prob[base]
        grb.append({"id": r["id"], "surface": surf[base], "prompt": p, "target": r["target"]})
    arms["GR"] = grb
    for arm, rs in arms.items():
        with open(out / f"train_{arm}.jsonl", "w", newline="\n") as f:
            f.writelines(json.dumps(r) + "\n" for r in rs)
    for t in TESTS:
        with open(out / f"{t}.jsonl", "w", newline="\n") as f:
            for r in rows(A / f"{t}.jsonl"):
                for s in ("sym", "nl"):
                    q = dict(r, id=f"{r['id']}-{s}", surface=s, problem=r["problem"] if s == "sym" else sym_to_nl(r["problem"]))
                    f.write(json.dumps(q) + "\n")
    stats = {k: len(v) for k, v in arms.items()}
    stats["GR_repair_rows"] = sum(1 for r in grb if r["id"].endswith("-rep"))
    print(json.dumps(stats))


def cmd_audit(a):
    from transformers import AutoTokenizer  # noqa: PLC0415
    tok = AutoTokenizer.from_pretrained(z3q.BASE, revision=z3q.REV)
    res = {}
    for arm in ("D", "G", "GR"):
        lens, tlen, bad = [], [], 0
        for r in rows(Path(a.data) / f"train_{arm}.jsonl"):
            try:
                f, p = z3q.encode(tok, r); lens.append(len(f)); tlen.append(len(f) - p)
            except AssertionError:
                bad += 1
        key = "D" if arm == "D" else "G"
        gold = [len(tok(r[key], add_special_tokens=False)["input_ids"]) + 1 for t in TESTS for r in rows(Path(a.data) / f"{t}.jsonl")]
        # budget = 2 x the longest GOLD target over training AND test files (depth-7 targets are longer than any training target)
        res[arm] = {"rows": len(lens), "bad": bad, "max_len": max(lens), "max_target_tokens": max(tlen),
                    "max_test_gold_tokens": max(gold), "budget": 2 * max(max(tlen), max(gold))}
    (Path(a.data) / "audit.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res))


def cmd_train(a):
    z3q.train_rows = lambda data, arm: rows(Path(data) / f"train_{arm}.jsonl")  # the only change: CT's rows
    a.longest_probe = getattr(a, "longest_probe", False)
    # PREREG_CT_S1B_AMEND1: activation (gradient) checkpointing. The frozen smoke ran out of memory on the 8 GB RTX 3070 after
    # step 1 (peak 7.66 GB, fp32, rows up to 1,137 tokens). Checkpointing recomputes the same forward pass in the backward pass
    # (dropout 0, so the gradients are the same computation); it changes memory and time only, not the recipe.
    base_loader = z3q.tok_and_model

    def tok_and_model_ckpt(*args, **kw):
        tok, model = base_loader(*args, **kw)
        model.config.use_cache = False
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
        return tok, model
    z3q.tok_and_model = tok_and_model_ckpt
    z3q.cmd_train(a)
    import clingo  # noqa: PLC0415  — PREREG_CT_S1B_AMEND2: every run records its clingo version too (two GPU hosts)
    done = Path(a.out) / "train_done.json"
    d = json.loads(done.read_text(encoding="utf-8")); d["env"]["clingo"] = clingo.__version__
    done.write_text(json.dumps(d), encoding="utf-8")


def cmd_eval(a):
    import torch  # noqa: PLC0415
    tok, model = z3q.tok_and_model(a.adapter); model.eval(); tok.padding_side = "left"
    budget = json.load(open(Path(a.data) / "audit.json"))[a.arm]["budget"]
    end_ids = {tok.eos_token_id, tok.convert_tokens_to_ids("<|im_end|>")}

    splits = []  # PREREG_CT_S1B_AMEND1: a batch that runs out of GPU memory is split in halves and generated again (counted)

    def gen_batch(texts):
        x = tok(texts, return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
        oom = False
        try:
            with torch.no_grad():
                y = model.generate(**x, max_new_tokens=budget, do_sample=False, pad_token_id=tok.pad_token_id)
        except torch.OutOfMemoryError:
            # PREREG_CT_S1B_AMEND3: only set a flag here. The exception references the frames of the failed generate() and keeps
            # their tensors alive until the except clause ends, so a retry inside it cannot use the memory (PyTorch FAQ, "My out
            # of memory exception handler can't allocate memory"). Measured on the RTX 3070, G_s0 27.11: 7.27-7.37 GiB stayed
            # allocated through every halving down to batch 1.
            oom = True
        if oom:
            del x; gc.collect(); torch.cuda.empty_cache()
            if len(texts) == 1:
                raise torch.OutOfMemoryError("PREREG_CT_S1B_AMEND3: a batch of 1 does not fit after freeing the failed batch")
            splits.append(len(texts)); h = len(texts) // 2
            return gen_batch(texts[:h]) + gen_batch(texts[h:])
        res_ = []
        for row in y[:, x["input_ids"].shape[1]:]:
            ids = row.tolist()
            res_.append((tok.decode(ids, skip_special_tokens=True).strip(), not (end_ids & set(ids))))
        return res_

    def generate(prompts):
        out = []
        for b in range(0, len(prompts), a.batch):
            out += gen_batch([z3q.render(tok, p) for p in prompts[b:b + a.batch]])
        return out

    def run_prog(it, prog):
        run = run_clingo(prog + "\n" + it["facts_prog"])
        return run, feedback(run)

    res = {"args": vars(a), "budget": budget, "sets": {}}
    t0 = time.time()
    for t in TESTS:
        items = rows(Path(a.data) / f"{t}.jsonl")
        if a.limit:
            items = items[:a.limit]
        first = generate([it["problem"] for it in items])
        recs = []
        for it, (text, hit) in zip(items, first):
            r = {"id": it["id"], "surface": it["surface"], "depth": it["depth"], "answer": it["answer"], "gen": text, "budget_hit": hit}
            if a.arm == "D":
                m = ANS.findall(text)
                r["none"] = (not hit) and bool(m) and m[-1] == it["answer"]
            else:
                run, fb = run_prog(it, text) if not hit else ({"status": "budget"}, "budget")
                r["run"], r["report"] = run, fb
                r["none"] = fb is None and run["answers"] == [it["answer"]]
            recs.append(r)
        if a.arm in ("G", "GR"):
            pool = [(j, r["report"]) for j, r in enumerate(recs) if r["report"] not in (None, "budget")]
            for cond in (("rep",) if a.arm == "G" else ("rep", "perm")):
                st = {i: {"prog": r["gen"], "report": r["report"], "calls": 1, "done": r["report"] is None, "ok": r["none"]}
                      for i, r in enumerate(recs)}
                for rd in range(1, 3):
                    todo = [i for i, s in st.items() if not s["done"] and s["report"] != "budget"]
                    if not todo:
                        break
                    prompts = []
                    for i in todo:
                        s, it = st[i], items[i]
                        rep = s["report"]
                        if cond == "perm":
                            others = [p for j, p in pool if j != i]
                            rep = random.Random(f"perm:{it['id']}:{rd}").choice(others) if others else rep
                        prompts.append(repair_prompt(it["problem"], mask(s["prog"], random.Random(f"mask:{it['id']}:{rd}")), rep))
                    for i, (text, hit) in zip(todo, generate(prompts)):
                        s, it = st[i], items[i]
                        s["calls"] += 1
                        if hit:
                            s["report"], s["done"] = "budget", True; continue
                        run, fb = run_prog(it, text)
                        s["prog"], s["report"] = text, fb
                        if fb is None:
                            s["done"], s["ok"] = True, run["answers"] == [it["answer"]]
                for i, s in st.items():
                    recs[i][cond], recs[i][cond + "_calls"] = s["ok"], s["calls"]
        summ = {c: sum(1 for r in recs if r.get(c)) for c in ("none", "rep", "perm") if c in recs[0]}
        res["sets"][t] = {"n": len(recs), "solved": summ, "budget_hits": sum(r["budget_hit"] for r in recs), "items": recs}
        print(a.arm, t, len(recs), summ, flush=True)
    res["seconds"] = round(time.time() - t0, 1); res["env"] = z3q.env_info(); res["oom_splits"] = splits
    import clingo  # noqa: PLC0415
    res["env"]["clingo"] = clingo.__version__
    Path(a.out).write_text(json.dumps(res), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    d = sp.add_parser("data"); d.add_argument("a_data"); d.add_argument("out")
    au = sp.add_parser("audit"); au.add_argument("--data", required=True)
    tr = sp.add_parser("train"); tr.add_argument("--arm", choices=("D", "G", "GR"), required=True)
    tr.add_argument("--seed", type=int, required=True); tr.add_argument("--data", required=True); tr.add_argument("--out", required=True)
    tr.add_argument("--max-steps", type=int, default=0); tr.add_argument("--longest-probe", action="store_true")
    ev = sp.add_parser("eval"); ev.add_argument("--arm", choices=("D", "G", "GR"), required=True)
    ev.add_argument("--adapter", required=True); ev.add_argument("--data", required=True); ev.add_argument("--out", required=True)
    ev.add_argument("--limit", type=int, default=0); ev.add_argument("--batch", type=int, default=16)
    a = ap.parse_args()
    {"data": cmd_data, "audit": cmd_audit, "train": cmd_train, "eval": cmd_eval}[a.cmd](a)


if __name__ == "__main__":
    main()
