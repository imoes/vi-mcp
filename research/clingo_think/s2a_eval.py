"""CT S2 part A2 evaluation (PREREG_CT_S2, part A2): one trained from-scratch model (s2a_train.py), arm D or Diter, all S2 test
files; scored as in the Qwen part (s2_score.py): D by trace validity of its whole generation; Diter by s2.run_diter (one step per
call, s2_score.check_step validates, rejected steps answered with "Rejected:", 3rd rejection or 40 calls fail).
Greedy; budget per call = 2 x max(the arm's longest training target, the longest gold target over the test files; Diter: the
longest gold line). Results as JSON (no weights).

usage: s2a_eval.py --data DIR --model RUN.final.pt --arm D|Diter --out RUN.eval.json [--device cuda] [--sets ...] [--max-items N]"""
import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "symbolic_regression" / "z3"))
sys.path.insert(0, str(HERE))
import torch  # noqa: E402

import gpt  # noqa: E402
import s2  # noqa: E402
import s2_score as SC  # noqa: E402
from s1a_common import detok  # noqa: E402
from s1a_train import load, tokens  # noqa: E402

SETS = "testI,testD5,testD7,testT7,testA5"


def data_sets(data):  # the test files named in the data's manifest.json (A2: the five S2 files; A2-cal: calI, calT7)
    m = Path(data) / "manifest.json"
    return ",".join(json.loads(m.read_text())["tests"]) if m.exists() else SETS


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True); ap.add_argument("--model", required=True)
    ap.add_argument("--arm", required=True, choices=["D", "Diter"]); ap.add_argument("--out", required=True)
    ap.add_argument("--device", default="cuda"); ap.add_argument("--sets", default="")
    ap.add_argument("--max-items", type=int, default=0)
    a = ap.parse_args()
    t0 = time.time()
    ck = torch.load(a.model, map_location="cpu", weights_only=False)
    vocab, cfg = ck["vocab"], ck["cfg"]
    ix = {t: i for i, t in enumerate(vocab)}
    BOS, EOS, SEP = 1, 2, 4
    dev = torch.device(a.device)
    model = gpt.GPT(len(vocab), cfg["d"], cfg["layers"], cfg["heads"], cfg["maxlen"], "rope", 0).to(dev)
    model.load_state_dict(ck["model"]); model.eval()
    files = data_sets(a.data).split(",")  # the budget uses every test file of the data, whatever --sets evaluates
    a.sets = a.sets or ",".join(files)
    if a.arm == "D":
        gold_max = max(len(tokens(it["D"])) + 1 for sp in files for it in load(Path(a.data) / f"{sp}.jsonl"))
    else:
        gold_max = max(len(tokens(l)) + 1 for sp in files for it in load(Path(a.data) / f"{sp}.jsonl") for l in it["D"].splitlines())
    max_new = 2 * max(ck["max_target"], gold_max)

    def enc(s):
        return [BOS] + [ix.get(t, 3) for t in tokens(s)] + [SEP]

    @torch.no_grad()
    def generate(prompts):
        ids = [enc(p) for p in prompts]
        order = sorted(range(len(ids)), key=lambda i: len(ids[i]))
        res = [None] * len(ids)
        for b in range(0, len(ids), 32):
            idxs = order[b:b + 32]
            for i, g in zip(idxs, gpt.greedy(model, [ids[i] for i in idxs], EOS, max_new)):
                hit = len(g) >= max_new
                g = [t for t in g if t != EOS]
                res[i] = (detok([vocab[t] for t in g]), hit)
        return res

    out = {"args": vars(a), "max_new": max_new, "sets": {}}
    for sname in a.sets.split(","):
        items = load(Path(a.data) / f"{sname}.jsonl")
        if a.max_items:
            items = items[:a.max_items]
        recs = [{"id": it["id"], "depth": it["depth"], "answer": it["answer"], "n_cand": it["n_candidates"]} for it in items]
        if a.arm == "D":
            for r, it, (text, hit) in zip(recs, items, generate([it["problem"] for it in items])):
                c = SC.check_trace(it, text)
                r.update(gen=text, budget_hit=hit, valid=(not hit) and c["valid"], answer_ok=(not hit) and c["answer_ok"],
                         first_bad=c["first_bad"], steps=c["steps"])
        else:
            s2.run_diter(items, recs, generate)
        summ = {k: sum(1 for r in recs if r.get(k)) for k in ("valid", "answer_ok")}
        summ["answer_ok_chance_corrected"] = round(sum(((1 if r.get("answer_ok") else 0) - 1 / r["n_cand"]) / (1 - 1 / r["n_cand"])
                                                       for r in recs), 2)
        out["sets"][sname] = {"n": len(recs), "solved": summ, "budget_hits": sum(1 for r in recs if r.get("budget_hit")), "items": recs}
        print(a.arm, sname, len(recs), summ, flush=True)
    out["seconds"] = round(time.time() - t0, 1)
    Path(a.out).write_text(json.dumps(out), encoding="utf-8")


if __name__ == "__main__":
    main()
