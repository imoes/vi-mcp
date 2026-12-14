"""qread3 stage 4 (PREREG_qread3_stage4): writes every reader call of the two arms. Calls no model.

usage: make_calls_s4.py CALLS_QREAD3.jsonl S2_TEXTS_W S3_TEXTS_W S3_CALLS WORLDS.jsonl TEXTS_W.jsonl OUT_DIR    -> summary as JSON

The head is stage 3's o0 (stage 1's system text with the SEVERAL sentence and the five examples in stage 2's order); the request and the
one-line grammar are stage 3's S call. OUT_DIR/calls_s4.jsonl, one reader (Qwen3-1.7B).
Blocks (s4_common.blocks()):
  S.W.<rung>   one call per sentence of the new W texts (the control)
  P.W.<rung>   one call per piece of every new W sentence the splitter splits (an unsplit sentence has no P call: P uses its S call)
  P.W3.<rung>  the same on stage 3's W texts (the replay; stage 3's S answers serve as S)
  R3           REPEATS seeded rows of stage 3's S.W blocks, sent again unchanged (their answers are compared with stage 3's)
  R            REPEATS seeded S.W rows of this run, sent again
  pilot        stage 1's four pilot calls and PILOT_P piece calls on stage 2's spent W texts (never scored)
Every row: block, set (rung), id (unique outside pilot and the repeats), item, writer (W or W3), arm (S or P), sentences (1), members
([sentence number]), piece and pieces (P: 1-based number of the piece and the sentence's piece count), rules (P: the rules that fired),
messages, grammar. Each block is in its own fixed shuffled order.
Every new W text that passed its code check is asked, also one the audit failed (scored apart).
Refused (exit 3) if an input is not its pin, the stage-1 rows do not share one head, stage 3's S calls do not use that head, or a text fails
its code check."""
import json
import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "qread3s3"), str(HERE.parent / "qread3s2"), str(HERE.parent / "qread3")]
import s4_common as S4  # noqa: E402
from make_calls_s2 import CALLS_SHA  # noqa: E402
from make_qread3 import grammar  # noqa: E402

C, S3, SP = S4.C, S4.S3, S4.SP


def rows(path):
    return [json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()]


def refuse(why):
    print(f"refused: {why}", file=sys.stderr)
    sys.exit(3)


def s_call(head, block, t, writer, i):
    return {"block": block, "set": t["rung"], "id": f"S|{writer}|{t['id']}|{i}", "item": t["id"], "writer": writer, "arm": "S",
            "sentences": 1, "members": [i], "order": 0,
            "messages": [*head, {"role": "user", "content": C.user_text([t["sentences"][i - 1]])}], "grammar": grammar(1)}


def p_calls(head, block, t, writer, i):
    pieces, fired = SP.split_traced(t["sentences"][i - 1]["text"])
    if len(pieces) == 1:
        return []
    return [{"block": block, "set": t["rung"], "id": f"P|{writer}|{t['id']}|{i}|{j}", "item": t["id"], "writer": writer, "arm": "P",
             "sentences": 1, "members": [i], "piece": j, "pieces": len(pieces), "rules": fired, "order": 0,
             "messages": [*head, {"role": "user", "content": C.user_text(S4.piece_text(p))}], "grammar": grammar(1)}
            for j, p in enumerate(pieces, 1)]


def main():
    if len(sys.argv) != 8:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    if C.sha256(sys.argv[1]) != CALLS_SHA:
        refuse("the stage-1 call file is not its pin")
    if C.sha256(sys.argv[2]) != S3.S2_PINS["texts_W"]:
        refuse("stage 2's W texts are not the pinned file")
    if C.sha256(sys.argv[3]) != S4.S3_PINS["texts_W"] or C.sha256(sys.argv[4]) != S4.S3_PINS["calls"]:
        refuse("stage 3's W texts or call file are not the pinned files")
    old = rows(sys.argv[1])
    hs = {json.dumps(r["messages"][:-1], sort_keys=True) for r in old if r["block"] != "pilot" and r["grammar"]}
    if len(hs) != 1:
        refuse("stage 1's calls do not share one head")
    head = S3.head_in_order(json.loads(hs.pop()), S3.orders()[0])
    s3_s = [r for r in rows(sys.argv[4]) if r["block"].startswith("S.W.")]
    if any(r["messages"][:-1] != head for r in s3_s):
        refuse("stage 3's S calls do not use the o0 head")
    world = {w["id"]: w for w in rows(sys.argv[5])}
    by_block = {b: [] for b in S4.blocks()}
    texts = []
    for t in rows(sys.argv[6]):
        if not (t["id"] in world and t["rung"] == world[t["id"]]["rung"] and C.check_text(world[t["id"]], t["sentences"]) is None):
            refuse(f"W text of {t['id']} is not a checked text of its world")
        texts.append(t)
        for i in range(1, len(t["sentences"]) + 1):
            by_block[f"S.W.{t['rung']}"].append(s_call(head, f"S.W.{t['rung']}", t, "W", i))
            by_block[f"P.W.{t['rung']}"] += p_calls(head, f"P.W.{t['rung']}", t, "W", i)
    texts3 = rows(sys.argv[3])
    for t in texts3:
        for i in range(1, len(t["sentences"]) + 1):
            by_block[f"P.W3.{t['rung']}"] += p_calls(head, f"P.W3.{t['rung']}", t, "W3", i)
    for b, rs in by_block.items():
        if b not in ("R", "R3"):
            rs.sort(key=lambda r: r["id"])
            random.Random(f"{S4.SEED}:calls:{b}").shuffle(rs)
    by_block["R3"] = [dict(r, block="R3") for r in S4.repeat_sample(s3_s, S4.REPEATS, "repeat3")]
    new_s = [r for b, rs in by_block.items() if b.startswith("S.W.") for r in rs]
    by_block["R"] = [dict(r, block="R") for r in S4.repeat_sample(new_s, S4.REPEATS, "repeat")]
    pilot = [r for r in old if r["block"] == "pilot"]
    rnd = random.Random(S4.PILOT_SEED)
    spent = sorted(rows(sys.argv[2]), key=lambda x: x["id"])
    cands = [(t, i) for t in spent for i in range(1, len(t["sentences"]) + 1) if len(SP.split(t["sentences"][i - 1]["text"])) > 1]
    for t, i in rnd.sample(cands, S4.PILOT_P):
        pc = p_calls(head, "pilot", t, "W2", i)
        pilot.append(pc[rnd.randrange(len(pc))] | {"set": "spent"})
    out = Path(sys.argv[7])
    out.mkdir(parents=True, exist_ok=True)
    all_rows = pilot + [r for b in S4.blocks() for r in by_block[b]]
    ids = [r["id"] for r in all_rows if r["block"] not in ("pilot", "R", "R3")]
    if len(ids) != len(set(ids)):
        refuse("call ids are not unique")
    (out / "calls_s4.jsonl").write_bytes(C.dump(all_rows))
    sentences = Counter()
    for t in texts:
        sentences[f"W.{t['rung']}"] += len(t["sentences"])
    for t in texts3:
        sentences[f"W3.{t['rung']}"] += len(t["sentences"])
    print(json.dumps({"calls_per_block": {b: len(rs) for b, rs in by_block.items()}, "pilot": len(pilot), "total": len(all_rows),
                      "texts": dict(Counter(f"W.{t['rung']}" for t in texts)), "sentences": dict(sentences),
                      "splitter_account_new_W": S4.class_counts(texts), "splitter_account_stage3_W": S4.class_counts(texts3),
                      "mean_prompt_chars": {a: round(sum(sum(len(m["content"]) for m in r["messages"]) for b, rs in by_block.items()
                                                         if b.split(".")[0] == a for r in rs) / max(1, sum(len(rs) for b, rs in by_block.items()
                                                                                                         if b.split(".")[0] == a)))
                                            for a in ("S", "P", "R", "R3")},
                      "sha256": C.sha256(out / "calls_s4.jsonl")}, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
