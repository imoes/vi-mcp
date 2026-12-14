"""qread3 stage 2 (PREREG_qread3_stage2): asks one running llama.cpp server, one request at a time. Changes no server setting, restarts nothing.
NOT TO BE RUN before the prereg is frozen, the coordinator has checked the frozen version and given the window (Qwen4) or the GPU slot (D4).

usage: run_s2.py BASE_URL CALLS.jsonl CALLS_SHA256 OUT_DIR UNTIL_UTC pilot|main MODEL BUILD SLOTS BLOCKS
  Qwen4: MODEL qwen4-35b-a3b, BUILD b12977-1579b0254, SLOTS 4, BLOCKS W,T,K   (stage 1's pins)
  D4:    the small server's model id, build and slot count as recorded before the run, BLOCKS W,T

Everything is run_qread3's (imported, unchanged): request, pin check at the start and end of a block, health probes, void rules, at most
three attempts per block, a void block stops the run. What differs: the blocks, the pins, and the free-slot wait (at most SLOTS - 1, at
least 1). W and T are needed (without them there is no reading); K's or a later block's loss is reported as not measured."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "qread3"), str(HERE.parent / "qread2")]
import run_qread2 as R  # noqa: E402
import run_qread3 as Q3  # noqa: E402

KNOWN = ("W", "T", "K")


def main():
    model, build, slots, blocks = sys.argv[7], sys.argv[8], int(sys.argv[9]), tuple(sys.argv[10].split(","))
    if not blocks or not set(blocks) <= set(KNOWN) or not {"W", "T"} <= set(blocks) or slots < 1:
        print("refused: blocks or slots", file=sys.stderr)
        sys.exit(2)
    R.MODEL, R.BUILD, R.SLOTS = model, build, slots
    Q3.BLOCKS, Q3.NEEDED, Q3.FREE = blocks, ("W", "T"), max(1, min(Q3.FREE, slots - 1))
    sys.argv = sys.argv[:7]
    Q3.main()


if __name__ == "__main__":
    main()
