"""Z1 span chooser (PLAN_Z1_span.md): train the span head on DeBERTa-v3-base and write start/end logits for the gate. GPU.
  train   TRAIN_ROWS.jsonl GATE_ROWS.jsonl MODEL_DIR SEED OUT_DIR
  untrained                GATE_ROWS.jsonl MODEL_DIR SEED OUT_DIR      (arm U: the same encoder, a seeded untrained head)
MODEL_DIR: config.json + model.safetensors (microsoft/deberta-v3-base at revision 8ccc9b6f36199bec6961081d44eb72fb3f7353f3, the
encoder weights converted to float32; pinned). Rows are token ids made by span_data.py; this script needs no tokenizer.
Head: one linear layer 768 -> 2 (start, end) on the last hidden states. Loss (Clark & Gardner 2018, summed objective):
  -log sum_{s in starts} softmax(start)[s] - log sum_{e in ends} softmax(end)[e], softmax over the context tokens only.
Training: AdamW lr 3e-5, weight decay 0.01, batch 16 (micro-batch 4, 4 accumulation steps), linear warm-up 10 % then linear
decay, 2 epochs, gradient clipping 1.0, float32 weights with TF32 matmuls, seeded order. No token cap applies (no generation).
Output: OUT_DIR/gate_logits.jsonl {"id", "start": [...], "end": [...]} over all input tokens (3 decimals), OUT_DIR/log.json."""
import json
import math
import random
import sys
import time
from pathlib import Path

import torch
from torch import nn

LR, WD, MICRO, ACCUM, EPOCHS, WARM, CLIP = 3e-5, 0.01, 4, 4, 2, 0.1, 1.0
DEV = "cuda" if torch.cuda.is_available() else "cpu"


class SpanModel(nn.Module):
    def __init__(self, model_dir, seed):
        super().__init__()
        from transformers import DebertaV2Model
        self.enc = DebertaV2Model.from_pretrained(model_dir).float()
        torch.manual_seed(seed)
        self.head = nn.Linear(self.enc.config.hidden_size, 2)

    def forward(self, ids, att):
        h = self.enc(input_ids=ids, attention_mask=att).last_hidden_state
        st, en = self.head(h).unbind(-1)
        return st, en


def jl(p):
    return [json.loads(x) for x in open(p)]


def batch(rows):
    n = max(len(r["input_ids"]) for r in rows)
    ids = torch.zeros(len(rows), n, dtype=torch.long)
    att = torch.zeros(len(rows), n, dtype=torch.long)
    ctx = torch.zeros(len(rows), n, dtype=torch.bool)
    for k, r in enumerate(rows):
        m = len(r["input_ids"])
        ids[k, :m] = torch.tensor(r["input_ids"]); att[k, :m] = 1
        ctx[k, r["ctx"][0]:r["ctx"][1] + 1] = True
    return ids.to(DEV), att.to(DEV), ctx.to(DEV)


def span_loss(logits, ctx, targets):
    """-log of the summed probability of the target positions, softmax over the context tokens"""
    lg = logits.masked_fill(~ctx, -1e4)
    tm = torch.zeros_like(ctx)
    for k, t in enumerate(targets):
        tm[k, t] = True
    return (torch.logsumexp(lg, -1) - torch.logsumexp(lg.masked_fill(~tm, -1e4), -1)).mean()


def gate_logits(model, rows, out_p):
    model.eval()
    with torch.no_grad(), open(out_p, "w") as f:
        for k in range(0, len(rows), MICRO):
            rs = rows[k:k + MICRO]
            ids, att, _ctx = batch(rs)
            st, en = model(ids, att)
            for j, r in enumerate(rs):
                m = len(r["input_ids"])
                f.write(json.dumps({"id": r["id"], "start": [round(v, 3) for v in st[j, :m].tolist()],
                                    "end": [round(v, 3) for v in en[j, :m].tolist()]}, separators=(",", ":")) + "\n")


def setup(seed):
    random.seed(seed); torch.manual_seed(seed); torch.cuda.manual_seed_all(seed)
    torch.backends.cuda.matmul.allow_tf32 = True
    torch.backends.cudnn.allow_tf32 = True


def train(train_p, gate_p, model_dir, seed, out_dir):
    seed = int(seed); setup(seed)
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    rows, gate = jl(train_p), jl(gate_p)
    model = SpanModel(model_dir, seed).to(DEV)
    nd = ["bias", "LayerNorm.weight"]
    params = [{"params": [p for n, p in model.named_parameters() if not any(x in n for x in nd)], "weight_decay": WD},
              {"params": [p for n, p in model.named_parameters() if any(x in n for x in nd)], "weight_decay": 0.0}]
    opt = torch.optim.AdamW(params, lr=LR)
    steps = EPOCHS * math.ceil(len(rows) / (MICRO * ACCUM))
    warm = int(WARM * steps)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: (s + 1) / max(1, warm) if s < warm else max(0.0, (steps - s) / max(1, steps - warm)))
    log, t0, step = {"seed": seed, "rows": len(rows), "steps": steps, "loss": []}, time.time(), 0
    rnd = random.Random(seed)
    model.train()
    for ep in range(EPOCHS):
        order = list(range(len(rows))); rnd.shuffle(order)
        run, nb = 0.0, 0
        for k in range(0, len(order), MICRO):
            rs = [rows[i] for i in order[k:k + MICRO]]
            ids, att, ctx = batch(rs)
            st, en = model(ids, att)
            loss = span_loss(st, ctx, [r["starts"] for r in rs]) + span_loss(en, ctx, [r["ends"] for r in rs])
            (loss / ACCUM).backward()
            run += loss.item(); nb += 1
            if nb % ACCUM == 0:
                torch.nn.utils.clip_grad_norm_(model.parameters(), CLIP)
                opt.step(); sched.step(); opt.zero_grad(set_to_none=True); step += 1
                if step % 200 == 0:
                    log["loss"].append([ep, step, round(run / nb, 4), round(time.time() - t0)])
                    print(json.dumps(log["loss"][-1]), flush=True)
                    run, nb = 0.0, 0
        if nb % ACCUM:
            torch.nn.utils.clip_grad_norm_(model.parameters(), CLIP)
            opt.step(); sched.step(); opt.zero_grad(set_to_none=True); step += 1
    log["train_seconds"] = round(time.time() - t0)
    gate_logits(model, gate, out / "gate_logits.jsonl")
    torch.save(model.state_dict(), out / "model.pt")
    log["total_seconds"] = round(time.time() - t0)
    log["peak_memory_mib"] = round(torch.cuda.max_memory_allocated() / 2 ** 20) if DEV == "cuda" else None
    json.dump(log, open(out / "log.json", "w"), indent=1)


def untrained(gate_p, model_dir, seed, out_dir):
    seed = int(seed); setup(seed)
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    model = SpanModel(model_dir, seed).to(DEV)
    gate_logits(model, jl(gate_p), out / "gate_logits.jsonl")
    json.dump({"seed": seed, "untrained": True}, open(out / "log.json", "w"), indent=1)


if __name__ == "__main__":
    if len(sys.argv) == 7 and sys.argv[1] == "train":
        train(*sys.argv[2:])
    elif len(sys.argv) == 6 and sys.argv[1] == "untrained":
        untrained(*sys.argv[2:])
    else:
        print(__doc__)
        sys.exit(2)
