"""PREREG_CT_EI_DRAFT P3 stage B (generation only; verification runs later on the CPU host with ei_p3_score.py):
Qwen3-0.6B + the CT-S2 GR adapter of one seed. Per question, one greedy program (as s2.py cmd_eval: same render, budget 384 =
audit.json's GR budget, do_sample=False) and K samples at T = 1.0 with top_k and top_p switched off (top_k=0, top_p=1.0), so the
draw is from the full distribution, as in the RLVR pilot (TRL GRPOConfig temperature=1.0, top_p=1.0).
Per generated token the entropy (nats) of that full distribution is recorded by a logits processor; with T = 1 and no top-k/p
the processor sees the distribution that is sampled. The mean over a program's tokens (up to and including its end token) is
written per sample. Nothing is scored here. Output: one JSON line per question, written as soon as it exists.
usage: ei_p3b_qwen.py --items p3b_questions.jsonl --adapter DIR --seed 0 --out p3b_s0.jsonl [--k 8] [--temperature 1.0]"""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "symbolic_regression" / "z3"))
sys.path.insert(0, str(HERE))
import ct_rlvr as R  # noqa: E402

BUDGET = 384  # Z12 L1 audit.json GR budget (2 x the longest gold target), as ct_rlvr_train.BUDGET


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--items", required=True); ap.add_argument("--adapter", required=True)
    ap.add_argument("--seed", type=int, required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--k", type=int, default=8); ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    ad = Path(a.adapter) / "adapter_model.safetensors"
    sha = hashlib.sha256(ad.read_bytes()).hexdigest()
    if sha != R.START_ADAPTER_SHA[a.seed]:
        raise SystemExit(f"adapter sha {sha} != pinned {R.START_ADAPTER_SHA[a.seed]}")

    import torch  # noqa: PLC0415
    from transformers import LogitsProcessor, LogitsProcessorList  # noqa: PLC0415

    import z3q  # noqa: PLC0415
    tok, model = z3q.tok_and_model(a.adapter)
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
            e = None
            if ent is not None and ent.steps:
                e = round(float(torch.stack([s[i] for s in ent.steps[:n]]).mean()), 6)
            out.append({"text": tok.decode(row, skip_special_tokens=True).strip(), "budget_hit": stop is None, "entropy": e})
        return out

    items = [json.loads(line) for line in open(a.items, encoding="utf-8")]
    if a.limit:
        items = items[:a.limit]
    t0 = time.time()
    with open(a.out, "w", encoding="utf-8") as fo:
        for n, it in enumerate(items):
            x = tok([z3q.render(tok, it["problem"])], return_tensors="pt", add_special_tokens=False).to("cuda")
            n_in = x["input_ids"].shape[1]
            with torch.no_grad():
                g = model.generate(**x, max_new_tokens=BUDGET, do_sample=False, pad_token_id=tok.pad_token_id)
                torch.manual_seed(int(hashlib.sha256(f"ct-ei:p3b:{a.seed}:{it['id']}".encode()).hexdigest()[:8], 16))
                ent = Entropy()
                s = model.generate(**x, max_new_tokens=BUDGET, do_sample=True, temperature=a.temperature, top_k=0, top_p=1.0,
                                   num_return_sequences=a.k, pad_token_id=tok.pad_token_id,
                                   logits_processor=LogitsProcessorList([ent]))
            rec = {"id": it["id"], "band": it.get("band"), "depth": it["depth"], "seed": a.seed,
                   "greedy": decode(g, n_in)[0], "samples": decode(s, n_in, ent)}
            fo.write(json.dumps(rec) + "\n")
            fo.flush()
            if n % 20 == 0:
                print(f"{n + 1}/{len(items)} {time.time() - t0:.0f}s", flush=True)
    meta = {"items": len(items), "k": a.k, "temperature": a.temperature, "budget": BUDGET, "adapter_sha256": sha,
            "seconds": round(time.time() - t0, 1), "env": z3q.env_info()}
    Path(a.out + ".meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
