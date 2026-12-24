"""Z18 step B training (PREREG_Z18INV.md §3, §7): z18_train.py (Z18) with one change, gradient accumulation.

The Z18 R1.7 recipe: LoRA r16 (alpha 32), lr 1e-4, weight decay 0.01, 3 epochs, bf16, no checkpoints, seed = 1, 2, 3, effective
batch 16. B and K run it as per-device batch Z18_BATCH=8 with Z18_ACCUM=2 gradient accumulation steps (effective batch 16 as in
Z18): their rows are up to 1.8 x longer (263 vs 146 tokens), and the 3060 shares its 12 GB with the desktop. B and K use the same
setting, so B vs K is unaffected. Run inside a kit directory (run.json, split/train.jsonl, training_runtime.py):
  Z18_BATCH=8 Z18_ACCUM=2 python z18inv_train.py --stage sft --lora-rank 16 --epochs 3 --lr 1e-4 --seed 1
"""
import os

import trl

BATCH = int(os.environ["Z18_BATCH"])
ACCUM = int(os.environ.get("Z18_ACCUM", "1"))


class Config(trl.SFTConfig):
    def __init__(self, *a, **k):
        k["save_strategy"] = "no"
        k["weight_decay"] = 0.01
        k["per_device_train_batch_size"] = BATCH
        k["gradient_accumulation_steps"] = ACCUM
        super().__init__(*a, **k)


trl.SFTConfig = Config
from training_runtime import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
