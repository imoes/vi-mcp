"""Z1 plan B: train the extractive reader (DRAFT_PREREG_Z1_planb.md). Plain PyTorch, one GPU or CPU, float32; runs natively on Windows too.
Start: sjrhuschlee/deberta-v3-base-squad2 (a local directory). Windows of 384 tokens with stride 128, as the reader uses; a window without the answer learns "no answer" (the first token).
AdamW 2e-5, linear warm-up over 10 % and decay, batch 8, 2 epochs, gradient norm 1, seed 42. After every epoch held.jsonl is read the way ask_pipeline.py reads.
At the end OUT_DIR/tau.json, the threshold for replacing a listed value (ask_pipeline.TAU_REPLACE), from KIT_DIR/clean.jsonl alone, the held-out rows two blind readers agree on
(planb_check.py): the smallest margin over "no answer" at which at least 98 % of at least 30 answers are right. None: {"outcome": "NO-TAU"}. One model is written, no checkpoints.
usage: python planb_train.py KIT_DIR MODEL_DIR OUT_DIR [--steps N] [--batch B] [--epochs E]      (--steps, --batch: for smoke tests only)"""
import argparse
import json
import math
import random
import re
import time
from pathlib import Path

import torch
from transformers import AutoModelForQuestionAnswering, AutoTokenizer, get_linear_schedule_with_warmup

ap = argparse.ArgumentParser()
ap.add_argument("kit"); ap.add_argument("model"); ap.add_argument("out")
ap.add_argument("--steps", type=int, default=0); ap.add_argument("--batch", type=int, default=8); ap.add_argument("--epochs", type=int, default=2)
a = ap.parse_args()
LR, BATCH, MICRO, SEED, RIGHT_MIN, TAU_ANSWERS = 2e-5, a.batch, 4, 42, 0.98, 30
random.seed(SEED); torch.manual_seed(SEED)
DEV = "cuda" if torch.cuda.is_available() else "cpu"
tok = AutoTokenizer.from_pretrained(a.model)
model = AutoModelForQuestionAnswering.from_pretrained(a.model).float().to(DEV)
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
log = open(out / "train.log", "a", encoding="utf-8")


def say(**k):
    k = {"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())} | k
    print(json.dumps(k), flush=True); log.write(json.dumps(k) + "\n"); log.flush()


def rows(name):
    return [json.loads(x) for x in open(Path(a.kit) / name, encoding="utf-8")]


def encode(q, c):
    return tok(q, c, truncation="only_second", max_length=384, stride=128, return_overflowing_tokens=True, return_offsets_mapping=True)


def features(data):
    feats, lost = [], 0
    for r in data:
        enc, found = encode(r["question"], r["context"]), False
        for w in range(len(enc["input_ids"])):
            s = e = 0
            if r["start"] >= 0:
                x, y = r["start"], r["start"] + len(r["answer"])
                seq, off = enc.sequence_ids(w), enc["offset_mapping"][w]
                ctx = [k for k, v in enumerate(seq) if v == 1]
                # sentencepiece offsets may include the space before a word
                b = [k for k in ctx if off[k][0] <= x < off[k][1]]; f = [k for k in ctx if off[k][0] < y <= off[k][1]]
                if b and f:
                    s, e, found = b[0], f[-1], True
            feats.append((enc["input_ids"][w], s, e))
        lost += r["start"] >= 0 and not found
    return feats, lost


def read(q, c):
    """the same reading as ask_pipeline.Reader.ask: best span of at most 30 tokens, lowest no-answer score over the windows"""
    enc, best, null = encode(q, c), (-1e9, ""), 1e9
    for w in range(len(enc["input_ids"])):
        with torch.no_grad():
            o = model(input_ids=torch.tensor([enc["input_ids"][w]], device=DEV), attention_mask=torch.tensor([enc["attention_mask"][w]], device=DEV))
        s, e = o.start_logits[0].tolist(), o.end_logits[0].tolist()
        null = min(null, s[0] + e[0])
        seq, off = enc.sequence_ids(w), enc["offset_mapping"][w]
        ctx = [k for k, v in enumerate(seq) if v == 1]
        for i in ctx:
            for j in range(i, min(i + 30, ctx[-1] + 1)):
                if s[i] + e[j] > best[0]:
                    best = (s[i] + e[j], c[off[i][0]:off[j][1]].strip())
    return best[1], best[0] - null


def words(s):
    return set(re.sub(r"[^a-z0-9 ]", " ", s.lower()).split())


def evaluate(data):
    model.eval()
    res, pairs = {}, []
    for r in data:
        span, m = read(r["question"], r["context"])
        v, g = words(span), words(r["answer"])
        pairs.append((r["kind"], bool(r["start"] >= 0 and v and g and (v <= g or g <= v)), m))      # right: one form contains the other, as ask_pipeline.same
    for k in sorted({p[0] for p in pairs}):
        p = [x for x in pairs if x[0] == k]
        res[k] = {"n": len(p), "answered": sum(x[2] > 0 for x in p), "right": sum(x[1] and x[2] > 0 for x in p)}
    model.train()
    return res


def threshold(data):
    """(dict for tau.json); right = the readers gave a value and one form contains the other"""
    model.eval()
    said = []
    for r in data:
        span, m = read(r["question"], r["context"])
        v = words(span)
        if m > 0:
            said.append((m, any(v and (g := words(x)) and (v <= g or g <= v) for x in r["values"])))
    said.sort(key=lambda x: -x[0])
    res, good = {"outcome": "NO-TAU"}, 0
    for n, (m, ok) in enumerate(said, 1):
        good += ok
        if n >= TAU_ANSWERS and good / n >= RIGHT_MIN:
            res = {"outcome": "TAU", "tau": m, "answers_at_tau": n, "right_at_tau": good}
    model.train()
    return res | {"rows": len(data), "answers": len(said), "right": sum(x[1] for x in said)}


data = rows("train.jsonl")
held = rows("held.jsonl")
if a.steps:
    data, held = data[:BATCH * a.steps], held[:24]
feats, lost = features(data)
total = math.ceil(len(feats) / BATCH) * a.epochs
opt = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=0.01)
sched = get_linear_schedule_with_warmup(opt, int(0.1 * total), max(1, total))
say(event="start", device=DEV, gpu=torch.cuda.get_device_name(0) if DEV == "cuda" else None, torch=torch.__version__, rows=len(data), windows=len(feats), answers_not_found_in_a_window=lost, steps=total)
say(event="held before", **evaluate(held))
pad, step, t0 = tok.pad_token_id, 0, time.time()
model.train()
for ep in range(a.epochs):
    random.shuffle(feats)
    for k in range(0, len(feats), BATCH):
        b = feats[k:k + BATCH]; n = max(len(x[0]) for x in b)
        loss = 0.0
        for c in (b[z:z + MICRO] for z in range(0, len(b), MICRO)):          # gradients of the batch are summed over small parts, so that 8 GB are enough
            ids = torch.tensor([x[0] + [pad] * (n - len(x[0])) for x in c], device=DEV)
            mask = torch.tensor([[1] * len(x[0]) + [0] * (n - len(x[0])) for x in c], device=DEV)
            part = model(input_ids=ids, attention_mask=mask, start_positions=torch.tensor([x[1] for x in c], device=DEV),
                         end_positions=torch.tensor([x[2] for x in c], device=DEV)).loss * len(c) / len(b)
            part.backward()
            loss += part.item()
        assert math.isfinite(loss), f"loss {loss} at step {step}"
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step(); sched.step(); opt.zero_grad(); step += 1
        if step % 100 == 0 or (a.steps and step <= 3):
            say(event="step", step=step, of=total, loss=round(loss, 4), seconds=round(time.time() - t0))
        if a.steps and step >= a.steps:
            break
    say(event="held", epoch=ep + 1, **evaluate(held))
    if a.steps and step >= a.steps:
        break
t = threshold(rows("clean.jsonl")) if (Path(a.kit) / "clean.jsonl").exists() else {"outcome": "NO CLEAN ROWS"}
(out / "tau.json").write_text(json.dumps(t))
say(event="threshold", **t)
model.save_pretrained(out / "model", safe_serialization=True); tok.save_pretrained(out / "model")
say(event="done", steps=step, seconds=round(time.time() - t0))
