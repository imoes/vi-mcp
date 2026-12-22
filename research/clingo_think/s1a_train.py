"""CT S1 part A training (PREREG_CT_S1.md): one from-scratch GPT per arm (D, F, G, GR) and seed on the same family-D items.

The training loop is the R2-small one (research/symbolic_regression/z3/r2train_h.py, itself from h13train.py): loss on the target
and <eos> only, AdamW with weight decay 0.01, 5 % warm-up then cosine, gradient clip 1.0, length-bucketed batches shuffled per seed,
resumable checkpoints. Only the arms, the files, the model size (W-lab sizes) and the end of the run differ: at the end the final
weights and the vocabulary are saved for s1a_eval.py.

- vocabulary: the union of tokens() over the prompts and targets of ALL arms' training files and all test/dev files, plus MASK,
  sorted, <pad> <bos> <eos> <unk> first — identical for every arm and seed.
- sequence: <bos> prompt-tokens <sep> target-tokens <eos>.

usage: s1a_train.py --data DIR --arm D|F|G|GR --seed 0 [--steps 10000] [--device cuda] [--out runs]"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import random
import re
import time
from pathlib import Path

import torch
import torch.nn.functional as F

import gpt

SPECIAL = ["<pad>", "<bos>", "<eos>", "<unk>", "<sep>"]
TOK = re.compile(r":-|<=|!=|⇒|[A-Za-z_][A-Za-z0-9_]*|\d+|\n|\S")
ARMS = ("D", "F", "G", "GR")
EVAL_FILES = ("dev", "testI", "testD5", "testD7")


def tokens(text):
    return TOK.findall(text)


def load(path):
    path = Path(path)
    if not path.exists() and Path(str(path) + ".gz").exists():
        path = Path(str(path) + ".gz")
    op = gzip.open if path.suffix == ".gz" else open
    with op(path, "rt", encoding="utf-8") as f:
        return [json.loads(l) for l in f]


def build_vocab(data):
    types = {"MASK"}
    for arm in ARMS:
        for d in load(data / f"train_{arm}.jsonl"):
            types |= set(tokens(d["prompt"])) | set(tokens(d["target"]))
    for sp in EVAL_FILES:
        for d in load(data / f"{sp}.jsonl"):
            types |= set(tokens(d["problem"]))
            for arm in ("D", "F", "G"):
                types |= set(tokens(d[arm]))
    return SPECIAL + sorted(types - set(SPECIAL))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True); ap.add_argument("--arm", required=True, choices=ARMS)
    ap.add_argument("--seed", type=int, default=0); ap.add_argument("--steps", type=int, default=10000)
    ap.add_argument("--stop-at", type=int, default=0); ap.add_argument("--bs", type=int, default=32)
    ap.add_argument("--lr", type=float, default=1e-3); ap.add_argument("--d", type=int, default=256)
    ap.add_argument("--layers", type=int, default=6); ap.add_argument("--heads", type=int, default=8)
    ap.add_argument("--threads", type=int, default=4); ap.add_argument("--ckpt-every", type=int, default=1000)
    ap.add_argument("--max-train", type=int, default=0); ap.add_argument("--out", default="runs")
    ap.add_argument("--device", default="cuda")
    a = ap.parse_args()
    torch.set_num_threads(a.threads)
    data, out = Path(a.data), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    name = f"{a.arm}_s{a.seed}"
    vocab = build_vocab(data)
    ix = {t: i for i, t in enumerate(vocab)}
    BOS, EOS, SEP = 1, 2, 4

    def enc(s):
        return [ix.get(t, 3) for t in tokens(s)]

    train = load(data / f"train_{a.arm}.jsonl")
    if a.max_train:
        train = train[:a.max_train]
    flat, meta, max_target = [], [], 0
    for d in train:
        p, q = [BOS] + enc(d["prompt"]) + [SEP], enc(d["target"]) + [EOS]
        meta.append((len(flat), len(p), len(p) + len(q)))
        flat += p + q
        max_target = max(max_target, len(q))
    flat = torch.tensor(flat, dtype=torch.int16)
    maxlen = max(m[2] for m in meta) + 2 * max_target + 600  # room for a repair prompt at test time
    torch.manual_seed(a.seed)
    rnd = random.Random(a.seed)
    dev = torch.device(a.device)
    if a.device != "cpu":
        torch.cuda.manual_seed_all(a.seed)
    model = gpt.GPT(len(vocab), a.d, a.layers, a.heads, maxlen, "rope", 0).to(dev)
    nparam = sum(p.numel() for p in model.parameters())
    opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=0.01)
    warm = max(1, a.steps // 20)
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: min(1, (s + 1) / warm) * 0.5 * (1 + math.cos(math.pi * min(1, s / a.steps))))
    ck_path = out / "ckpt" / f"{name}.pt"
    order, losses, start, t_before = [], [], 0, 0.0
    if ck_path.exists():
        ck = torch.load(ck_path, map_location=dev, weights_only=False)
        model.load_state_dict(ck["model"]); opt.load_state_dict(ck["opt"]); sched.load_state_dict(ck["sched"])
        rnd.setstate(ck["rnd"]); torch.set_rng_state(ck["torch_rng"].cpu())
        order, losses, start, t_before = ck["order"], ck["losses"], ck["step"], ck["t_train"]
        print(name, "resumed at step", start, flush=True)
    print(name, "params", nparam, "vocab", len(vocab), "rows", len(meta), "maxlen", maxlen, "max_target", max_target, flush=True)

    def save(step, t_train):
        ck_path.parent.mkdir(exist_ok=True)
        tmp = ck_path.with_suffix(".tmp")
        torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "sched": sched.state_dict(), "rnd": rnd.getstate(),
                    "torch_rng": torch.get_rng_state(), "order": order, "losses": losses, "step": step, "t_train": t_train}, tmp)
        tmp.replace(ck_path)

    model.train()
    t_start, last_print = time.time(), time.time()
    step = start
    for step in range(start, a.steps):
        if not order:
            perm = list(range(len(meta)))
            rnd.shuffle(perm)
            bl = []
            for c in range(0, len(perm), 50 * a.bs):
                ch = sorted(perm[c:c + 50 * a.bs], key=lambda i: meta[i][2])
                bl += [ch[j:j + a.bs] for j in range(0, len(ch), a.bs)]
            rnd.shuffle(bl)
            order = bl
        batch = order.pop()
        L = max(meta[i][2] for i in batch)
        B = len(batch)
        idx = torch.zeros(B, L, dtype=torch.long)
        tgt = torch.full((B, L), -100, dtype=torch.long)
        km = torch.zeros(B, L, dtype=torch.bool)
        for r, i in enumerate(batch):
            off, lp, lt = meta[i]
            s = flat[off:off + lt].long()
            idx[r, :lt] = s; km[r, :lt] = True
            tgt[r, lp - 1:lt - 1] = s[lp:]
        idx, tgt, km = idx.to(dev), tgt.to(dev), km.to(dev)
        lg = model(idx, torch.arange(L, device=dev)[None].expand(B, L), km)
        loss = F.cross_entropy(lg.view(-1, lg.shape[-1]), tgt.view(-1), ignore_index=-100)
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
        s1 = step + 1
        if step % 100 == 0 or s1 == a.steps:
            losses.append((step, round(loss.item(), 5)))
        if step % 500 == 0 or time.time() - last_print > 600:
            print(f"{name} step {step} loss {loss.item():.4f} s/step {(time.time() - t_start) / max(1, s1 - start):.3f}", flush=True)
            last_print = time.time()
        if s1 % a.ckpt_every == 0 or s1 == a.stop_at:
            save(s1, t_before + time.time() - t_start)
        if a.stop_at and s1 >= a.stop_at:
            break
    t_train = t_before + time.time() - t_start
    done = (not a.stop_at) or a.stop_at >= a.steps
    if done:
        torch.save({"model": model.state_dict(), "vocab": vocab, "cfg": {"d": a.d, "layers": a.layers, "heads": a.heads,
                    "maxlen": maxlen}, "max_target": max_target}, out / f"{name}.final.pt")
        if ck_path.exists():
            ck_path.unlink()
    res = {"args": vars(a), "params": nparam, "vocab": len(vocab), "rows": len(meta), "max_target": max_target,
           "step": step + 1, "complete": done, "losses": losses, "seconds_train": round(t_train, 1),
           "device_name": torch.cuda.get_device_name(0) if a.device != "cpu" else "cpu"}
    (out / f"{name}.train.json").write_text(json.dumps(res))
    print(name, "DONE" if done else f"STOPPED at {step + 1}", "train_s", round(t_train, 1), flush=True)


if __name__ == "__main__":
    main()
