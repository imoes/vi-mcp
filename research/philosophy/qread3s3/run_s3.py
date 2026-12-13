"""qread3 stage 3 (PREREG_qread3_stage3): asks one running llama.cpp server (a small reader), one request at a time. Changes no server
setting, restarts nothing.
NOT TO BE RUN before the prereg is frozen, the coordinator has checked the frozen version and given the GPU slot.

usage: run_s3.py BASE_URL CALLS_S3.jsonl CALLS_SHA256 OUT_DIR UNTIL_UTC pilot|main MODEL BUILD SLOTS BLOCKS
  MODEL, BUILD, SLOTS: as read from the small server before the run; BLOCKS: a comma list of s3_common.blocks() names, in run order
  (all of them, or the first part A,S,V and the second part C1,C2,R when a run is split into two slots; prereg § Cost).

Everything is run_qread3's (imported, unchanged), as in stage 2: request, pin check at the start and end of a block, health probes, void
rules, at most three attempts per block, a void block stops the run. Every block of this run is needed except R (the repeat check):
a needed block without an attempt left ends the run (exit 4)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "qread3"), str(HERE.parent / "qread2")]
import s3_common as S3  # noqa: E402
import run_qread2 as R  # noqa: E402
import run_qread3 as Q3  # noqa: E402


def main():
    if len(sys.argv) != 11:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    model, build, slots, blocks = sys.argv[7], sys.argv[8], int(sys.argv[9]), tuple(sys.argv[10].split(","))
    known = S3.blocks()
    if not blocks or not set(blocks) <= set(known) or len(set(blocks)) != len(blocks) or slots < 1 or \
            list(blocks) != sorted(blocks, key=known.index):
        print("refused: blocks (unknown, repeated or not in run order) or slots", file=sys.stderr)
        sys.exit(2)
    R.MODEL, R.BUILD, R.SLOTS = model, build, slots
    Q3.BLOCKS, Q3.NEEDED, Q3.FREE = blocks, tuple(b for b in blocks if b != "R"), max(1, min(Q3.FREE, slots - 1))
    sys.argv = sys.argv[:7]
    Q3.main()


if __name__ == "__main__":
    main()
