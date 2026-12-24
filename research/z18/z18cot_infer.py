"""Z18COT inference (PREREG_Z18COT.md §4, §5, §8), GPU host, the pinned Z18 image: Qwen3-1.7B as released, no adapter.

usage:
  z18cot_infer.py lstar BASE OUT.json REPEATS              the preflight: L* (total length at a batch-1 OOM), no item data
  z18cot_infer.py run   BASE DECODING OUT.jsonl ITEMS.jsonl one arm over one item file; DECODING = greedy | s1 | s2 | s3

Decoding (§4), set explicitly on a fresh GenerationConfig, never taken from the model's generation_config.json (whose defaults are
the thinking-mode sampling settings):
  greedy  do_sample=False (temperature, top_p, top_k, min_p unset)
  sN      do_sample=True, temperature 0.7, top_p 0.8, top_k 20, min_p 0.0 (the model card's non-thinking settings), seed N
No presence or repetition penalty. No max_new_tokens: max_length = the model's context length. Thinking off. bf16. Batch 8.
Generation stops at EOS only (the answer is multi-line JSON). A row without EOS is `end: runaway` and counts as wrong.
Out-of-memory recovery as in z18v_infer_a1.py: the handler only sets a flag; recovery (del, gc, empty_cache, split in halves) runs
outside the except block; a batch-1 OOM row is `end: runaway, oom: true` with its lengths. No row is silently dropped.
The effective generation config of the run is written to OUT.jsonl.meta.json.
"""
import gc as pygc
import importlib.metadata
import json
import os
import platform
import sys
import time
from pathlib import Path

BATCH = 8
SAMPLING = {"do_sample": True, "temperature": 0.7, "top_p": 0.8, "top_k": 20, "min_p": 0.0}
GREEDY = {"do_sample": False, "temperature": None, "top_p": None, "top_k": None, "min_p": None}
DECODINGS = ("greedy", "s1", "s2", "s3")
LSTAR_PROMPT = "Count upward from one, writing the numbers as words separated by single spaces, and never stop."


def decoding(name):
    """-> (generation settings, seed or None). CPU only and tested."""
    if name == "greedy":
        return dict(GREEDY), None
    if name in ("s1", "s2", "s3"):
        return dict(SAMPLING), int(name[1:])
    raise SystemExit(f"unknown decoding {name!r}; one of {DECODINGS}")


def split_halves(batch):
    half = (len(batch) + 1) // 2
    return batch[:half], batch[half:]


def order(work):
    """The fixed processing order: by prompt length, then by id as a string (stable, independent of the file order)."""
    return sorted(work, key=lambda w: (len(w[1][-1]["content"]), str(w[0])))


def end_of(new_ids, eos_set):
    """-> (cut index, end): the first EOS ends the answer; without one the row is a runaway."""
    for j, t in enumerate(new_ids):
        if t in eos_set:
            return j, "eos"
    return None, "runaway"


def progress_line(iso, name, done, total, oom_batches, oom_rows):
    return f"{iso} progress {name} rows {done}/{total} oom_batches {oom_batches} oom_rows {oom_rows}"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] not in ("lstar", "run") or (argv[0] == "lstar" and len(argv) != 4) or \
            (argv[0] == "run" and len(argv) != 5):
        raise SystemExit(__doc__)
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer, GenerationConfig, LogitsProcessor, LogitsProcessorList, \
        StoppingCriteria, StoppingCriteriaList, set_seed

    mode, base = argv[0], argv[1]
    tok = AutoTokenizer.from_pretrained(base)
    tok.padding_side = "left"
    model = AutoModelForCausalLM.from_pretrained(base, dtype=torch.bfloat16).to("cuda")
    model.eval()
    context = model.config.max_position_embeddings
    name = "greedy" if mode == "lstar" else argv[2]
    settings, seed = decoding(name)
    src = model.generation_config
    eos = src.eos_token_id if isinstance(src.eos_token_id, list) else [src.eos_token_id]
    eos = sorted({e for e in eos if e is not None} | {tok.eos_token_id})
    gcfg = GenerationConfig(max_length=context, max_new_tokens=None, eos_token_id=eos, pad_token_id=tok.pad_token_id,
                            bos_token_id=src.bos_token_id, **settings)
    eos_set = set(eos)
    reached = {"len": 0}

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

    def render(msgs):
        return tok.apply_chat_template(msgs, add_generation_prompt=True, enable_thinking=False, tokenize=False)

    meta = {"mode": mode, "decoding": name, "seed": seed, "base": base,
            "base_revision": getattr(model.config, "_commit_hash", None), "adapter": None, "context_length": context,
            "generation_config": gcfg.to_dict(), "model_generation_config_ignored": src.to_dict(), "eos": eos,
            "dtype": "bfloat16", "batch": BATCH, "platform": platform.platform(),
            "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "versions": {p: importlib.metadata.version(p) for p in ("torch", "transformers")}}

    if mode == "lstar":
        out, repeats = Path(argv[2]), int(argv[3])
        text = render([{"role": "user", "content": LSTAR_PROMPT}])
        results = []
        for r in range(repeats):
            enc = tok([text], return_tensors="pt", add_special_tokens=False).to("cuda")
            n = int(enc["input_ids"].shape[1])
            reached["len"] = n
            t0, failed, res = time.time(), False, None
            try:
                with torch.no_grad():
                    res = model.generate(**enc, generation_config=gcfg,
                                         logits_processor=LogitsProcessorList([Forbid(eos)]),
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

    out, items = Path(argv[3]), Path(argv[4])
    work = [(r["id"], r["messages"]) for r in (json.loads(x) for x in items.read_text(encoding="utf-8").splitlines() if x.strip())]
    done = set()
    if out.exists():
        done = {str(json.loads(x)["key"]) for x in out.read_text(encoding="utf-8").splitlines() if x.strip()}
    meta.update({"work": len(work), "already_done": len(done), "items": str(items),
                 "resumed": bool(done), "note": "a resumed sampled run continues with a fresh seed state; it is marked here"})
    meta_path = out.with_name(out.name + ".meta.json")
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    if seed is not None:
        set_seed(seed)

    def finish(key, new_ids):
        cut, end = end_of(new_ids, eos_set)
        text = tok.decode(new_ids[:cut] if cut is not None else new_ids, skip_special_tokens=True)
        return {"key": key, "raw": text, "end": end, "new_tokens": len(new_ids) if cut is None else cut, "oom": False}

    oom_batches = {"n": 0}

    def run(batch):
        enc = tok([render(m) for _, m in batch], return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
        n = int(enc["input_ids"].shape[1])
        reached["len"] = n
        t0, failed, res = time.time(), False, None
        try:
            with torch.no_grad():
                res = model.generate(**enc, generation_config=gcfg, stopping_criteria=StoppingCriteriaList([Count()]))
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
            return [{"key": batch[0][0], "raw": "", "end": "runaway", "new_tokens": max(0, total - n), "oom": True,
                     "oom_prompt_len": n, "oom_total_len": total, "oom_generated": max(0, total - n), "oom_seconds": secs}]
        a, b = split_halves(batch)
        return run(a) + run(b)

    todo = order([w for w in work if str(w[0]) not in done])
    progress_log = os.environ.get("Z18COT_PROGRESS_LOG")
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
