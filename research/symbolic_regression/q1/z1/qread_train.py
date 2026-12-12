"""Z1 question-aware reader: the kit's trainer (training_runtime.py, unchanged) without checkpoints. One adapter is written after the last step; nothing is chosen on any question."""
import trl


class Config(trl.SFTConfig):
    def __init__(self, *a, **k):
        k.setdefault("save_strategy", "no")
        super().__init__(*a, **k)


trl.SFTConfig = Config
from training_runtime import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
