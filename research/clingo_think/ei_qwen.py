"""PREREG_CT_EI stage B (DRAFT): Qwen3-0.6B pieces of the EI loop, for the RTX 3070 (Linux container) and the RTX 3060 (Windows).
- load(adapter, device, trainable): base Qwen/Qwen3-0.6B at the pinned revision (z3q.REV), fp32, plus a LoRA adapter;
- generate(...): per question one greedy program and/or K samples at temperature T with top_k = 0, top_p = 1.0, exactly as
  ei_p3b_qwen.py did in pre-check P3 (render, budget 384 = Z12 L1 audit.json's GR budget, entropy of the full distribution);
- encode(tok, prompt, target): the chat-rendered row (z3q.render + z3q.encode's checks), loss on the target only;
- Order / plan_steps: rows shuffled per epoch with a seeded random.Random, batches of ACCUM consecutive rows (micro-batch 1);
  plan_steps replays the order without a model to find arm a's token-matched step count;
- train(...): the CT-S2 GR recipe (z3q.cmd_train via s2.cmd_train): LoRA r16/alpha32 on all linear layers (inherited from the
  start adapter), AdamW lr 2e-4, weight decay 0, 5 % warm-up then cosine, clip 1.0, micro-batch 1 x accumulation 16, gradient
  checkpointing, fp32. It continues the start adapter (is_trainable=True) for the given number of steps.
"Trained tokens" = all tokens of the rows of all steps (prompt + target), as z3q.cmd_train counts ntok."""
import hashlib
import math
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
for p in (HERE, HERE.parent / "symbolic_regression" / "z3"):
    sys.path.insert(0, str(p))

BASE = "Qwen/Qwen3-0.6B"
REV = "c1899de289a04d12100db370d81485cdf75e47ca"  # = z3q.REV
BUDGET = 384
LR, ACCUM, STEPS_PER_ROUND = 2e-4, 16, 750


def render(tok, prompt, target=None):
    msgs = [{"role": "user", "content": prompt}]
    pre = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True, enable_thinking=False)
    if target is None:
        return pre
    full = tok.apply_chat_template(msgs + [{"role": "assistant", "content": target}], tokenize=False, enable_thinking=False)
    return pre, full


def encode(tok, prompt, target):
    pre, full = render(tok, prompt, target)
    assert full.startswith(pre), "chat template: prompt is not a prefix of the full text"
    p = tok(pre, add_special_tokens=False)["input_ids"]
    f = tok(full, add_special_tokens=False)["input_ids"]
    assert f[:len(p)] == p, "tokenisation of the prefix differs inside the full text"
    return f, len(p)


def load(adapter, device="cuda", trainable=False):
    import torch  # noqa: PLC0415
    from peft import PeftModel  # noqa: PLC0415
    from transformers import AutoModelForCausalLM, AutoTokenizer  # noqa: PLC0415
    tok = AutoTokenizer.from_pretrained(BASE, revision=REV)
    model = AutoModelForCausalLM.from_pretrained(BASE, revision=REV, dtype=torch.float32).to(device)
    model = PeftModel.from_pretrained(model, str(adapter), is_trainable=trainable)
    return tok, model


def generate(tok, model, items, k, temperature, seed_tag, device="cuda", budget=BUDGET, greedy=True):
    """-> per item {"greedy": {...} or None, "samples": [...]}; each {text, budget_hit, entropy}"""
    import torch  # noqa: PLC0415
    from transformers import LogitsProcessor, LogitsProcessorList  # noqa: PLC0415
    model.eval()
    tok.padding_side = "left"
    end_ids = {tok.eos_token_id, tok.convert_tokens_to_ids("<|im_end|>")}

    class Entropy(LogitsProcessor):
        def __init__(self):
            self.steps = []

        def __call__(self, input_ids, scores):
            lp = torch.log_softmax(scores.float(), -1)
            self.steps.append(-(lp.exp() * lp).nan_to_num(0.0).sum(-1).cpu())
            return scores

    def decode(rows, n_in, ent=None):
        out = []
        for i, row in enumerate(rows[:, n_in:].tolist()):
            stop = next((j for j, t in enumerate(row) if t in end_ids), None)
            n = len(row) if stop is None else stop + 1
            e = round(float(torch.stack([s[i] for s in ent.steps[:n]]).mean()), 6) if ent is not None and ent.steps else None
            out.append({"text": tok.decode(row, skip_special_tokens=True).strip(), "budget_hit": stop is None, "entropy": e})
        return out

    res = []
    for it in items:
        x = tok([render(tok, it["problem"])], return_tensors="pt", add_special_tokens=False).to(device)
        n_in = x["input_ids"].shape[1]
        rec = {"id": it["id"], "greedy": None, "samples": []}
        with torch.no_grad():
            if greedy:
                g = model.generate(**x, max_new_tokens=budget, do_sample=False, pad_token_id=tok.pad_token_id)
                rec["greedy"] = decode(g, n_in)[0]
            if k:
                torch.manual_seed(int(hashlib.sha256(f"{seed_tag}:{it['id']}".encode()).hexdigest()[:8], 16))
                ent = Entropy()
                s = model.generate(**x, max_new_tokens=budget, do_sample=True, temperature=temperature, top_k=0, top_p=1.0,
                                   num_return_sequences=k, pad_token_id=tok.pad_token_id, logits_processor=LogitsProcessorList([ent]))
                rec["samples"] = decode(s, n_in, ent)
        res.append(rec)
    return res


class Order:
    """rows shuffled per epoch (seeded), consumed ACCUM at a time; an epoch's last step may hold fewer rows (as z3q.cmd_train)"""

    def __init__(self, n, seed_tag, accum=ACCUM):
        self.n, self.rnd, self.accum, self.queue = n, random.Random(seed_tag), accum, []

    def next(self):
        if not self.queue:
            perm = list(range(self.n))
            self.rnd.shuffle(perm)
            self.queue = [perm[i:i + self.accum] for i in range(0, self.n, self.accum)][::-1]
        return self.queue.pop()


def plan_steps(lengths, seed_tag, target_tokens, accum=ACCUM, max_steps=100_000):
    o, total = Order(len(lengths), seed_tag, accum), 0
    for step in range(1, max_steps + 1):
        total += sum(lengths[i] for i in o.next())
        if total >= target_tokens:
            return step, total
    raise ValueError("token target not reached")


def train(adapter_in, rows, steps, seed_tag, out_dir, lr=LR, device="cuda", log=print):
    """continue the LoRA adapter adapter_in on rows [(prompt, target)] for `steps` steps; saves out_dir/adapter"""
    import torch  # noqa: PLC0415
    torch.manual_seed(int(hashlib.sha256(seed_tag.encode()).hexdigest()[:8], 16))
    tok, model = load(adapter_in, device, trainable=True)
    model.config.use_cache = False
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    model.enable_input_require_grads()
    enc = [encode(tok, p, t) for p, t in rows]
    order = Order(len(enc), seed_tag)
    warm = max(1, int(0.05 * steps))
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=lr, weight_decay=0.0)
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: (s + 1) / warm if s < warm else 0.5 * (1 + math.cos(math.pi * (s - warm) / max(1, steps - warm))))
    model.train()
    t0, ntok, losses = time.time(), 0, []
    for step in range(steps):
        idxs = order.next()
        for i in idxs:
            f, p = enc[i]
            ids = torch.tensor([f], device=device)
            lab = torch.full((1, len(f)), -100, device=device)
            lab[0, p:] = ids[0, p:]
            loss = model(input_ids=ids, attention_mask=torch.ones_like(ids), labels=lab).loss / len(idxs)
            loss.backward()
            ntok += len(f)
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        opt.step()
        sched.step()
        opt.zero_grad()
        if step % 50 == 0 or step + 1 == steps:
            losses.append((step, round(loss.item() * len(idxs), 5)))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(out / "adapter")
    secs = time.time() - t0
    log(f"trained {out.name}: {steps} steps, {len(rows)} rows, {ntok} tokens, {secs:.0f} s, last loss {losses[-1][1]}")
    return {"steps": steps, "rows": len(rows), "trained_tokens": ntok, "lr": lr, "seconds": round(secs, 1), "losses": losses,
            "seed_tag": seed_tag}


def token_lengths(rows):
    """encoded lengths of rows [(prompt, target)], with the pinned tokenizer only (no model): for plan_steps"""
    from transformers import AutoTokenizer  # noqa: PLC0415
    tok = AutoTokenizer.from_pretrained(BASE, revision=REV)
    return [len(encode(tok, p, t)[0]) for p, t in rows]
