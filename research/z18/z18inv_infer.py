"""Z18 step B inference (PREREG_Z18INV.md §3, §7), GPU host: native venv (3060, Windows) or the pinned image (3070, Linux).

usage:
  z18inv_infer.py inv     BASE ADAPTER OUT ITEMS...   one FOL line per item sentence and statement, prompt with the item's own inventory
  z18inv_infer.py invshuf BASE ADAPTER OUT ITEMS...   the same with the shuffled inventory (inv_shuf)
  z18inv_infer.py reader  BASE ADAPTER OUT ITEMS...   the Z18 plain prompt, one line per unique sentence (arm C-c)
ITEMS are items_inv_<bench>.jsonl (z18inv_data.py; no gold label) or, for reader, items_cc.jsonl. Only testable items are read.

Generation is that of z18_infer.py (Z18, frozen): greedy, thinking off, bf16, no max_new_tokens, max_length = the context length,
stop at EOS or at the first token containing a newline; an output without either is 'runaway'; an out-of-memory error at batch 1
is 'runaway' with flag oom. Keys: inv/invshuf "<item id>#<index>" (index over sentences + [statement]); reader: the sentence.
A rerun skips keys already written. OUT.meta.json records versions, host platform, adapter hash and the settings.
All files are read and written as UTF-8 and paths go through pathlib, so the same file runs on Windows and Linux.
"""
import hashlib
import importlib.metadata
import json
import platform
import sys
import time
from pathlib import Path

PROMPT_READER = "Write this sentence as one first-order logic formula.\nSentence: {}"   # = z18_data.R_PROMPT
PROMPT_INV = ("Use only these predicates and constants.\n{}\nWrite this sentence as one first-order logic formula.\n"
              "Sentence: {}")                                                           # = z18inv_data.INV_PROMPT
BATCH = 64            # Z18 reader batch
MODES = ("inv", "invshuf", "reader")


def read_jsonl(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


def work_list(mode, item_files):
    """-> [(key, prompt)] in file order. CPU only, tested without torch."""
    work, seen = [], set()
    for path in item_files:
        for it in read_jsonl(path):
            lines = it["sentences"] + [it["statement"]]
            if mode == "reader":
                for s in lines:
                    if s not in seen:
                        seen.add(s)
                        work.append((s, PROMPT_READER.format(s)))
                continue
            if not it.get("testable"):
                continue
            inv = it["inv"] if mode == "inv" else it["inv_shuf"]
            for i, s in enumerate(lines):
                work.append((f"{it['id']}#{i}", PROMPT_INV.format(inv, s)))
    keys = [k for k, _ in work]
    if len(keys) != len(set(keys)):
        raise SystemExit("duplicate keys in the work list")
    return work


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) < 5 or argv[0] not in MODES:
        raise SystemExit(__doc__)
    mode, base, adapter, out, items = argv[0], argv[1], Path(argv[2]), Path(argv[3]), argv[4:]
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer, StoppingCriteria, StoppingCriteriaList

    tok = AutoTokenizer.from_pretrained(base)
    tok.padding_side = "left"
    model = AutoModelForCausalLM.from_pretrained(base, dtype=torch.bfloat16).to("cuda")
    model = PeftModel.from_pretrained(model, str(adapter))
    model.eval()
    context = model.config.max_position_embeddings
    gc = model.generation_config
    gc.max_new_tokens = None
    gc.max_length = context
    gc.do_sample = False
    gc.temperature = None
    gc.top_p = None
    gc.top_k = None
    eos = gc.eos_token_id if isinstance(gc.eos_token_id, list) else [gc.eos_token_id]
    eos = sorted({e for e in eos if e is not None} | {tok.eos_token_id})
    newline = sorted(i for i in range(len(tok)) if "\n" in tok.decode([i]))
    newline_t = torch.tensor(newline, device="cuda")
    eos_set, newline_set = set(eos), set(newline)

    class StopAtLine(StoppingCriteria):
        def __call__(self, input_ids, scores, **kwargs):
            return torch.isin(input_ids[:, -1], newline_t)

    work = work_list(mode, items)
    done = set()
    if out.exists():
        done = {json.loads(x)["key"] for x in out.read_text(encoding="utf-8").splitlines() if x.strip()}
    adapter_file = adapter / "adapter_model.safetensors"
    meta_path = out.with_name(out.name + ".meta.json")
    meta = {"mode": mode, "base": base, "base_revision": getattr(model.config, "_commit_hash", None), "adapter": str(adapter),
            "adapter_sha256": hashlib.sha256(adapter_file.read_bytes()).hexdigest() if adapter_file.exists() else None,
            "context_length": context, "max_length": gc.max_length, "max_new_tokens": gc.max_new_tokens, "do_sample": gc.do_sample,
            "eos": eos, "newline_tokens": len(newline), "dtype": "bfloat16", "batch": BATCH, "work": len(work),
            "already_done": len(done), "items": [str(p) for p in items], "platform": platform.platform(),
            "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "versions": {p: importlib.metadata.version(p) for p in ("torch", "transformers", "peft")}}
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")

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
        return [finish(key, res[i, n:].tolist()) for i, (key, _) in enumerate(batch)]

    todo = [w for w in work if w[0] not in done]
    todo.sort(key=lambda w: len(w[1]))
    with open(out, "a", encoding="utf-8") as f:
        for k in range(0, len(todo), BATCH):
            for r in run(todo[k:k + BATCH]):
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()
    meta["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
