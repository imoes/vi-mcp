"""kit41 C6 runner (PREREG_kit41_c6 + amendment 1): kit40's run_kit40.py, unchanged, with C6's kit files and adapter names.

usage (next to an unchanged run_kit40.py and phil_answers_k40.py, with the venv's python):
  python -B run_kit41_c6.py train   --kit KIT35_C6_DIR --seed N --out DIR [--gpu-logger SCRIPT.ps1]     N = 44, 45 or 46
  python -B run_kit41_c6.py smoke   --out DIR c6sN=ADAPTER_DIR
  python -B run_kit41_c6.py answers --mode full --out DIR [--gpu-logger SCRIPT.ps1] c6s44=ADAPTER_DIR [...]
Everything else is run_kit40.py's documented behaviour (its docstring). This wrapper first checks run_kit40.py's sha256 against
RUNNER (4ec1054e…, the kit40 runner) and runs nothing on a mismatch. It then replaces three module constants, and nothing else:
  KIT_FILES  train.py, run.json, split/train.jsonl as for kit40; training_runtime.py = vi-mcp 6f2feb85 (masked_prefix support);
             split/logic.train.jsonl = build_c6.py's output under amendment 1 (5,372 kit35 rows + 750 counterfactual rows)
  NAMES      c6s44, c6s45, c6s46 (so a C6 answer file can never carry a control adapter's name)
  KNOWN      {} (no known adapter shas for C6; every adapter's sha256 is still written to times.txt)"""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNNER = "4ec1054e42a2d4dad25c0ef98d0c504b453a4569cd334b83d6805569616b9041"
KIT_FILES = {"train.py": "d5acfc3b581d6c2565e739521735b3254014d0ce14ebb8e2d403428a4443432c",
             "training_runtime.py": "fa06b92804eb051a2ea442da10a2e0ee2bc528188d36753b77ba00ec0890e4fd",
             "run.json": "6e5c2ae9cc5024cc8d9f375b0749d1c1852678032885ede252200ca0d3423ab3",
             "split/train.jsonl": "da1da2afb59c360f06a0039404bbfed2666564642afacc0dd23dfab82e9d4d04",
             "split/logic.train.jsonl": "cd911d7a33c458266abf774000b6dcb196466a773582cb3662de48e7951c3e00"}
NAMES = ("c6s44", "c6s45", "c6s46")


def main():
    runner = HERE / "run_kit40.py"
    got = hashlib.sha256(runner.read_bytes()).hexdigest() if runner.exists() else "missing"
    if got != RUNNER:
        sys.exit(f"run_kit40.py: sha256 {got} != {RUNNER}; nothing was run")
    sys.path.insert(0, str(HERE))
    import run_kit40 as R
    R.KIT_FILES, R.NAMES, R.KNOWN = dict(KIT_FILES), NAMES, {}
    return R.main()


if __name__ == "__main__":
    sys.exit(main())
