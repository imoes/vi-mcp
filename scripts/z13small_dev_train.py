#!/usr/bin/env python3
"""Z13 small: fine-tune the X arms of PREREG §4 (X1 mmarco-mMiniLMv2-L12-H384-v1, X2 mdeberta-v3-base) as cross-encoders.

§4: binary cross-entropy on (question, candidate sentence) pairs, 3 epochs, learning rate 2e-5, batch 32, maximum length 128, fp32,
seeds 1, 2, 3. Pairs come from TRAIN rows only, through z13small_dev.train_pairs (the H3b gold function, D6 H10). The choices §4
leaves open are named in D6 H12 and fixed here:
  - optimizer torch.optim.AdamW with its defaults apart from lr (betas 0.9/0.999, eps 1e-8, weight decay 0.01); no warm-up, no
    schedule, no gradient clipping, no class weights;
  - one logit per pair (num_labels 1); for X2 the head is new and initialised under the run's seed;
  - loading info is recorded; X1 must load with no new and no mismatched weight, X2 may only get new head keys (classifier, pooler);
    anything else stops by name (stop: loading_info);
  - a pair longer than 128 tokens is never truncated: it is left out and counted (pairs_too_long);
  - the pair order is shuffled per epoch by random.Random(seed * 1000 + epoch);
  - an out-of-memory error or a non-finite loss stops the run by name at that step (out_of_memory, non_finite_loss); nothing is
    retried or skipped;
  - CUBLAS_WORKSPACE_CONFIG=:4096:8 is set before torch loads; it and torch.are_deterministic_algorithms_enabled() are recorded.
    Byte-identical weights are shown on CPU only (tests); on a GPU they are not claimed.
The model loads only after its MANIFEST sha256 check (z13small_dev_models.verified_dir); Hugging Face offline. Only the final model
is saved, no intermediate checkpoint.

  train ARM OUT --seed S --rows clean_v8/rows_clean.jsonl --families families.json [--device cuda|cpu] [--dry-run]
writes OUT/<ARM>_seed<S>/ (model + tokenizer), train_log.jsonl (one line per step: epoch, step, loss, oom) and train_meta.json.
--max-steps N (smoke) stops after N steps, saves no model, writes "smoke": true, and is refused unless OUT is .../runs/smoke.
--grad-checkpoint (off by default; DEVIATIONS D7) recomputes each layer's activations in the backward pass instead of keeping them:
the same loss, gradient and update up to float rounding, with less GPU memory. It records "grad_checkpoint": true and the
use_reentrant value in train_meta.json; without the flag nothing changes and neither key is written.
--dry-run builds the pairs, encodes them with the arm's tokenizer (pairs_too_long) and loads the model on the CPU for the loading
check; no step, nothing saved, no CUDA call.
"""
from __future__ import annotations

import os

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")   # before torch initialises CUDA (D6 H12)

import argparse  # noqa: E402
import hashlib  # noqa: E402
import json  # noqa: E402
import math  # noqa: E402
import random  # noqa: E402
import sys  # noqa: E402
import time  # noqa: E402
from pathlib import Path  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import z13small_dev as dev  # noqa: E402

EPOCHS, LR, BATCH, MAX_LEN, SEEDS = 3, 2e-5, 32, 128, (1, 2, 3)
HEAD_PREFIXES = ("classifier.", "pooler.")
# D7: torch's non-reentrant checkpoint. PyTorch recommends it over the reentrant one, which it is phasing out; it needs no input
# that requires grad, and like the reentrant one it restores the RNG state for the recomputation (preserve_rng_state=True), so
# dropout draws the same masks as without checkpointing. Stated explicitly so a library default can never change it silently.
GC_USE_REENTRANT = False


def seed_all(seed: int, torch, cuda: bool = False) -> dict:
    """cuda=False makes no CUDA call at all (dry run, CPU tests)."""
    import numpy as np
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if cuda:
        torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False
    return {"python": seed, "numpy": seed, "torch": seed, "cudnn_deterministic": torch.backends.cudnn.deterministic,
            "cudnn_benchmark": torch.backends.cudnn.benchmark,
            "cublas_workspace_config": os.environ.get("CUBLAS_WORKSPACE_CONFIG"),
            "deterministic_algorithms_enabled": torch.are_deterministic_algorithms_enabled()}


def loading_problem(arm: str, info: dict) -> str | None:
    """None when the loading info is allowed (D6 H12): X1 nothing new and nothing mismatched; X2 new keys only under the head."""
    missing, mismatched = list(info.get("missing_keys") or []), list(info.get("mismatched_keys") or [])
    if mismatched:
        return "mismatched_keys"
    if arm == "X1" and missing:
        return "new_weights_in_X1"
    if arm == "X2" and any(not k.startswith(HEAD_PREFIXES) for k in missing):
        return "new_weights_outside_the_head"
    return None


def encode_pairs(tok, pairs: list, max_len: int = MAX_LEN) -> tuple[list, int]:
    """[(input ids dict, label)] for the pairs that fit; the rest is counted, never truncated."""
    out, too_long = [], 0
    for q, s, y in pairs:
        enc = tok(q, s, truncation=False)
        if len(enc["input_ids"]) > max_len:
            too_long += 1
            continue
        out.append((enc, float(y)))
    return out, too_long


def train(model, tok, data: list, seed: int, device: str, log_path: Path, epochs: int = EPOCHS, lr: float = LR,
          batch: int = BATCH, max_steps: int | None = None) -> dict:
    import torch
    model.to(device).train()
    opt = torch.optim.AdamW(model.parameters(), lr=lr)
    lossf = torch.nn.BCEWithLogitsLoss()
    step, last = 0, None
    with open(log_path, "a", encoding="utf-8") as log:
        for ep in range(epochs):
            order = list(range(len(data)))
            random.Random(seed * 1000 + ep).shuffle(order)
            for i in range(0, len(order), batch):
                part = [data[j] for j in order[i:i + batch]]
                enc = tok.pad([p[0] for p in part], return_tensors="pt")
                enc = {k: v.to(device) for k, v in enc.items()}
                y = torch.tensor([p[1] for p in part], dtype=torch.float32, device=device)
                try:
                    logits = model(**enc).logits.view(-1)
                    loss = lossf(logits, y)
                    value = float(loss)
                    if not math.isfinite(value):
                        log.write(json.dumps({"epoch": ep, "step": step + 1, "loss": str(value), "oom": 0}) + "\n")
                        return {"stop": "non_finite_loss", "steps": step, "oom": 0, "at_step": step + 1}
                    opt.zero_grad(set_to_none=True)
                    loss.backward()
                    opt.step()
                except torch.cuda.OutOfMemoryError:
                    log.write(json.dumps({"epoch": ep, "step": step + 1, "loss": None, "oom": 1}) + "\n")
                    return {"stop": "out_of_memory", "steps": step, "oom": 1, "at_step": step + 1}
                step += 1
                last = value
                log.write(json.dumps({"epoch": ep, "step": step, "loss": last, "oom": 0}) + "\n")
                if max_steps is not None and step >= max_steps:
                    return {"stop": "max_steps", "steps": step, "oom": 0, "last_loss": last}
    return {"stop": None, "steps": step, "oom": 0, "last_loss": last}


def key_prefixes(keys: list) -> dict:
    """{first two dotted parts: count} — unexpected keys reported by prefix only (a base checkpoint's MLM head lands here)."""
    out: dict = {}
    for k in keys:
        pre = ".".join(k.split(".")[:2])
        out[pre] = out.get(pre, 0) + 1
    return out


def sha_dir(d: Path) -> dict:
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(d.iterdir()) if p.is_file()}


def is_smoke_dir(out: str) -> bool:
    """A smoke run (--max-steps) may only write under .../runs/smoke, so it can never be taken for a real run."""
    p = Path(out).resolve()
    return p.name == "smoke" and p.parent.name == "runs"


def cmd_train(a, model_dir: Path | None = None) -> int:
    dev.require_frozen()
    if a.max_steps is not None and not is_smoke_dir(a.out):
        raise SystemExit(json.dumps({"stop": "--max-steps only with an output under runs/smoke", "out": a.out}))
    out = Path(a.out) / f"{a.arm}_seed{a.seed}"
    out.mkdir(parents=True, exist_ok=False)
    fams = json.loads(Path(a.families).read_text())
    gaz = dev.teacher_gazetteer(fams)
    rows = [json.loads(x) for x in open(a.rows, encoding="utf-8")]
    t0 = time.time()
    pairs, counts = dev.train_pairs(rows, gaz)
    extra = None
    if a.extra_rows:     # attempt 2 (PREREG_Z13_SMALL_2 §3.2): W3′ rows with their own gazetteer; the default path does not reach this
        g = json.loads(Path(a.extra_gazetteer).read_text())
        xgaz = dev.Gazetteer(frozenset(g["names"]), frozenset(g["units"]), frozenset(g["images"]))
        xrows = [json.loads(x) for x in open(a.extra_rows, encoding="utf-8")]
        xpairs, xcounts = dev.train_pairs(xrows, xgaz)
        pairs = pairs + xpairs
        extra = {"path": a.extra_rows, "sha256": dev.sha256_file(Path(a.extra_rows)), "gazetteer_sha256":
                 dev.sha256_file(Path(a.extra_gazetteer)), "pair_counts": xcounts, "pairs": len(xpairs)}
    by = counts["rows_with_pairs_by_split"]
    meta = {"arm": a.arm, "seed": a.seed, "rows": {"path": a.rows, "sha256": dev.sha256_file(Path(a.rows))},
            "dev_rows_used_for_training": sum(v for k, v in by.items() if k != "train"),
            "non_train_rows_skipped": counts["non_train_rows_skipped"], "pair_counts": counts, "pairs": len(pairs),
            "hyper": {"epochs": EPOCHS, "lr": LR, "batch": BATCH, "max_len": MAX_LEN, "precision": "float32",
                      "optimizer": "AdamW(lr only; torch defaults)", "loss": "BCEWithLogitsLoss", "num_labels": 1}}
    if extra:
        meta["extra_rows"] = extra
    import torch
    import transformers
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    import z13small_dev_models as M
    src = model_dir or M.verified_dir(M.X_IDS[a.arm])
    tok = AutoTokenizer.from_pretrained(src, local_files_only=True)
    data, too_long = encode_pairs(tok, pairs)
    meta.update(pairs_encoded=len(data), pairs_too_long=too_long, torch=torch.__version__, transformers=transformers.__version__)
    M.threads()
    meta["seeds"] = seed_all(a.seed, torch, cuda=a.device == "cuda" and not a.dry_run)
    model, info = AutoModelForSequenceClassification.from_pretrained(src, local_files_only=True, num_labels=1,
                                                                     ignore_mismatched_sizes=True, torch_dtype=torch.float32,
                                                                     output_loading_info=True)
    meta["loading_info"] = {k: [list(x) if isinstance(x, tuple) else x for x in v] for k, v in info.items()}
    meta["unexpected_keys_by_prefix"] = key_prefixes(info.get("unexpected_keys") or [])
    if a.grad_checkpoint:     # D7: memory only; the default path does not reach this line
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": GC_USE_REENTRANT})
        meta.update(grad_checkpoint=True, grad_checkpoint_use_reentrant=GC_USE_REENTRANT)
    problem = loading_problem(a.arm, info)
    meta.update(device="cpu (dry run)" if a.dry_run else a.device, threads=torch.get_num_threads(),
                gpu=torch.cuda.get_device_name(0) if a.device == "cuda" and not a.dry_run else None)
    if problem:
        meta.update(stop="loading_info", problem=problem)
        (out / "train_meta.json").write_text(json.dumps(meta, indent=1))
        print(json.dumps({"stop": "loading_info", "problem": problem}))
        return 6
    if a.dry_run:     # pairs, tokenizer and loading info only: the model stays on the CPU, no step, no model saved, no CUDA call
        meta["dry_run"] = True
        tok.save_pretrained(out / "tokenizer")       # the tokenizer as the run would save it (D6 H11: identity checked at scoring)
        meta["tokenizer_files_sha256"] = sha_dir(out / "tokenizer")
        (out / "train_meta.json").write_text(json.dumps(meta, indent=1))
        print(json.dumps({k: v for k, v in meta.items() if k != "loading_info"} | {"loading_info_ok": True}))
        return 0
    res = train(model, tok, data, a.seed, a.device, out / "train_log.jsonl", max_steps=a.max_steps)
    meta.update(res, wall_s=round(time.time() - t0, 1), smoke=a.max_steps is not None)
    if a.device == "cuda":
        meta["gpu_max_memory_allocated_bytes"] = torch.cuda.max_memory_allocated()
    if res["stop"] is None and a.max_steps is None:     # a smoke run saves no model
        model.save_pretrained(out, safe_serialization=True)
        tok.save_pretrained(out)
        meta["files_sha256"] = sha_dir(out)
    (out / "train_meta.json").write_text(json.dumps(meta, indent=1))
    print(json.dumps({k: v for k, v in meta.items() if k not in ("files_sha256", "loading_info")}))
    return 0 if res["stop"] is None or (res["stop"] == "max_steps" and a.max_steps is not None) else 5


def main(argv=None, model_dir: Path | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("train")
    s.add_argument("arm", choices=["X1", "X2"])
    s.add_argument("out")
    s.add_argument("--seed", type=int, required=True, choices=SEEDS)
    s.add_argument("--rows", required=True)
    s.add_argument("--families", required=True)
    s.add_argument("--device", default="cuda", choices=["cuda", "cpu"])
    s.add_argument("--dry-run", action="store_true")
    s.add_argument("--max-steps", dest="max_steps", type=int, help="smoke only: stop after N steps; OUT must be .../runs/smoke")
    s.add_argument("--grad-checkpoint", dest="grad_checkpoint", action="store_true",
                   help="D7: gradient checkpointing (memory only; same math up to float rounding)")
    s.add_argument("--extra-rows", dest="extra_rows", help="attempt 2: W3′ train rows (z13small_a2.py train-rows)")
    s.add_argument("--extra-gazetteer", dest="extra_gazetteer", help="attempt 2: the W3′ rows' own gazetteer")
    a = ap.parse_args(argv)
    if bool(a.extra_rows) != bool(a.extra_gazetteer):
        raise SystemExit(json.dumps({"stop": "--extra-rows and --extra-gazetteer go together"}))
    return cmd_train(a, model_dir)


if __name__ == "__main__":
    sys.exit(main())
