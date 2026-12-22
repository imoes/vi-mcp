"""PREREG_CT_Z12_RLVR (draft) §8: generation throughput for the pass@k evaluation (n samples per item), measured before n is fixed.
Not an evaluation: nothing is scored, and only TRAINING prompts are used (draw_prompts over train_items.jsonl), never a test file.
Sampling as in §6: T 0.6, top-p 0.95, thinking off, at most BUDGET new tokens; a sample that reaches the cap without an end token is
counted as truncated (never cut silently). For each generation batch B, one prompt is sampled B times (num_return_sequences = B, so no
padding effects), REPS prompts per B. Writes genbench.json: seconds, samples/s, new tokens/s, truncated, peak memory per B.
usage: ct_rlvr_genbench.py --adapter A --data D --out O [--batches 16,64,128] [--reps 3]"""
import argparse
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ct_rlvr as R  # noqa: E402
from ct_rlvr_train import BASE, BUDGET, REV_FILE, sha256  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--adapter", required=True); ap.add_argument("--data", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--batches", default="16,64,128"); ap.add_argument("--reps", type=int, default=3)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    import torch  # noqa: PLC0415
    from peft import PeftModel  # noqa: PLC0415
    from transformers import AutoModelForCausalLM, AutoTokenizer  # noqa: PLC0415
    rev = next(line.split('"')[1] for line in REV_FILE.read_text().splitlines() if line.startswith("REV ="))
    tok = AutoTokenizer.from_pretrained(BASE, revision=rev)
    model = AutoModelForCausalLM.from_pretrained(BASE, revision=rev, dtype=torch.float32).cuda()
    model = PeftModel.from_pretrained(model, a.adapter).eval()
    eos = {i for i in (tok.eos_token_id, tok.convert_tokens_to_ids("<|im_end|>")) if i is not None}
    items = [json.loads(x) for x in open(Path(a.data) / "train_items.jsonl", encoding="utf-8")]
    drawn = R.draw_prompts(items, 200)
    res = {"adapter_sha256": sha256(Path(a.adapter) / "adapter_model.safetensors"), "budget": BUDGET, "T": 0.6, "top_p": 0.95,
           "gpu": torch.cuda.get_device_name(0), "torch": torch.__version__, "batches": []}
    k = 0
    for B in [int(x) for x in a.batches.split(",")]:
        torch.cuda.reset_peak_memory_stats()
        secs = toks = trunc = 0
        for _ in range(a.reps):
            it = drawn[k]; k += 1
            text = tok.apply_chat_template([{"role": "user", "content": it["problem"]}], tokenize=False, add_generation_prompt=True,
                                           enable_thinking=False)
            enc = tok(text, return_tensors="pt").to("cuda")
            torch.cuda.synchronize(); t0 = time.time()
            with torch.no_grad():
                gen = model.generate(**enc, do_sample=True, temperature=0.6, top_p=0.95, max_new_tokens=BUDGET,
                                     num_return_sequences=B, pad_token_id=tok.eos_token_id)
            torch.cuda.synchronize(); secs += time.time() - t0
            new = gen[:, enc["input_ids"].shape[1]:].tolist()
            for row in new:
                ends = [j for j, t in enumerate(row) if t in eos]
                toks += (ends[0] + 1) if ends else len(row)
                trunc += not ends
        n = B * a.reps
        res["batches"].append({"B": B, "samples": n, "seconds": round(secs, 2), "samples_per_s": round(n / secs, 2),
                               "new_tokens_per_s": round(toks / secs, 1), "mean_new_tokens": round(toks / n, 1), "truncated": trunc,
                               "peak_mem_gb": round(torch.cuda.max_memory_allocated() / 2**30, 2)})
        (out / "genbench.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res))


if __name__ == "__main__":
    main()
