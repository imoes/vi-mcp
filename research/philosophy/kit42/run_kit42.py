"""kit42 runner (PREREG_kit42_reader): kit40's run_kit40.py, unchanged, with kit42's stage files and adapter names.

usage (next to an unchanged run_kit40.py and phil_answers_k40.py, with the venv's python):
  python -B run_kit42.py train   --kit KIT42_DIR --seed N --out DIR [--gpu-logger SCRIPT.ps1]     N = 44, 45 or 46
  python -B run_kit42.py smoke   --out DIR NAME=ADAPTER_DIR
Everything else is run_kit40.py's documented behaviour (its docstring). This wrapper first checks run_kit40.py's sha256 against
RUNNER (4ec1054e…, the kit40 runner) and runs nothing on a mismatch. It then replaces three module constants, and nothing else:
  KIT_FILES  train.py, training_runtime.py, run.json as for kit40 (the control's own files);
             split/train.jsonl and split/logic.train.jsonl = build_kit42.py's output (reader-only targets)
  NAMES      k42s44, k42s45, k42s46 (arm R) and k42r2s44 (arm R', the second R training at seed 44, in its own kit copy)
  KNOWN      {} (no known adapter shas; every adapter's sha256 is still written by the runner)
The reader answers on T, kit40 H and the new blind set are not run through this wrapper (run_kit40.py's answers command reads
eval_kit40.jsonl only); they are run with phil_answers_k40.py reader directly, as PREREG_kit42_reader states."""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNNER = "4ec1054e42a2d4dad25c0ef98d0c504b453a4569cd334b83d6805569616b9041"
KIT_FILES = {"train.py": "d5acfc3b581d6c2565e739521735b3254014d0ce14ebb8e2d403428a4443432c",
             "training_runtime.py": "34e18797d8de617e6b710fdaeb9c671ee79d48d483a0893a1d3118eded35930b",
             "run.json": "6e5c2ae9cc5024cc8d9f375b0749d1c1852678032885ede252200ca0d3423ab3",
             "split/train.jsonl": "7656fd533ec7c29de31ad8feb1a74eba9c9d5ac5da0796b1f6932993c8fd82bf",
             "split/logic.train.jsonl": "6fd1343d26600e469c311b91f3f34f3d29c7a1d6c3ae290ab24cdcc209d7c8a8"}
NAMES = ("k42s44", "k42s45", "k42s46", "k42r2s44")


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
