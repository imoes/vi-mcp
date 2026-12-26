"""qread3 stage 4 (PREREG_qread3_stage4): what every stage-4 program shares. Calls no model.

Worlds: stage 2's generator (s2_common.worlds) with the new seed SEED, ids renamed s2: -> s4: before anything is rendered or prompted (as in
stage 3); W only is written and read. Arms on W, one reader (Qwen3-1.7B):
  S  one call per sentence (stage 3's S call, head o0): the control, the unsplit text
  P  one call per piece of a sentence the splitter (split_s4) splits; a sentence it does not split uses its S call
P's line of a sentence is the multiset sum of its pieces' atoms. Two readings of exactness: lenient (of record) keeps an atom written more
than once within one sentence's line once and counts the copies; strict keeps every copy (stage 3's reading). Both apply to S and to P."""
import random
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "qread3s3"), str(HERE.parent / "qread3s2")]
import s3_common as S3  # noqa: E402
import split_s4 as SP  # noqa: E402

C = S3.C
SEED, PILOT_SEED, REPEATS, PILOT_P, MIN_N = 51215, 51216, 40, 10, 40
# stage 3's files (pinned): its worlds are excluded, its W texts are the replay, its 1.7B S answers the replay's S
S3_PINS = {"worlds": "c98b1ce685ce72e37193dd377548f4f259c78dcb5ce1971e30b2f033b03481a0",
           "texts_W": "40f869bde81ad76f54440c65e51991f72ae61e5875e89cd6a5ff8600ba194231",
           "audit": "7a32d26b6076e7e5451de3dc60947959def9838c8b77adbbfbba208f9959ff91",
           "calls": "a127728117f34c79b8bf332edfbefde91484570064b38fe9e985c1ae3a919b16",
           "S.W.L10.1.jsonl": "33e6b63395e98628885e60575b6b61a8365b6be749ccb8a47f446255ecfa535a",
           "S.W.L20.1.jsonl": "2a44bf6e7b70b586ea4fdbe585be381e45ab059013ff9d9cf6b62607764bf55d",
           "S.W.L40.1.jsonl": "e579ac279ed5a585ffc8145a623f8cafefcb934c7cf4677716d5dd601aaa6bcb"}
CLASSES = ("one fact", "fully split", "partly split", "not split", "lost")
RUNGS = tuple(C.RUNGS)


def blocks():
    """every block name in run order: S and P on the new W per rung, P on stage 3's W (W3) per rung, then R3 (40 stage-3 S calls again)
    and R (40 new S calls again)"""
    return [f"S.W.{r}" for r in RUNGS] + [f"P.W.{r}" for r in RUNGS] + [f"P.W3.{r}" for r in RUNGS] + ["R3", "R"]


def worlds(pkg, exclude):
    """stage 2's draw with seed SEED, ids s4:<rung>:<n>; verdict failures capped as in stage 3 (s3_common._CountedPT)"""
    real_pt = C.PT
    counted = S3._CountedPT(real_pt())
    C.PT = lambda: counted
    try:
        ws, skipped = C.worlds(pkg, exclude, seed=SEED)
    finally:
        C.PT = real_pt
    for w in ws:
        assert w["id"].startswith("s2:")
        w["id"] = "s4:" + w["id"][3:]
    return ws, skipped


def fact_names(fact):
    """the names of a fact that must stand in its sentence: statement, instance, origin, source (not polarity or kind)"""
    m = C.FACT.match(fact)
    args = [a.strip() for a in m.group(2).split(",")]
    return {a for k, a in zip(C.ARGS[m.group(1)], args) if k in "SIOR"}


def in_piece(fact, piece):
    return fact_names(fact) <= set(SP.NAMED.findall(piece))


def sentence_class(facts, pieces):
    """one of CLASSES, decided by code from the gold facts and the pieces, without a model"""
    if any(not any(in_piece(f, p) for p in pieces) for f in facts):
        return "lost"
    if len(facts) == 1:
        return "one fact"
    if len(pieces) == 1:
        return "not split"
    if len(pieces) == len(facts) and all(any(in_piece(f, p) for f in facts) for p in pieces):
        return "fully split"
    return "partly split"


def atoms(line_text):
    """the atoms of one answer line, normalised as score_s2.per_line (whitespace removed), in order, copies kept"""
    return [f"{m.group(1)}({re.sub(r'\s', '', m.group(2))})" for m in S3.ATOM.finditer(line_text)]


def make_line(piece_lines, lenient):
    """(the sentence's line text, the number of copies removed) from the line texts of its pieces (one for S or an unsplit sentence)"""
    got = [a for x in piece_lines for a in atoms(x)]
    if lenient:
        kept = list(dict.fromkeys(got))
        removed = len(got) - len(kept)
    else:
        kept, removed = got, 0
    return ("; ".join(kept) if kept else "unknown"), removed


def piece_text(piece):
    """the user message's sentence list for one piece (sent exactly like a sentence in S)"""
    return [{"text": piece}]


def repeat_sample(rows, k, tag):
    return random.Random(f"{SEED}:{tag}").sample(sorted(rows, key=lambda r: r["id"]), k)


def class_counts(texts):
    """the splitter's account per rung and number of facts: sentences, pieces, classes, rules fired"""
    out = {}
    for t in texts:
        for s in t["sentences"]:
            pieces, fired = SP.split_traced(s["text"])
            k = out.setdefault(f"{t['rung']}.{len(s['facts'])}", Counter())
            k["sentences"] += 1
            k["pieces"] += len(pieces)
            k[sentence_class(s["facts"], pieces)] += 1
            for r in fired:
                k[r] += 1
    return {key: dict(sorted(v.items())) for key, v in sorted(out.items())}

