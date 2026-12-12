"""Z1 lever B reader (PLAN_Z1_reask.md): qread_read.py with one change. An item may carry "prefix", the start of the answer
(relation("Subject", "), which is put after the chat template's generation prompt; the model writes only the rest, and generation
stops at the end of that first line (a stop sequence, not a token cap). raw = prefix + the generated text. Without "prefix" the
item is read exactly as by qread_read.py. Otherwise as qread_read.py: reads items with Qwen3-0.6B + adapter. GPU. Greedy, thinking off, float32, no token cap (bounded only by the model's context size); the only stop besides
EOS is the loop detector of q1_read_v2.py. A rerun skips what is there.
usage: reask_read.py ITEMS.json OUT.jsonl ADAPTER_DIR"""
import json
import sys
import time

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, StoppingCriteria, StoppingCriteriaList

from qread_rows import SYSTEM, prompt

ITEMS, OUT, ADAPTER = sys.argv[1:4]
MODEL = "Qwen/Qwen3-0.6B"
DEV = "cuda" if torch.cuda.is_available() else "cpu"
tok = AutoTokenizer.from_pretrained(MODEL)
model = AutoModelForCausalLM.from_pretrained(MODEL, torch_dtype=torch.float32).to(DEV)
if ADAPTER != "none":
    from peft import PeftModel
    model = PeftModel.from_pretrained(model, ADAPTER)
model.eval()


class LineLoop(StoppingCriteria):
    """q1_read_v2.py's: a complete line for the third time, or a block of 8 to 2000 characters three times in a row"""
    def __init__(self, start):
        self.start, self.hit = start, False

    def __call__(self, input_ids, scores, **kw):
        n = input_ids.shape[1] - self.start
        if n == 0 or n % 16:
            return False
        text = tok.decode(input_ids[0, self.start:], skip_special_tokens=True)
        tail, c = text[-6000:], {}
        self.hit = any(tail[-k:] == tail[-2 * k:-k] == tail[-3 * k:-2 * k] for k in range(8, min(2000, len(tail) // 3) + 1))
        for x in (y.strip() for y in text.split("\n")[:-1]):
            if x:
                c[x] = c.get(x, 0) + 1
                self.hit |= c[x] >= 3
        return self.hit


class FirstLine(StoppingCriteria):
    """stop once the generated text holds a newline (the prefixed fact's line is complete)"""
    def __init__(self, start):
        self.start = start

    def __call__(self, input_ids, scores, **kw):
        return "\n" in tok.decode(input_ids[0, self.start:], skip_special_tokens=True)


done = set()
try:
    done = {json.loads(x)["id"] for x in open(OUT)}
except FileNotFoundError:
    pass
with open(OUT, "a") as f:
    for it in json.load(open(ITEMS)):
        if it["id"] in done:
            continue
        msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt(it["question"], it["paras"])}]
        pre = it.get("prefix", "")
        ids = tok(tok.apply_chat_template(msgs, add_generation_prompt=True, enable_thinking=False, tokenize=False) + pre, return_tensors="pt", add_special_tokens=False).to(DEV)
        n, loop, t0 = ids["input_ids"].shape[1], None, time.perf_counter()
        loop = LineLoop(n)
        stops = [loop, FirstLine(n)] if pre else [loop]
        with torch.no_grad():
            out = model.generate(**ids, max_length=model.config.max_position_embeddings, do_sample=False, eos_token_id=tok.eos_token_id, stopping_criteria=StoppingCriteriaList(stops))
        new = out[0, n:]
        gen = tok.decode(new, skip_special_tokens=True)
        f.write(json.dumps({"id": it["id"], "raw": (pre + gen.split("\n")[0]).strip() if pre else gen.strip(), "prefix": pre, "prompt_tokens": n, "answer_tokens": len(new), "seconds": round(time.perf_counter() - t0, 3),
                            "stopped_repetition": loop.hit}, ensure_ascii=False) + "\n")
        f.flush()
