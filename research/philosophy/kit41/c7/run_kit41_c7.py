"""kit41 C7 runner (PREREG_kit41_c7): kit40's run_kit40.py, unchanged, with C7's stage-B file and adapter names.

usage (next to an unchanged run_kit40.py and phil_answers_k40.py, with the venv's python):
  python -B run_kit41_c7.py train   --kit KIT35_C7_DIR --seed N --out DIR [--gpu-logger SCRIPT.ps1]     N = 44, 45 or 46
  python -B run_kit41_c7.py smoke   --out DIR c7sN=ADAPTER_DIR
Everything else is run_kit40.py's documented behaviour (its docstring). This wrapper first checks run_kit40.py's sha256 against
RUNNER (4ec1054e…, the kit40 runner) and runs nothing on a mismatch. It then replaces three module constants, and nothing else:
  KIT_FILES  train.py, training_runtime.py, run.json, split/train.jsonl as for kit40 (the control's own files);
             split/logic.train.jsonl = build_c7.py's output (270c40f4…: kit35's 5,372 rows, 756 of them re-rendered in place)
  NAMES      c7s44, c7s45, c7s46 (so a C7 answer file can never carry a control adapter's name)
  KNOWN      {} (no known adapter shas for C7; every adapter's sha256 is still written by the runner)
The reader answers on M, T and kit40 F2/F4 H are not run through this wrapper: run_kit40.py's answers command reads
eval_kit40.jsonl only. They are run with phil_answers_k40.py reader directly, as PREREG_kit41_c7 states."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNNER = "4ec1054e42a2d4dad25c0ef98d0c504b453a4569cd334b83d6805569616b9041"
KIT_FILES = {"train.py": "d5acfc3b581d6c2565e739521735b3254014d0ce14ebb8e2d403428a4443432c",
             "training_runtime.py": "34e18797d8de617e6b710fdaeb9c671ee79d48d483a0893a1d3118eded35930b",
             "run.json": "6e5c2ae9cc5024cc8d9f375b0749d1c1852678032885ede252200ca0d3423ab3",
             "split/train.jsonl": "da1da2afb59c360f06a0039404bbfed2666564642afacc0dd23dfab82e9d4d04",
             "split/logic.train.jsonl": "270c40f4ae4760d7c2d8d0ead35cad786da733ecfde5528e282254b9dc58d813"}
NAMES = ("c7s44", "c7s45", "c7s46")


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
