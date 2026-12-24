"""Z18 training (PREREG_Z18.md §5): the kit's trainer vi_mcp/training_runtime.py, unchanged, with four settings fixed here.

- no checkpoints (one adapter after the last step; nothing is chosen on any test item);
- weight decay 0.01 (PREREG §5);
- per-device batch size from Z18_BATCH (z18_slot.sh: R arms 16, E arm 4; training_runtime's own default is 1);
- no gradient accumulation.
Run inside a kit directory holding run.json ({"base_model": ...}), split/train.jsonl and training_runtime.py, e.g.
  Z18_BATCH=16 python z18_train.py --stage sft --lora-rank 16 --epochs 3 --lr 1e-4 --seed 1
bf16 is training_runtime's default on a GPU that supports it (no --fp32).
"""
import os

import trl

BATCH = int(os.environ["Z18_BATCH"])


class Config(trl.SFTConfig):
    def __init__(self, *a, **k):
        k["save_strategy"] = "no"
        k["weight_decay"] = 0.01
        k["per_device_train_batch_size"] = BATCH
        k["gradient_accumulation_steps"] = 1
        super().__init__(*a, **k)


trl.SFTConfig = Config
from training_runtime import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
