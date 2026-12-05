"""Kit 38 answers: phil_answers_file.py (kit 37, sha256 822e19ed...) plus a forced assistant prefix.
usage: python phil_answers_k38.py ADAPTER EVAL OUT        (run.json next to it names the base model)

An item without `force_prefix` / `force_own_from` is answered exactly as in kit 37: greedy, thinking off, the same messages, a
new-token budget of 4096 against endless loops (an answer reaching it is marked "budget", never cut silently).

An item with `force_prefix` gets the chat template's generation prompt, then the prefix as the start of the assistant turn, and the
model continues greedily from there. `tuned` = prefix + continuation; `forced_prefix` and `continuation` are stored apart.

An item with `force_own_from` (identity calibration, CALF) takes as its prefix the same adapter's own unforced answer to the named
item, from its start up to the end of its "Statements:" line. If that answer has no "Statements:" line, no prefix exists: the item
is written with tuned_finish "no_own_block" and counts as an identity failure. Items are answered in file order, and every CAL
item comes before its CALF item. Resumable: answers already in OUT are skipped and reused as sources for force_own_from.
DEVICE=cpu in the environment runs on the CPU (for tests only; the prereg's gate is the GPU run)."""
import json
import os
import sys
import time

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

BUDGET = 4096
DEVICE = os.environ.get("DEVICE", "cuda")


def own_block(answer):
    """the answer from its start to the end of its Statements line, or None"""
    k = answer.find("Statements:")
    if k < 0:
        return None
    end = answer.find("\n", k)
    return answer if end < 0 else answer[:end]


def main():
    adapter, eval_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
    base = json.load(open("run.json"))["base_model"]
    tok = AutoTokenizer.from_pretrained(base)
    model = AutoModelForCausalLM.from_pretrained(base, dtype=torch.float32).to(DEVICE)
    model = PeftModel.from_pretrained(model, adapter).eval()
    items = [json.loads(l) for l in open(eval_path) if l.strip()]
    done = {}
    if os.path.exists(out_path):
        for l in open(out_path):
            if l.strip():
                r = json.loads(l)
                done[r["id"]] = r

    def generate(messages, pre):
        text = tok.apply_chat_template(messages, add_generation_prompt=True, enable_thinking=False, tokenize=False) + pre
        ids = tok(text, return_tensors="pt", add_special_tokens=False).to(DEVICE)
        with torch.no_grad():
            out = model.generate(**ids, do_sample=False, max_new_tokens=BUDGET, eos_token_id=tok.eos_token_id,
                                 pad_token_id=tok.pad_token_id or tok.eos_token_id)
        new = out[0, ids["input_ids"].shape[1]:].tolist()
        return tok.decode(new, skip_special_tokens=True), "stop" if new and new[-1] == tok.eos_token_id else "budget"

    f, t0 = open(out_path, "a"), time.time()
    for i, it in enumerate(items):
        if it["id"] in done:
            continue
        rec = {"id": it["id"], "set": it["set"], "forced_prefix": None, "continuation": None}
        pre = it.get("force_prefix")
        if it.get("force_own_from"):
            src = done.get(it["force_own_from"])
            pre = own_block(src["tuned"]) if src else None
            if pre is None:
                rec.update({"tuned": "", "tuned_finish": "no_own_block"})
        if "tuned_finish" not in rec:
            if pre is None:
                text, fin = generate(it["messages"], "")
                rec.update({"tuned": text.strip(), "tuned_finish": fin})
            else:
                cont, fin = generate(it["messages"], pre)
                rec.update({"tuned": pre + cont, "tuned_finish": fin, "forced_prefix": pre, "continuation": cont})
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        f.flush()
        done[it["id"]] = rec
        print(f"{i + 1}/{len(items)} {round(time.time() - t0)} s", flush=True)
    print("done", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
