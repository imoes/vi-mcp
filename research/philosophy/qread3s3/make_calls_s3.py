"""qread3 stage 3 (PREREG_qread3_stage3): writes every reader call of the four arms. Calls no model.

usage: make_calls_s3.py CALLS_QREAD3.jsonl S2_TEXTS_T S2_TEXTS_W WORLDS.jsonl TEXTS_T.jsonl TEXTS_W.jsonl OUT_DIR    -> summary as JSON

The head is stage 1's (system text with the SEVERAL sentence, the five examples), the request and the grammar (make_qread3.grammar(k) for
the call's k lines) are stage 2's. One call file serves both small readers: OUT_DIR/calls_s3.jsonl.
Blocks (s3_common.blocks()): A.<writer>.<rung> (whole text), S.* (one sentence), V.* (cyclic windows of three), C1.* and C2.* (one
sentence, the examples in order o1 / o2; o0 is S), R (REPEATS seeded A calls again, sent last), and pilot: stage 1's four pilot calls plus
PILOT_S sentence calls and PILOT_V window calls on stage 2's spent texts (S2_TEXTS_T, S2_TEXTS_W, pinned; not scored).
Every row: block, set (rung), id (unique), item (world id), writer, arm, sentences (lines asked), members (the item's sentence numbers,
1-based, of lines [1]..[k]), order (0, 1, 2) or pos (V), messages, grammar. Each block is in its own fixed shuffled order.
Every text that passed its code check is asked, also one the audit failed (scored apart); a world without a text is not asked.
Refused (exit 3) if an input is not its pin, the stage-1 rows do not share one head, or a text fails its code check."""
import json
import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "qread3s2"), str(HERE.parent / "qread3")]
import s3_common as S3  # noqa: E402
from make_calls_s2 import CALLS_SHA  # noqa: E402
from make_qread3 import grammar  # noqa: E402

C = S3.C


def rows(path):
    return [json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()]


def refuse(why):
    print(f"refused: {why}", file=sys.stderr)
    sys.exit(3)


def call(head, block, t, arm, members, k=None, **extra):
    sents = [t["sentences"][i - 1] for i in members]
    return {"block": block, "set": t["rung"], "id": f"{arm}{'' if k is None else k}|{t['writer']}|{t['id']}|{members[0]}",
            "item": t["id"], "writer": t["writer"], "arm": arm, "sentences": len(sents), "members": members,
            "messages": [*head, {"role": "user", "content": C.user_text(sents)}], "grammar": grammar(len(sents))} | extra


def calls_of(heads, t):
    """{block: [rows]} for one text"""
    n, w, r = len(t["sentences"]), t["writer"], t["rung"]
    out = {f"A.{w}.{r}": [call(heads[0], f"A.{w}.{r}", t, "A", list(range(1, n + 1)), order=0)]}
    out[f"S.{w}.{r}"] = [call(heads[0], f"S.{w}.{r}", t, "S", [i], order=0) for i in range(1, n + 1)]
    out[f"V.{w}.{r}"] = [call(heads[0], f"V.{w}.{r}", t, "V", [j + 1 for j in win]) for win in S3.windows(n)]
    for o in (1, 2):
        out[f"C{o}.{w}.{r}"] = [call(heads[o], f"C{o}.{w}.{r}", t, "C", [i], k=o, order=o) for i in range(1, n + 1)]
    return out


def main():
    if C.sha256(sys.argv[1]) != CALLS_SHA:
        refuse("the stage-1 call file is not its pin")
    if C.sha256(sys.argv[2]) != S3.S2_PINS["texts_T"] or C.sha256(sys.argv[3]) != S3.S2_PINS["texts_W"]:
        refuse("stage 2's texts are not the pinned files")
    old = rows(sys.argv[1])
    hs = {json.dumps(r["messages"][:-1], sort_keys=True) for r in old if r["block"] != "pilot" and r["grammar"]}
    if len(hs) != 1:
        refuse("stage 1's calls do not share one head")
    head = json.loads(hs.pop())
    heads = [S3.head_in_order(head, o) for o in S3.orders()]
    world = {w["id"]: w for w in rows(sys.argv[4])}
    by_block = {b: [] for b in S3.blocks()}
    texts = []
    for path in sys.argv[5:7]:
        for t in rows(path):
            if not (t["id"] in world and t["rung"] == world[t["id"]]["rung"] and C.check_text(world[t["id"]], t["sentences"]) is None):
                refuse(f"{t['writer']} text of {t['id']} is not a checked text of its world")
            texts.append(t)
            for b, rs in calls_of(heads, t).items():
                by_block[b] += rs
    for b, rs in by_block.items():
        if b != "R":
            rs.sort(key=lambda r: r["id"])
            random.Random(f"{S3.SEED}:calls:{b}").shuffle(rs)
    a_rows = sorted((r for b, rs in by_block.items() if b.startswith("A.") for r in rs), key=lambda r: r["id"])
    by_block["R"] = [dict(r, block="R") for r in random.Random(f"{S3.SEED}:repeat").sample(a_rows, S3.REPEATS)]
    # pilot: stage 1's four calls, then sentence and window calls on stage 2's spent texts (never scored)
    pilot = [r for r in old if r["block"] == "pilot"]
    rnd = random.Random(S3.PILOT_SEED)
    for path, arm, k in ((sys.argv[2], "S", S3.PILOT_S), (sys.argv[3], "V", S3.PILOT_V)):
        for t in rnd.sample(sorted(rows(path), key=lambda x: x["id"]), k):
            n = len(t["sentences"])
            i = rnd.randrange(n)
            members = [i + 1] if arm == "S" else [j + 1 for j in S3.windows(n)[i]]
            pilot.append(call(heads[0], "pilot", t, arm, members) | {"set": "spent"})
    out = Path(sys.argv[7])
    out.mkdir(parents=True, exist_ok=True)
    all_rows = pilot + [r for b in S3.blocks() for r in by_block[b]]
    ids = [r["id"] for r in all_rows if r["block"] not in ("pilot", "R")]
    if len(ids) != len(set(ids)):
        refuse("call ids are not unique")
    (out / "calls_s3.jsonl").write_bytes(C.dump(all_rows))
    per_arm, sentences = Counter(), Counter()
    for t in texts:
        sentences[f"{t['writer']}.{t['rung']}"] += len(t["sentences"])
    for b, rs in by_block.items():
        per_arm[b.split(".")[0]] += len(rs)
    print(json.dumps({"calls_per_block": {b: len(rs) for b, rs in by_block.items()}, "calls_per_arm": dict(per_arm), "pilot": len(pilot),
                      "total": len(all_rows), "texts": dict(Counter(f"{t['writer']}.{t['rung']}" for t in texts)),
                      "sentences": dict(sentences),
                      "orders": [list(o) for o in S3.orders()],
                      "mean_prompt_chars": {a: round(sum(sum(len(m["content"]) for m in r["messages"]) for b, rs in by_block.items()
                                                         if b.split(".")[0] == a for r in rs) / max(1, per_arm[a])) for a in per_arm},
                      "sha256": C.sha256(out / "calls_s3.jsonl")}, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
