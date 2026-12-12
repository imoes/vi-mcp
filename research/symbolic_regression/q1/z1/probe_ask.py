"""Z1 ask probe, the reader (PREREG_Z1_ask.md §3): one fact asked at a time by a forced beginning, relation("Subject", "
The prompt is q1_read_v2.py's, byte for byte (system message, read prompt with all 34 relations, the reader's own shots); the answer starts with
the forced text and the model writes on, greedily, until the closing quote. No token cap: it ends at the quote, a line end, the end token, or
when the text repeats itself.
usage: probe_ask.py ITEMS.json OUT.jsonl --reader NAME --shots 0|2 [--adapter DIR] [--model Qwen/Qwen3-0.6B]"""
import argparse
import json
import math
import time

import torch
from d0_docs import PRED, SHOTS, SYSTEM
from transformers import AutoModelForCausalLM, AutoTokenizer, StoppingCriteria, StoppingCriteriaList

ap = argparse.ArgumentParser()
ap.add_argument("items"); ap.add_argument("out"); ap.add_argument("--reader", required=True); ap.add_argument("--shots", type=int, required=True)
ap.add_argument("--adapter", default=""); ap.add_argument("--model", default="Qwen/Qwen3-0.6B")
a = ap.parse_args()
DEV = "cuda" if torch.cuda.is_available() else "cpu"
tok = AutoTokenizer.from_pretrained(a.model)
model = AutoModelForCausalLM.from_pretrained(a.model, torch_dtype=torch.float32).to(DEV)
if a.adapter:
    from peft import PeftModel
    model = PeftModel.from_pretrained(model, a.adapter)
model.eval()
CTX = model.config.max_position_embeddings
RELS = ", ".join(PRED.values())


def read_prompt(text, title):
    return (f"Text:\n{text}\n\nWrite every fact the text states about \"{title}\" as lines "
            f"relation(\"Subject\", \"Object\"). using only these relations: {RELS}. Nothing else.")


class End(StoppingCriteria):
    def __init__(self, start):
        self.start, self.why = start, "end token"

    def __call__(self, ids, scores, **kw):
        t = tok.decode(ids[0, self.start:], skip_special_tokens=True)
        tail = t[-6000:]
        if '"' in t:
            self.why = "quote"
        elif "\n" in t:
            self.why = "line end"
        elif any(tail[-n:] == tail[-2 * n:-n] == tail[-3 * n:-2 * n] for n in range(8, min(2000, len(tail) // 3) + 1)):
            self.why = "repetition"
        else:
            return False
        return True


def ask(x, text):
    msgs = [{"role": "system", "content": SYSTEM}]
    for t_, x_, fx, _p in SHOTS[:a.shots]:
        msgs += [{"role": "user", "content": read_prompt(x_, t_)}, {"role": "assistant", "content": fx}]
    msgs.append({"role": "user", "content": read_prompt(text, x["title"])})
    prompt = tok.apply_chat_template(msgs, add_generation_prompt=True, enable_thinking=False, tokenize=False) + f'{PRED[x["rel"]]}("{x["subj"]}", "'
    ids = tok(prompt, return_tensors="pt", add_special_tokens=False).to(DEV)
    n = ids["input_ids"].shape[1]
    end = End(n)
    t0 = time.perf_counter()
    with torch.no_grad():
        out = model.generate(**ids, max_length=CTX, do_sample=False, eos_token_id=tok.eos_token_id, return_dict_in_generate=True, output_scores=True,
                             stopping_criteria=StoppingCriteriaList([end]))
    new = out.sequences[0, n:]
    lp = [torch.log_softmax(s[0].float(), -1)[t].item() for s, t in zip(out.scores, new)]
    txt = tok.decode(new, skip_special_tokens=True)
    body = lp[:-1] if end.why == "quote" and len(lp) > 1 else lp                # without the closing token
    # the gold value's own probability, forced (description only)
    g = tok(prompt + x["gold"], return_tensors="pt", add_special_tokens=False)["input_ids"].to(DEV)
    clean = g[0, :n].tolist() == ids["input_ids"][0].tolist()
    glp = None
    if clean:
        with torch.no_grad():
            L = torch.log_softmax(model(g).logits[0, n - 1:-1].float(), -1)
        glp = L.gather(1, g[0, n:, None]).mean().item()
    return {"value": txt.split('"')[0] if end.why == "quote" else txt, "ended": end.why, "tokens": len(new), "p_value": math.exp(sum(body) / len(body)), "p_first": math.exp(lp[0]),
            "p_gold": math.exp(glp) if glp is not None else None, "boundary_clean": clean, "prompt_tokens": n, "seconds": round(time.perf_counter() - t0, 3)}


with open(a.out, "w") as f:
    for x in json.load(open(a.items)):
        for kind, text in [("own", x["text"])] + ([("wrong paragraph", x["ctrl_text"])] if "ctrl_text" in x else []):
            f.write(json.dumps({"item": x["item"], "reader": a.reader, "text": kind} | ask(x, text), ensure_ascii=False) + "\n"); f.flush()
print("done", a.reader, DEV, torch.__version__)
