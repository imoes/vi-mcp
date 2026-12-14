"""kit41 C6R runner (PREREG_kit41_c6r): kit40's run_kit40.py, unchanged, retraining the kit40 control recipe for seed 44 once more.

usage (next to an unchanged run_kit40.py and phil_answers_k40.py, with the venv's python):
  python -B run_kit41_c6r.py train   --kit KIT35_R2_DIR --seed 44 --out DIR [--gpu-logger SCRIPT.ps1]
  python -B run_kit41_c6r.py smoke   --out DIR r2s44=ADAPTER_DIR
  python -B run_kit41_c6r.py answers --mode full --out DIR [--gpu-logger SCRIPT.ps1] r2s44=ADAPTER_DIR
Everything else is run_kit40.py's documented behaviour (its docstring). This wrapper first checks run_kit40.py's sha256 against
RUNNER (4ec1054e…, the kit40 runner) and runs nothing on a mismatch. It then replaces three module constants, and nothing else:
  KIT_FILES  not replaced: kit40's own (training_runtime.py 34e18797…, split/logic.train.jsonl 863f6970…), so the kit is kit40's
  NAMES      r2s44 (so a C6R answer file can never carry the name of the kit40 control or of a C6 adapter)
  SEEDS      44 only
  KNOWN      {} (no known adapter sha for the retrain; every adapter's sha256 is still written to times.txt)"""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNNER = "4ec1054e42a2d4dad25c0ef98d0c504b453a4569cd334b83d6805569616b9041"
NAMES = ("r2s44",)
SEEDS = (44,)


def main():
    runner = HERE / "run_kit40.py"
    got = hashlib.sha256(runner.read_bytes()).hexdigest() if runner.exists() else "missing"
    if got != RUNNER:
        sys.exit(f"run_kit40.py: sha256 {got} != {RUNNER}; nothing was run")
    sys.path.insert(0, str(HERE))
    import run_kit40 as R
    R.NAMES, R.SEEDS, R.KNOWN = NAMES, SEEDS, {}
    return R.main()


if __name__ == "__main__":
    sys.exit(main())
