"""qread3 stage 5 (PREREG_qread3_stage5): writes every reader call. Calls no model.

usage:
  make_calls_s5.py dev  CALLS_QREAD3.jsonl WORLDS_DEV.jsonl TEXTS_D.jsonl AUDIT_D.jsonl OUT_DIR
  make_calls_s5.py test CALLS_QREAD3.jsonl WORLDS_TEST.jsonl TEXTS_W.jsonl OUT_DIR

One call per sentence, the sentence as [1], stage 3's one-line grammar (make_qread3.grammar(1)). Two prompts:
  short  stage 1's system text with the SEVERAL sentence, no examples (the trained readers, and the smoke run)
  o0     stage 3's o0 head: the same system text and the five examples in stage 2's order (the baselines B0 and B1)
dev:  OUT_DIR/calls_dev_short.jsonl and calls_dev_o0.jsonl, blocks D.<rung>, on the dev texts that pass their code check and Qwen4's audit
      (the epoch choice, the smoke run's dev check, "collapsed").
test: OUT_DIR/calls_test_short.jsonl, blocks W.<rung> and F (every W5 sentence again, without the grammar: Tq44's extra pass), and
      calls_test_o0.jsonl, blocks W.<rung>. Every W5 text that passed its code check is asked, also one the audit failed (scored apart).
Every row: block, set (rung), id (prompt|item|sentence), item, prompt, sentences 1, members [i], messages, grammar (None in F).
Each block is in its own fixed shuffled order. Refused (exit 3): the stage-1 call file not its pin, a text failing its check, a dev text
without an audit verdict."""
import json
import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s5_common as S5  # noqa: E402

C = S5.C


def refuse(why):
    print(f"refused: {why}", file=sys.stderr)
    sys.exit(3)


def call(head, prompt, block, t, i, with_grammar=True):
    return {"block": block, "set": t["rung"], "id": f"{prompt}|{t['id']}|{i}", "item": t["id"], "prompt": prompt, "sentences": 1,
            "members": [i], "messages": [*head, {"role": "user", "content": S5.user_turn(t["sentences"][i - 1]["text"])}],
            "grammar": S5.grammar(1) if with_grammar else None}


def checked_texts(worlds_path, texts_path):
    world = {w["id"]: w for w in S5.rows(worlds_path)}
    out = []
    for t in S5.rows(texts_path):
        if not (t["id"] in world and t["rung"] == world[t["id"]]["rung"] and C.check_text(world[t["id"]], t["sentences"]) is None):
            refuse(f"the text of {t['id']} is not a checked text of its world")
        out.append(t)
    return out


def blocks_of(head, prompt, texts, tag, with_f=False):
    by = {f"{tag}.{r}": [] for r in C.RUNGS}
    if with_f:
        by["F"] = []
    for t in sorted(texts, key=lambda x: x["id"]):
        for i in range(1, len(t["sentences"]) + 1):
            by[f"{tag}.{t['rung']}"].append(call(head, prompt, f"{tag}.{t['rung']}", t, i))
            if with_f:
                by["F"].append(call(head, prompt, "F", t, i, with_grammar=False))
    for b, rs in by.items():
        random.Random(f"{S5.TEST_SEED}:calls:{prompt}:{b}").shuffle(rs)
    return [r for b in by for r in by[b]], {b: len(rs) for b, rs in by.items()}


def main():
    a = sys.argv[1:]
    if not (a[:1] == ["dev"] and len(a) == 6 or a[:1] == ["test"] and len(a) == 5):
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    if C.sha256(a[1]) != S5.CALLS_SHA:
        refuse("the stage-1 call file is not its pin")
    try:
        short, o0 = S5.heads(S5.rows(a[1]))
    except ValueError as e:
        refuse(str(e))
    texts = checked_texts(a[2], a[3])
    if a[0] == "dev":
        audit = {x["id"]: x["audit"] for x in S5.rows(a[4]) if x["writer"] == "D"}
        if any(t["id"] not in audit for t in texts):
            refuse("a dev text has no audit verdict")
        texts = [t for t in texts if audit[t["id"]] == "pass"]
        out, tag, files = Path(a[5]), "D", (("calls_dev_short.jsonl", short, "short", False), ("calls_dev_o0.jsonl", o0, "o0", False))
    else:
        out, tag, files = Path(a[4]), "W", (("calls_test_short.jsonl", short, "short", True), ("calls_test_o0.jsonl", o0, "o0", False))
    out.mkdir(parents=True, exist_ok=True)
    res = {"texts": dict(Counter(t["rung"] for t in texts)), "sentences": sum(len(t["sentences"]) for t in texts),
           "sentences_by_facts": dict(sorted(Counter(len(s["facts"]) for t in texts for s in t["sentences"]).items())), "files": {}}
    for name, head, prompt, with_f in files:
        rs, counts = blocks_of(head, prompt, texts, tag, with_f)
        ids = [r["id"] for r in rs if r["block"] != "F"]
        if len(ids) != len(set(ids)):
            refuse("call ids are not unique")
        (out / name).write_bytes(S5.dump(rs))
        res["files"][name] = {"blocks": counts, "sha256": C.sha256(out / name),
                              "mean_prompt_chars": round(sum(sum(len(m["content"]) for m in r["messages"]) for r in rs) / max(1, len(rs)))}
    print(json.dumps(res, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
