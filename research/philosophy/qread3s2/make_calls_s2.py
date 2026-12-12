"""qread3 stage 2 (PREREG_qread3_stage2): writes the reader calls. Calls no model.

usage: make_calls_s2.py CALLS_QREAD3.jsonl WORLDS.jsonl TEXTS_T.jsonl TEXTS_W.jsonl TEXTS_K.jsonl OUT_DIR    -> summary as JSON

The reader is stage 1's: every call is stage 1's head (system text with the SEVERAL sentence, the same five examples) plus the new situation,
and the grammar is make_qread3.grammar(n) for its n sentences. The pilot is stage 1's four pilot calls, unchanged.
OUT_DIR/calls_qwen4.jsonl  pilot, W, T, K   (the deciding reader)
OUT_DIR/calls_small.jsonl  pilot, W, T      (D4: the small readers)
Every text that passed its code check is asked, also one the audit failed (scored apart); a world without a text is not asked.
Each block is in its own fixed shuffled order. Refused (exit 3) if the stage-1 call file is not its pin or its rows do not share one head."""
import json
import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "qread3")]
import s2_common as C  # noqa: E402
from make_qread3 import grammar  # noqa: E402

CALLS_SHA = "8430d318c90313d9cbc64450f5472384e5c9681ed3c6bb4345df042cd7c4a643"
ORDER = {"W": 1, "T": 2, "K": 3}


def rows(path):
    return [json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()]


def main():
    if C.sha256(sys.argv[1]) != CALLS_SHA:
        print("refused: the stage-1 call file is not its pin", file=sys.stderr)
        sys.exit(3)
    old = rows(sys.argv[1])
    heads = {json.dumps(r["messages"][:-1], sort_keys=True) for r in old if r["block"] != "pilot" and r["grammar"]}
    if len(heads) != 1:
        print("refused: stage 1's calls do not share one head", file=sys.stderr)
        sys.exit(3)
    head = json.loads(heads.pop())
    pilot = [r for r in old if r["block"] == "pilot"]
    world = {w["id"]: w for w in rows(sys.argv[2])}
    out = Path(sys.argv[6])
    out.mkdir(parents=True, exist_ok=True)
    blocks = {}
    for path in sys.argv[3:6]:
        for t in rows(path):
            assert t["id"] in world and t["rung"] == world[t["id"]]["rung"] and C.check_text(world[t["id"]], t["sentences"]) is None
            n = len(t["sentences"])
            blocks.setdefault(t["writer"], []).append({"block": t["writer"], "set": t["rung"], "id": t["id"], "sentences": n,
                                                       "messages": [*head, {"role": "user", "content": C.user_text(t["sentences"])}],
                                                       "grammar": grammar(n)})
    for name, b in blocks.items():
        b.sort(key=lambda r: r["id"])
        random.Random(f"{C.SEED}:calls:{name}").shuffle(b)
    qwen4 = pilot + [r for name in sorted(blocks, key=ORDER.get) for r in blocks[name]]
    small = pilot + [r for name in ("W", "T") for r in blocks.get(name, [])]
    shas = {}
    for name, rs in (("calls_qwen4.jsonl", qwen4), ("calls_small.jsonl", small)):
        (out / name).write_bytes(C.dump(rs))
        shas[name] = C.sha256(out / name)
    print(json.dumps({"calls": {k: len(v) for k, v in blocks.items()} | {"pilot": len(pilot)},
                      "by_rung": {k: dict(sorted(Counter(r["set"] for r in v).items())) for k, v in blocks.items()},
                      "max_sentences": max(r["sentences"] for v in blocks.values() for r in v),
                      "mean_prompt_chars": round(sum(len(m["content"]) for r in qwen4 for m in r["messages"]) / len(qwen4)),
                      "sha256": shas}, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
