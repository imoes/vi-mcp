"""qread3 stage 5 (PREREG_qread3_stage5): asks one running llama.cpp server (one reader, with or without a LoRA adapter), one request at a
time. Changes no server setting, restarts nothing.
NOT TO BE RUN before the prereg is frozen, the coordinator has checked the frozen version and given the GPU slot.

usage: run_s5.py BASE_URL CALLS.jsonl CALLS_SHA256 OUT_DIR UNTIL_UTC MODEL BUILD SLOTS ADAPTER_FILE|none ADAPTER_SHA256|none BLOCKS [CHOICE.json]
  MODEL, BUILD, SLOTS: as read from the server before the run; BLOCKS: a comma list of the call file's blocks, in the file's order.
  ADAPTER_FILE: the GGUF adapter the server was started with (--lora), readable here; its sha256 must be ADAPTER_SHA256, and the server's
  /lora-adapters must list exactly this one file at scale 1. "none": the server must list no adapter (B0, B1).
  CHOICE.json (score_s5.py choose): required for the blocks W.<rung> and F. No reader reads a W5 sentence before all eight adapters are
  chosen: refused unless CHOICE names an adapter for every run, and the adapter is "none" or one of the chosen; F only with Tq44's.
A reader with an adapter answers the short prompt, a reader without one the o0 head (refused otherwise).

Everything else is run_qread3's (imported, unchanged), as in stages 2-4: request, pin check at the start and end of a block, void rules, at
most three attempts per block, a void block stops the run. Health probe: without an adapter stage 2-4's "Say only: OK"; with an adapter a
determinism probe (a trained reader need not answer "OK"): the server's /health says ok and the block's first call, sent again every
PROBE_EVERY calls and at the end, gives the same bytes as the first time in this attempt.
Exit: as run_qread3 (0 done, 2 refused, 3 a block became void, 4 a needed block has no attempt left, 5 the window is over)."""
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s5_common as S5  # noqa: E402
import run_qread2 as R  # noqa: E402
import run_qread3 as Q3  # noqa: E402

STATE = {"adapter": None, "probe": None, "first": None}
ORIGINAL = (R.pin, R.probe, Q3.attempt)  # wrapped afresh by every main(), never twice


def refuse(why):
    print(f"refused: {why}", file=sys.stderr)
    sys.exit(2)


def adapter_pin(base):
    """the adapter part of the pin (raises R.Void when the server's adapters are not the pinned ones)"""
    try:
        got = R.get(base + "/lora-adapters")
    except Exception as e:  # noqa: BLE001 - named
        raise R.Void(f"adapters not readable: {type(e).__name__}") from e
    a = STATE["adapter"]
    if a is None:
        if any(float(x.get("scale", 0)) != 0 for x in got):
            raise R.Void("an adapter is active on a base-only server")
        return {"adapter": None}
    if len(got) != 1 or Path(str(got[0].get("path", ""))).name != a["name"] or float(got[0].get("scale", 0)) != 1.0:
        raise R.Void(f"not the pinned adapter: {got}")
    return {"adapter": a["name"], "adapter_sha256": a["sha256"]}


def make_pin(real_pin):
    def pin(base):
        return real_pin(base) | adapter_pin(base)
    return pin


def make_probe(real_probe):
    def probe(base):
        if STATE["adapter"] is None:
            return real_probe(base)
        try:
            ok = R.get(base + "/health").get("status") == "ok"
        except Exception as e:  # noqa: BLE001 - named
            raise R.Void(f"health not readable: {type(e).__name__}") from e
        if not ok:
            raise R.Void("health is not ok")
        msgs, grammar = STATE["probe"]
        got = R.post(base, msgs, grammar)["tuned"]
        if STATE["first"] is None:
            STATE["first"] = got
        elif got != STATE["first"]:
            raise R.Void("determinism probe answered differently")
    return probe


def make_attempt(real_attempt):
    def attempt(base, rows, path, until, pattern):
        STATE["probe"] = (rows[0]["messages"], rows[0]["grammar"] or S5.grammar(1)) if rows else None
        STATE["first"] = None
        return real_attempt(base, rows, path, until, pattern)
    return attempt


def check_choice(path, sha, blocks):
    if not any(b.startswith("W.") or b == "F" for b in blocks):
        return
    if path is None:
        refuse("W5 blocks need CHOICE.json")
    choice = json.loads(Path(path).read_text())["runs"]
    if set(choice) != set(S5.RUNS) or any(not choice[r].get("adapter_sha256") for r in S5.RUNS):
        refuse("not every run has a chosen adapter")
    chosen = {choice[r]["adapter_sha256"] for r in S5.RUNS}
    if sha is not None and sha not in chosen:
        refuse("the adapter is not a chosen one")
    if "F" in blocks and sha != choice["Tq44"]["adapter_sha256"]:
        refuse("block F is Tq44's chosen adapter only")


def main():
    a = sys.argv
    if len(a) not in (12, 13):
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    model, build, slots, afile, asha, blocks = a[6], a[7], int(a[8]), a[9], a[10], tuple(a[11].split(","))
    choice = a[12] if len(a) == 13 else None
    data = Path(a[2]).read_bytes()
    if hashlib.sha256(data).hexdigest() != a[3]:
        refuse("call file")
    rows = [json.loads(x) for x in data.decode().splitlines() if x.strip()]
    known = list(dict.fromkeys(r["block"] for r in rows))
    if not blocks or not set(blocks) <= set(known) or len(set(blocks)) != len(blocks) or slots < 1 or \
            list(blocks) != sorted(blocks, key=known.index):
        refuse("blocks (unknown, repeated or not in the file's order) or slots")
    STATE.update(adapter=None, probe=None, first=None)
    if (afile == "none") != (asha == "none"):
        refuse("adapter file and sha go together")
    if afile != "none":
        if hashlib.sha256(Path(afile).read_bytes()).hexdigest() != asha:
            refuse("the adapter file is not ADAPTER_SHA256")
        STATE["adapter"] = {"name": Path(afile).name, "sha256": asha}
    want = "o0" if afile == "none" else "short"
    if any(r["prompt"] != want for r in rows if r["block"] in blocks):
        refuse(f"a reader {'without' if afile == 'none' else 'with'} an adapter answers the {want} prompt")
    check_choice(choice, None if asha == "none" else asha, blocks)
    R.MODEL, R.BUILD, R.SLOTS = model, build, slots
    R.pin, R.probe = make_pin(ORIGINAL[0]), make_probe(ORIGINAL[1])
    Q3.attempt = make_attempt(ORIGINAL[2])
    Q3.BLOCKS, Q3.NEEDED, Q3.FREE = blocks, blocks, max(1, min(Q3.FREE, slots - 1))
    sys.argv = a[:6] + ["main"]
    Q3.main()


if __name__ == "__main__":
    main()
