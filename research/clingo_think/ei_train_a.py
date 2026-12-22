"""PREREG_CT_EI stage A training: continued SFT of a CT S1A G checkpoint (the "--init" of PREREG_CT_EI_DRAFT §11.5), with the
checkpoint's own closed vocabulary. The loop is s1a_train.py's: loss on the target and <eos> only, AdamW (weight decay 0.01),
5 % warm-up then cosine to 0, gradient clip 1.0, length-bucketed batches (chunks of 50 batches sorted by length) shuffled per
seed. What differs: the weights and the vocabulary come from the start checkpoint; lr and steps come from the freeze (3e-4,
1,000 steps per round); rows are given as (prompt, target) pairs; a row with a token outside the vocabulary stops the run.
"Trained tokens" = the non-padding tokens (prompt + target) of all batches; plan_steps() finds the step count whose batches
reach a token target, by replaying the same seeded batch order without training (arm a's token matching).
Library use: train(...) -> stats dict; the saved checkpoint has s1a_train's format (model, vocab, cfg, max_target)."""
from __future__ import annotations

import hashlib
import math
import random
import time
from pathlib import Path

import torch
import torch.nn.functional as F

import gpt
from s1a_train import tokens

BOS, EOS, UNK, SEP = 1, 2, 3, 4
LR, STEPS_PER_ROUND, BS, WD, CLIP = 3e-4, 1000, 32, 0.01, 1.0


def encode_rows(vocab, rows):
    """rows: [(prompt, target)] -> flat int16 tensor, meta [(offset, prompt_len, total_len)], max target length; any unknown
    token raises (the closed vocabulary must cover every row)"""
    ix = {t: i for i, t in enumerate(vocab)}
    flat, meta, max_target, unknown = [], [], 0, set()
    for prompt, target in rows:
        tp, tt = tokens(prompt), tokens(target)
        for t in tp + tt:
            if t not in ix:
                unknown.add(t)
        p = [BOS] + [ix.get(t, UNK) for t in tp] + [SEP]
        q = [ix.get(t, UNK) for t in tt] + [EOS]
        meta.append((len(flat), len(p), len(p) + len(q)))
        flat += p + q
        max_target = max(max_target, len(q))
    if unknown:
        raise ValueError(f"tokens outside the checkpoint vocabulary: {sorted(unknown)[:10]}")
    return torch.tensor(flat, dtype=torch.int16), meta, max_target


class Order:
    """s1a_train's batch order: when empty, shuffle all rows, sort chunks of 50 batches by length, cut, shuffle the batches"""

    def __init__(self, meta, bs, rnd):
        self.meta, self.bs, self.rnd, self.order = meta, bs, rnd, []

    def next(self):
        if not self.order:
            perm = list(range(len(self.meta)))
            self.rnd.shuffle(perm)
            bl = []
            for c in range(0, len(perm), 50 * self.bs):
                ch = sorted(perm[c:c + 50 * self.bs], key=lambda i: self.meta[i][2])
                bl += [ch[j:j + self.bs] for j in range(0, len(ch), self.bs)]
            self.rnd.shuffle(bl)
            self.order = bl
        return self.order.pop()


def batch_tokens(meta, batch):
    return sum(meta[i][2] for i in batch)


def plan_steps(meta, seed_tag, target_tokens, bs=BS, max_steps=100_000):
    """the smallest step count whose batches (same seeded order as train()) hold at least target_tokens trained tokens"""
    o, total = Order(meta, bs, random.Random(seed_tag)), 0
    for step in range(1, max_steps + 1):
        total += batch_tokens(meta, o.next())
        if total >= target_tokens:
            return step, total
    raise ValueError("token target not reached")


def train(init_ck, rows, steps, seed_tag, out_path, lr=LR, bs=BS, device="cuda", log=print):
    ck = torch.load(init_ck, map_location="cpu", weights_only=False)
    vocab, cfg = ck["vocab"], ck["cfg"]
    flat, meta, max_target = encode_rows(vocab, rows)
    torch.manual_seed(int(hashlib.sha256(seed_tag.encode()).hexdigest()[:8], 16))
    rnd = random.Random(seed_tag)
    dev = torch.device(device)
    model = gpt.GPT(len(vocab), cfg["d"], cfg["layers"], cfg["heads"], cfg["maxlen"], "rope", 0).to(dev)
    model.load_state_dict(ck["model"])
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=WD)
    warm = max(1, steps // 20)
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: min(1, (s + 1) / warm) * 0.5 * (1 + math.cos(math.pi * min(1, s / steps))))
    order = Order(meta, bs, rnd)
    model.train()
    t0, trained, losses = time.time(), 0, []
    for step in range(steps):
        batch = order.next()
        trained += batch_tokens(meta, batch)
        L = max(meta[i][2] for i in batch)
        B = len(batch)
        idx = torch.zeros(B, L, dtype=torch.long)
        tgt = torch.full((B, L), -100, dtype=torch.long)
        km = torch.zeros(B, L, dtype=torch.bool)
        for r, i in enumerate(batch):
            off, lp, lt = meta[i]
            s = flat[off:off + lt].long()
            idx[r, :lt] = s
            km[r, :lt] = True
            tgt[r, lp - 1:lt - 1] = s[lp:]
        idx, tgt, km = idx.to(dev), tgt.to(dev), km.to(dev)
        lg = model(idx, torch.arange(L, device=dev)[None].expand(B, L), km)
        loss = F.cross_entropy(lg.view(-1, lg.shape[-1]), tgt.view(-1), ignore_index=-100)
        opt.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), CLIP)
        opt.step()
        sched.step()
        if step % 100 == 0 or step + 1 == steps:
            losses.append((step, round(loss.item(), 5)))
    secs = time.time() - t0
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    torch.save({"model": model.state_dict(), "vocab": vocab, "cfg": cfg, "max_target": max(ck["max_target"], max_target),
                "ei": {"init": str(init_ck), "steps": steps, "lr": lr, "rows": len(rows), "seed_tag": seed_tag}}, out_path)
    stats = {"steps": steps, "rows": len(rows), "trained_tokens": trained, "lr": lr, "seconds": round(secs, 1),
             "losses": losses, "seed_tag": seed_tag}
    log(f"trained {Path(out_path).name}: {steps} steps, {len(rows)} rows, {trained} tokens, {secs:.0f} s, last loss {losses[-1][1]}")
    return stats
