"""Z18 inference (PREREG_Z18.md §5, §8 step 4), GPU host, inside the container. Greedy, thinking off, bf16, no token cap.

usage:
  z18_infer.py reader BASE ADAPTER OUT ITEMS...   one FOL line per unique sentence and statement of all item files
  z18_infer.py label  BASE ADAPTER OUT ITEMS      one option letter per item (arm E)
BASE is a Hugging Face model id (offline cache), ADAPTER the trained LoRA directory.

Stopping (the coordinator's ruling): no max_new_tokens. Generation stops at EOS or at the first token that contains a newline, through
a stopping criterion. generation_config.max_length is set to the model's context length (max_position_embeddings), so no default
limit cuts an output. An output that reaches the context length without EOS or newline is the class 'runaway'; an out-of-memory error
at batch size 1 is also 'runaway' (flag oom). The text kept is everything before the first newline / EOS: the defined end of a line.
Output lines: {"key", "raw", "end": "eos"|"newline"|"runaway", "new_tokens", "oom"} with key = the sentence (reader) or item id
(label). A rerun skips keys already written. OUT.meta.json records versions, base revision, adapter hash and the generation settings.
"""
import hashlib
import importlib.metadata
import json
import sys
import time
from pathlib import Path

PROMPT_READER = "Write this sentence as one first-order logic formula.\nSentence: {}"   # = z18_data.R_PROMPT (checked by test_z18)
BATCH = {"reader": 64, "label": 8}   # inference batch sizes (training batch sizes are in z18_slot.sh)


def generation_settings(model):
    """Set and return the effective limits: max_length = context, max_new_tokens unset, greedy."""
    context = model.config.max_position_embeddings
    gc = model.generation_config
    gc.max_new_tokens = None
    gc.max_length = context
    gc.do_sample = False
    gc.temperature = None
    gc.top_p = None
    gc.top_k = None
    return context, gc


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    mode, base, adapter, out = argv[0], argv[1], argv[2], Path(argv[3])
    items = argv[4:]
    if mode not in BATCH or not items or (mode == "label" and len(items) != 1):
        raise SystemExit(__doc__)
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer, StoppingCriteria, StoppingCriteriaList

    tok = AutoTokenizer.from_pretrained(base)
    tok.padding_side = "left"
    model = AutoModelForCausalLM.from_pretrained(base, dtype=torch.bfloat16).to("cuda")
    model = PeftModel.from_pretrained(model, adapter)
    model.eval()
    context, gc = generation_settings(model)
    eos = gc.eos_token_id if isinstance(gc.eos_token_id, list) else [gc.eos_token_id]
    eos = sorted({e for e in eos if e is not None} | {tok.eos_token_id})
    newline = sorted(i for i in range(len(tok)) if "\n" in tok.decode([i]))
    newline_t = torch.tensor(newline, device="cuda")
    eos_set, newline_set = set(eos), set(newline)

    class StopAtLine(StoppingCriteria):
        def __call__(self, input_ids, scores, **kwargs):
            return torch.isin(input_ids[:, -1], newline_t)

    # the work list
    work = []
    if mode == "reader":
        seen = set()
        for path in items:
            for line in open(path, encoding="utf-8"):
                it = json.loads(line)
                for s in it["sentences"] + [it["statement"]]:
                    if s not in seen:
                        seen.add(s)
                        work.append((s, PROMPT_READER.format(s)))
    else:
        for line in open(items[0], encoding="utf-8"):
            it = json.loads(line)
            work.append((it["id"], it["e_user"]))
    done = set()
    if out.exists():
        done = {json.loads(x)["key"] for x in out.read_text(encoding="utf-8").splitlines() if x.strip()}
    adapter_file = Path(adapter) / "adapter_model.safetensors"
    meta = {"mode": mode, "base": base, "base_revision": getattr(model.config, "_commit_hash", None), "adapter": adapter,
            "adapter_sha256": hashlib.sha256(adapter_file.read_bytes()).hexdigest() if adapter_file.exists() else None,
            "context_length": context, "max_length": gc.max_length, "max_new_tokens": gc.max_new_tokens, "do_sample": gc.do_sample,
            "eos": eos, "newline_tokens": len(newline), "dtype": "bfloat16", "batch": BATCH[mode], "work": len(work),
            "already_done": len(done), "items": items, "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "versions": {p: importlib.metadata.version(p) for p in ("torch", "transformers", "peft")}}
    Path(str(out) + ".meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    def render(text):
        return tok.apply_chat_template([{"role": "user", "content": text}], add_generation_prompt=True, enable_thinking=False,
                                       tokenize=False)

    def finish(key, new_ids, oom=False):
        cut, end = None, "runaway"
        for j, t in enumerate(new_ids):
            if t in eos_set:
                cut, end = j, "eos"
                break
            if t in newline_set:
                cut, end = j + 1, "newline"
                break
        if oom:
            end = "runaway"
        text = tok.decode(new_ids[:cut] if cut is not None else new_ids, skip_special_tokens=True)
        if end == "newline":
            text = text.split("\n", 1)[0]
        return {"key": key, "raw": text.strip() if end != "runaway" else text, "end": end, "new_tokens": len(new_ids), "oom": oom}

    def run(batch):
        enc = tok([render(p) for _, p in batch], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
        n = enc["input_ids"].shape[1]
        try:
            with torch.no_grad():
                res = model.generate(**enc, generation_config=gc, eos_token_id=eos, pad_token_id=tok.pad_token_id,
                                     stopping_criteria=StoppingCriteriaList([StopAtLine()]))
        except torch.cuda.OutOfMemoryError:
            del enc
            torch.cuda.empty_cache()
            if len(batch) == 1:
                return [finish(batch[0][0], [], oom=True)]
            half = len(batch) // 2
            return run(batch[:half]) + run(batch[half:])
        rows = []
        for i, (key, _) in enumerate(batch):
            rows.append(finish(key, res[i, n:].tolist()))
        return rows

    todo = [w for w in work if w[0] not in done]
    todo.sort(key=lambda w: len(w[1]))
    with open(out, "a", encoding="utf-8") as f:
        for k in range(0, len(todo), BATCH[mode]):
            for r in run(todo[k:k + BATCH[mode]]):
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()
    meta["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    Path(str(out) + ".meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
