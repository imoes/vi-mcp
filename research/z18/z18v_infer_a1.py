"""Z18 stage 1, Amendment 1 inference (PREREG_Z18V.md §11), GPU host, the pinned image.

Changes against z18inv_infer.py / z18v_infer.py, and only these (the inference infrastructure):
  - BATCH 8 instead of 64.
  - Out-of-memory recovery OUTSIDE the except block (PyTorch FAQ, "My out of memory exception handler can't allocate memory"): the
    handler only sets a flag; then the inputs and outputs are deleted, gc.collect() and torch.cuda.empty_cache() run, and only then
    the batch is split in halves.
  - A counter in the stopping criterion records the sequence length reached; a batch-1 OOM row records `oom_total_len` (prompt +
    generated tokens at the failure) and `oom_generated`, and the seconds it took. No row is silently dropped.
  - Mode `lstar` (the preflight, §11): a synthetic prompt with no item data; EOS and every newline token are forbidden, so batch-1
    generation runs until it fails or reaches the context length. It writes the total length reached.
Everything else is as frozen: greedy, thinking off, bf16, no max_new_tokens (max_length = the model's context length), stop at EOS or
at the first token containing a newline. A batch-1 OOM row keeps `end: runaway` (so the frozen scorers count it as wrong) and adds
`oom: true` with the lengths; whether it is a genuine runaway or an infrastructure failure is decided by z18v_gate_a1.py against L*.

usage:
  z18v_infer_a1.py vocab  BASE ADAPTER OUT.jsonl V_ITEMS.jsonl [...]   V writes one inventory line per testable item (key = item id)
  z18v_infer_a1.py inv    BASE ADAPTER OUT.jsonl W_ITEMS.jsonl [...]   the B reader with the written inventory
  z18v_infer_a1.py lstar  BASE ADAPTER OUT.json  REPEATS               the preflight: L* (total length at a batch-1 OOM)
"""
import gc as pygc
import hashlib
import importlib.metadata
import json
import os
import platform
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18v_infer as VI0      # noqa: E402  (the frozen work lists; z18v_infer imports z18inv_infer without torch)

BATCH = 8
MODES = ("vocab", "inv", "lstar")
LSTAR_PROMPT = "Count upward from one, writing the numbers as words separated by single spaces, and never stop."


def work_list(mode, item_files):
    return VI0.work_list(mode, item_files)


def progress_line(iso, name, done, total, oom_batches, oom_rows):
    """One progress line per finished top-level batch, appended to the slot log (env Z18V_PROGRESS_LOG): counts only."""
    return f"{iso} progress {name} rows {done}/{total} oom_batches {oom_batches} oom_rows {oom_rows}"


def split_halves(batch):
    """The OOM split, CPU only and tested: halves, first half the larger when odd."""
    half = (len(batch) + 1) // 2
    return batch[:half], batch[half:]


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) < 5 or argv[0] not in MODES:
        raise SystemExit(__doc__)
    mode, base, adapter, out = argv[0], argv[1], Path(argv[2]), Path(argv[3])
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer, LogitsProcessor, LogitsProcessorList, StoppingCriteria, \
        StoppingCriteriaList

    tok = AutoTokenizer.from_pretrained(base)
    tok.padding_side = "left"
    model = AutoModelForCausalLM.from_pretrained(base, dtype=torch.bfloat16).to("cuda")
    model = PeftModel.from_pretrained(model, str(adapter))
    model.eval()
    context = model.config.max_position_embeddings
    gcfg = model.generation_config
    gcfg.max_new_tokens = None
    gcfg.max_length = context
    gcfg.do_sample = False
    gcfg.temperature = None
    gcfg.top_p = None
    gcfg.top_k = None
    eos = gcfg.eos_token_id if isinstance(gcfg.eos_token_id, list) else [gcfg.eos_token_id]
    eos = sorted({e for e in eos if e is not None} | {tok.eos_token_id})
    newline = sorted(i for i in range(len(tok)) if "\n" in tok.decode([i]))
    newline_t = torch.tensor(newline, device="cuda")
    eos_set, newline_set = set(eos), set(newline)
    reached = {"len": 0}

    class StopAtLine(StoppingCriteria):
        def __call__(self, input_ids, scores, **kwargs):
            reached["len"] = int(input_ids.shape[1])
            return torch.isin(input_ids[:, -1], newline_t)

    class Count(StoppingCriteria):
        def __call__(self, input_ids, scores, **kwargs):
            reached["len"] = int(input_ids.shape[1])
            return torch.zeros(input_ids.shape[0], dtype=torch.bool, device=input_ids.device)

    class Forbid(LogitsProcessor):
        def __init__(self, ids):
            self.ids = torch.tensor(sorted(set(ids)), device="cuda")

        def __call__(self, input_ids, scores):
            scores[:, self.ids] = -float("inf")
            return scores

    def render(text):
        return tok.apply_chat_template([{"role": "user", "content": text}], add_generation_prompt=True, enable_thinking=False,
                                       tokenize=False)

    adapter_file = adapter / "adapter_model.safetensors"
    meta = {"mode": mode, "base": base, "base_revision": getattr(model.config, "_commit_hash", None), "adapter": str(adapter),
            "adapter_sha256": hashlib.sha256(adapter_file.read_bytes()).hexdigest() if adapter_file.exists() else None,
            "context_length": context, "max_length": gcfg.max_length, "max_new_tokens": gcfg.max_new_tokens,
            "do_sample": gcfg.do_sample, "eos": eos, "newline_tokens": len(newline), "dtype": "bfloat16", "batch": BATCH,
            "platform": platform.platform(), "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "versions": {p: importlib.metadata.version(p) for p in ("torch", "transformers", "peft")}}

    if mode == "lstar":
        repeats = int(argv[4])
        enc_text = render(LSTAR_PROMPT)
        results = []
        for r in range(repeats):
            enc = tok([enc_text], return_tensors="pt", add_special_tokens=False).to("cuda")
            n = int(enc["input_ids"].shape[1])
            reached["len"] = n
            t0 = time.time()
            failed = False
            res = None
            try:
                with torch.no_grad():
                    res = model.generate(**enc, generation_config=gcfg, pad_token_id=tok.pad_token_id,
                                         logits_processor=LogitsProcessorList([Forbid(eos + newline)]),
                                         stopping_criteria=StoppingCriteriaList([Count()]))
            except torch.cuda.OutOfMemoryError:
                failed = True
            total = reached["len"] if failed else int(res.shape[1])
            del enc, res
            pygc.collect()
            torch.cuda.empty_cache()
            results.append({"repeat": r + 1, "prompt_len": n, "total_len": total, "oom": failed,
                            "seconds": round(time.time() - t0, 1)})
            print(json.dumps(results[-1]), flush=True)
        meta["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        out.write_text(json.dumps({"meta": meta, "runs": results}, indent=2) + "\n", encoding="utf-8")
        return 0

    items = argv[4:]
    work = work_list(mode, items)
    done = set()
    if out.exists():
        done = {json.loads(x)["key"] for x in out.read_text(encoding="utf-8").splitlines() if x.strip()}
    meta.update({"work": len(work), "already_done": len(done), "items": [str(p) for p in items]})
    meta_path = out.with_name(out.name + ".meta.json")
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")

    def finish(key, new_ids):
        cut, end = None, "runaway"
        for j, t in enumerate(new_ids):
            if t in eos_set:
                cut, end = j, "eos"
                break
            if t in newline_set:
                cut, end = j + 1, "newline"
                break
        text = tok.decode(new_ids[:cut] if cut is not None else new_ids, skip_special_tokens=True)
        if end == "newline":
            text = text.split("\n", 1)[0]
        return {"key": key, "raw": text.strip() if end != "runaway" else text, "end": end, "new_tokens": len(new_ids),
                "oom": False}

    oom_batches = {"n": 0}

    def run(batch):
        enc = tok([render(p) for _, p in batch], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
        n = int(enc["input_ids"].shape[1])
        reached["len"] = n
        t0 = time.time()
        failed = False
        res = None
        try:
            with torch.no_grad():
                res = model.generate(**enc, generation_config=gcfg, eos_token_id=eos, pad_token_id=tok.pad_token_id,
                                     stopping_criteria=StoppingCriteriaList([StopAtLine()]))
        except torch.cuda.OutOfMemoryError:
            failed = True                       # nothing else here: recovery runs outside the except block
        if not failed:
            rows = [finish(key, res[i, n:].tolist()) for i, (key, _) in enumerate(batch)]
            del enc, res
            return rows
        total = reached["len"]
        del enc, res
        pygc.collect()
        torch.cuda.empty_cache()
        secs = round(time.time() - t0, 1)
        oom_batches["n"] += 1
        print(json.dumps({"oom_batch": len(batch), "total_len": total, "seconds": secs}), flush=True)
        if len(batch) == 1:
            # batch 1: no padding, so n is the prompt length
            return [{"key": batch[0][0], "raw": "", "end": "runaway", "new_tokens": max(0, total - n), "oom": True,
                     "oom_prompt_len": n, "oom_total_len": total, "oom_generated": max(0, total - n), "oom_seconds": secs}]
        a, b = split_halves(batch)
        return run(a) + run(b)

    todo = [w for w in work if w[0] not in done]
    todo.sort(key=lambda w: len(w[1]))
    progress_log = os.environ.get("Z18V_PROGRESS_LOG")
    n_done, oom_rows = len(done), 0
    with open(out, "a", encoding="utf-8") as f:
        for k in range(0, len(todo), BATCH):
            rows = run(todo[k:k + BATCH])
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()
            n_done += len(rows)
            oom_rows += sum(1 for r in rows if r["oom"])
            if progress_log:
                with open(progress_log, "a", encoding="utf-8") as p:
                    p.write(progress_line(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), out.name, n_done, len(work),
                                          oom_batches["n"], oom_rows) + "\n")
    meta["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
