"""PREREG_CT_Z12_L2: vote against repair at <= 3 calls, evaluation only, on a stored CT-S2 GR adapter.

Call 1 and the repair condition are NOT generated again: they come from the run's stored eval.json (first try "gen"/"report",
repair "info", "perm"). For every item whose stored first try is flagged (s2.flagged; a "budget" first try counts as done, as in
s2.repair), this script samples two programs from the item's ORIGINAL prompt and records:
- vote: among first try, sample 1, sample 2, every program whose clingo run on the item's facts gives exactly one answer set with
  exactly one answer/1 atom casts one vote for that atom; most votes win, a tie goes to the earliest program's answer; the final
  program is the earliest program with the winning answer; with no vote, the final program is the first try;
- retry: the earliest unflagged program among first try, sample 1, sample 2, else sample 2.
Selection never sees the gold program or the gold answer. Scoring: s2_score.semantic (Amendment 2 scorer).
Sampling (Qwen3 model card, non-thinking mode): temperature 0.7, top_p 0.8, top_k 20, min_p 0 (transformers' default: off).
Seed before each batched generate call: torch.manual_seed(seed_for(run, file, k, batch_start)); batches in stored item order.
usage:
  z12_vote.py run   --run runs/GR_s0 --data data --files testD5,testD7 --out OUT.json [--batch 16]
  z12_vote.py smoke --run runs/GR_s0 --data data --out SMOKE.json        (16 testI items, k = 1, 2 for all; unscored)"""
import argparse
import gc
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "symbolic_regression" / "z3"))
sys.path.insert(0, str(HERE))

TEMPERATURE, TOP_P, TOP_K = 0.7, 0.8, 20


def seed_for(run, file, k, batch_start):
    return int(hashlib.sha256(f"ct-z12-l2:{run}:{file}:k{k}:b{batch_start}".encode()).hexdigest()[:8], 16)


def single_answer(solved):
    """solved = (status, answers) of s2_score.solve on the item's facts -> the one answer atom, or None"""
    st, ans = solved
    return ans[0] if st == "ok" and len(ans) == 1 else None


def select_vote(answers):
    """answers: per program (first try, sample 1, sample 2) its single answer or None -> (index of the final program, winner)"""
    counts = {}
    for a in answers:
        if a is not None:
            counts[a] = counts.get(a, 0) + 1
    if not counts:
        return 0, None
    best = max(counts.values())
    winner = next(a for a in answers if a is not None and counts[a] == best)  # tie -> earliest program's answer
    return answers.index(winner), winner


def select_retry(flags):
    """flags: per program whether s2.flagged(report) -> index of the earliest unflagged program, else the last"""
    for i, f in enumerate(flags):
        if not f:
            return i
    return len(flags) - 1


def rows(p):
    return [json.loads(x) for x in open(p, encoding="utf-8")]


def load_model(adapter):
    import z3q  # noqa: PLC0415
    tok, model = z3q.tok_and_model(adapter)
    model.eval(); tok.padding_side = "left"
    return tok, model


def make_sampler(tok, model, budget, splits):
    import torch  # noqa: PLC0415
    import z3q  # noqa: PLC0415
    end_ids = {tok.eos_token_id, tok.convert_tokens_to_ids("<|im_end|>")}

    def gen_batch(texts):  # the S2 OOM halving (PREREG_CT_S1B_AMEND3), unchanged
        x = tok(texts, return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
        oom = False
        try:
            with torch.no_grad():
                y = model.generate(**x, max_new_tokens=budget, do_sample=True, temperature=TEMPERATURE, top_p=TOP_P, top_k=TOP_K,
                                   pad_token_id=tok.pad_token_id)
        except torch.OutOfMemoryError:
            oom = True
        if oom:
            del x; gc.collect(); torch.cuda.empty_cache()
            if len(texts) == 1:
                raise torch.OutOfMemoryError("a batch of 1 does not fit after freeing the failed batch")
            splits.append(len(texts)); h = len(texts) // 2
            return gen_batch(texts[:h]) + gen_batch(texts[h:])
        out = []
        for row in y[:, x["input_ids"].shape[1]:]:
            ids = row.tolist()
            out.append((tok.decode(ids, skip_special_tokens=True).strip(), not (end_ids & set(ids))))
        return out

    def sample(prompts, run, file, k, batch):
        out = []
        for b in range(0, len(prompts), batch):
            torch.manual_seed(seed_for(run, file, k, b))
            out += gen_batch([z3q.render(tok, p) for p in prompts[b:b + batch]])
        return out
    return sample


def cmd_run(a):
    import s2  # noqa: PLC0415  (flagged)
    import s2_score as SC  # noqa: PLC0415
    import z3q  # noqa: PLC0415
    run = Path(a.run).name
    ev = json.loads((Path(a.run) / "eval.json").read_text())
    budget = json.load(open(Path(a.data) / "audit.json"))["GR"]["budget"]
    assert budget == ev["budget"], (budget, ev["budget"])
    tok, model = load_model(str(Path(a.run) / "adapter"))
    splits = []
    sample = make_sampler(tok, model, budget, splits)
    res = {"args": vars(a), "budget": budget, "sampling": {"temperature": TEMPERATURE, "top_p": TOP_P, "top_k": TOP_K, "min_p": 0},
           "sets": {}}
    t0 = time.time()
    for f in a.files.split(","):
        items = {it["id"]: it for it in rows(Path(a.data) / f"{f}.jsonl")}
        recs = ev["sets"][f]["items"]
        todo = [r for r in recs if r["report"] != "budget" and s2.flagged(r["report"])]
        prompts = [items[r["id"]]["problem"] for r in todo]
        s1 = sample(prompts, run, f, 1, a.batch)
        s2_ = sample(prompts, run, f, 2, a.batch)
        out = []
        for r in recs:
            it = items[r["id"]]
            o = {"id": r["id"], "flagged": r in todo, "none": r["none"], "info": r["info"], "perm": r["perm"],
                 "info_calls": r["info_calls"]}
            if not o["flagged"]:
                o.update(vote=r["none"], retry=r["none"], vote_calls=1, vote_final=0, retry_final=0,
                         vote_answer_ok=r["answer_ok"], any_semantic=r["none"])
                out.append(o); continue
            j = todo.index(r)
            progs = [(r["gen"], False), s1[j], s2_[j]]
            info = []
            for text, hit in progs:
                if hit:
                    info.append({"text": text, "budget_hit": True, "solve": ["budget", []], "report": "budget",
                                 "semantic": False})
                    continue
                st = SC.solve(text + "\n" + it["facts_prog"])
                info.append({"text": text, "budget_hit": False, "solve": [st[0], st[1]], "report": SC.report(it, text),
                             "semantic": SC.semantic(it, text)["semantic"]})
            answers = [None if p["budget_hit"] else single_answer(tuple(p["solve"])) for p in info]
            vi, winner = select_vote(answers)
            ri = select_retry([p["budget_hit"] or s2.flagged(p["report"]) for p in info])
            o["first_recomputed_equal"] = info[0]["semantic"] == r["none"]  # scorer reproduction check on the stored first try
            info[0]["semantic"] = r["none"]  # the stored first-try score counts
            o.update(samples=info[1:], answers=answers, vote_final=vi, vote_winner=winner, vote=info[vi]["semantic"],
                     vote_answer_ok=(winner == it["answer"]) if winner is not None else (answers[0] == it["answer"]),
                     retry_final=ri, retry=info[ri]["semantic"], vote_calls=3,
                     any_semantic=any(p["semantic"] for p in info))
            out.append(o)
        summ = {c: sum(1 for o in out if o[c]) for c in ("none", "info", "perm", "vote", "retry", "any_semantic", "vote_answer_ok")}
        summ["flagged"] = len(todo)
        summ["first_recomputed_unequal"] = sum(1 for o in out if o["flagged"] and not o["first_recomputed_equal"])
        res["sets"][f] = {"n": len(out), "solved": summ, "items": out}
        print(run, f, summ, flush=True)
    res["seconds"] = round(time.time() - t0, 1); res["env"] = z3q.env_info(); res["oom_splits"] = splits
    import clingo  # noqa: PLC0415
    res["env"]["clingo"] = clingo.__version__
    Path(a.out).write_text(json.dumps(res), encoding="utf-8")


def cmd_smoke(a):
    import z3q  # noqa: PLC0415
    ev = json.loads((Path(a.run) / "eval.json").read_text())
    tok, model = load_model(str(Path(a.run) / "adapter"))
    splits = []
    sample = make_sampler(tok, model, ev["budget"], splits)
    items = rows(Path(a.data) / "testI.jsonl")[:16]
    t0 = time.time()
    s = sample([it["problem"] for it in items], "smoke", "testI", 1, 16)
    t1 = time.time()
    Path(a.out).write_text(json.dumps({"unscored": True, "n": 16, "seconds_one_batch": round(t1 - t0, 1),
                                       "budget_hits": sum(1 for _, h in s if h), "env": z3q.env_info(), "oom_splits": splits}))
    print("smoke", round(t1 - t0, 1), "s for one batch of 16", flush=True)


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in ("run", "smoke"):
        p = sp.add_parser(name)
        p.add_argument("--run", required=True); p.add_argument("--data", required=True); p.add_argument("--out", required=True)
        p.add_argument("--files", default="testD5,testD7"); p.add_argument("--batch", type=int, default=16)
    a = ap.parse_args()
    (cmd_run if a.cmd == "run" else cmd_smoke)(a)


if __name__ == "__main__":
    main()
