"""Kit 40 answers (PREREG_kit40): the kit 37/38 answer (greedy, thinking off, the same messages, a 4,096-new-token budget against
endless loops, an answer reaching it marked "budget", never cut silently), with per-item cost logging and a reader-only mode.

usage: python phil_answers_k40.py MODE ADAPTER EVAL OUT        (run.json next to it names the base model)
  MODE full    the whole answer, as kit 37/38
  MODE reader  generation stops at the end of the answer's "Statements:" line (the reader block); the seed solver derives the
               verdict afterwards, on the scoring side

Both modes run the same per-step block detector (BlockEnd), so their per-step overhead is the same. In full mode it only records
the step at which the reader block ended; in reader mode it stops generation there.

Each output row: id, set, mode, tuned, tuned_finish, and the costs:
  prompt_tokens, new_tokens       token counts (new_tokens includes the end-of-sequence token if one was generated)
  block_tokens                    new tokens up to and including the end of the Statements line; None if the line never ended
  gpu_wall_s                      wall time of generate(), between two torch.cuda.synchronize() calls (perf_counter)
  block_wall_s                    full mode: wall time from the start of generate() to the step the block ended (the block
                                  detector's clock, without a final synchronize); reader mode: equal to gpu_wall_s or None
  peak_mem_bytes                  torch.cuda.max_memory_allocated() after reset_peak_memory_stats() before the item
  utc_start, utc_end              clock times of the item
tuned_finish: full mode "stop" | "budget"; reader mode "block_end" | "stop" (end of sequence before the block ended) | "budget".
Items are answered in file order. Resumable: answers already in OUT are skipped. Rows are written with "\\n" line ends.
DEVICE=cpu in the environment runs on the CPU (tests only; costs are then not GPU costs)."""
import datetime as dt
import json
import os
import sys
import time

BUDGET = 4096
DEVICE = os.environ.get("DEVICE", "cuda")
MARK = "Statements:"


def block_end(text):
    """True when the text contains the Statements line and the line has ended"""
    k = text.find(MARK)
    return k >= 0 and text.find("\n", k) >= 0


def reader_block(text):
    """the text from its start to the end of its Statements line (newline included), or None"""
    k = text.find(MARK)
    if k < 0:
        return None
    e = text.find("\n", k)
    return None if e < 0 else text[:e + 1]


class BlockEnd:
    """Per-step detector over the generated tokens. decode(list_of_ids) -> str. stop=True ends generation at the block end."""

    def __init__(self, decode, stop, clock=time.perf_counter):
        self.decode, self.stop, self.clock = decode, stop, clock
        self.step, self.hit_step, self.hit_time, self.t0 = 0, None, None, None

    def seen(self, ids):
        """ids: the generated token ids so far; returns True if generation should stop now"""
        self.step = len(ids)
        if self.hit_step is None and block_end(self.decode(ids)):
            self.hit_step, self.hit_time = self.step, self.clock()
        return self.stop and self.hit_step is not None


def utc():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def main():
    mode, adapter, eval_path, out_path = sys.argv[1:5]
    if mode not in ("full", "reader"):
        sys.exit("MODE must be full or reader")
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer, StoppingCriteria, StoppingCriteriaList

    cuda = DEVICE == "cuda"
    base = json.load(open("run.json"))["base_model"]
    tok = AutoTokenizer.from_pretrained(base)
    model = AutoModelForCausalLM.from_pretrained(base, dtype=torch.float32).to(DEVICE)
    model = PeftModel.from_pretrained(model, adapter).eval()
    items = [json.loads(l) for l in open(eval_path, encoding="utf-8") if l.strip()]
    done = set()
    if os.path.exists(out_path):
        done = {json.loads(l)["id"] for l in open(out_path, encoding="utf-8") if l.strip()}

    class Crit(StoppingCriteria):
        def __init__(self, det, n_prompt):
            self.det, self.n_prompt = det, n_prompt

        def __call__(self, input_ids, scores, **kw):
            flag = self.det.seen(input_ids[0, self.n_prompt:].tolist())
            return torch.full((input_ids.shape[0],), flag, dtype=torch.bool, device=input_ids.device)

    def sync():
        if cuda:
            torch.cuda.synchronize()

    f, t0 = open(out_path, "a", encoding="utf-8", newline="\n"), time.time()
    for i, it in enumerate(items):
        if it["id"] in done:
            continue
        text = tok.apply_chat_template(it["messages"], add_generation_prompt=True, enable_thinking=False, tokenize=False)
        ids = tok(text, return_tensors="pt", add_special_tokens=False).to(DEVICE)
        n_prompt = ids["input_ids"].shape[1]
        det = BlockEnd(lambda xs: tok.decode(xs, skip_special_tokens=True), mode == "reader")
        if cuda:
            torch.cuda.reset_peak_memory_stats()
        u0 = utc()
        sync()
        det.t0 = w0 = time.perf_counter()
        with torch.no_grad():
            out = model.generate(**ids, do_sample=False, max_new_tokens=BUDGET, eos_token_id=tok.eos_token_id,
                                 pad_token_id=tok.pad_token_id or tok.eos_token_id,
                                 stopping_criteria=StoppingCriteriaList([Crit(det, n_prompt)]))
        sync()
        wall = time.perf_counter() - w0
        new = out[0, n_prompt:].tolist()
        eos = bool(new) and new[-1] == tok.eos_token_id
        if mode == "full":
            fin = "stop" if eos else "budget"
        else:
            fin = "block_end" if det.hit_step is not None else "stop" if eos else "budget"
        rec = {"id": it["id"], "set": it["set"], "mode": mode, "tuned": tok.decode(new, skip_special_tokens=True).strip(),
               "tuned_finish": fin, "prompt_tokens": n_prompt, "new_tokens": len(new), "block_tokens": det.hit_step,
               "gpu_wall_s": wall,
               "block_wall_s": None if det.hit_time is None else (wall if mode == "reader" else det.hit_time - w0),
               "peak_mem_bytes": torch.cuda.max_memory_allocated() if cuda else None, "utc_start": u0, "utc_end": utc()}
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        f.flush()
        print(f"{i + 1}/{len(items)} {round(time.time() - t0)} s", flush=True)
    print("done", round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
