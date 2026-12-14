"""kit41 qread (DRAFT_PREREG_kit41_qread): the prompts for the untrained Qwen4 reading check. Calls no model.

usage: make_qread_prompts.py TRAIN_B.jsonl EVAL_V.jsonl EVAL_T.jsonl EVAL_N.jsonl OUT.jsonl     -> a summary as JSON on stdout

Two arms over the same 320 items of V and T, in file order:
  plain     the item's own messages;
  examples  the same, with SHOTS solved training situations between the item's system and user message.
Examples come from the base kit's stage-B judge rows, whose user text ends with the question the items ask. The user turn is the
row's text from "Situation:" on; the assistant turn is its reader block (phil_answers_k40.reader_block), the target kit42 trains.
A row is eligible if it has 4 to MAX_SENTENCES numbered sentences, each line is one known fact or "unknown", none of its sentences
has a template (diag_c8_wordings.tpl) that occurs in V, T or N, and its facts are not the facts of an item of V, T or N. N is read
by this code only to exclude; nothing of N is printed or used as a prompt.
Choice: the eligible rows are shuffled with SEED; rows that add a kind of fact not yet shown are taken first, in that order, until
all KINDS are shown; then further rows in that order, up to SHOTS. Refused (exit 1) if SHOTS rows do not show every kind."""
import hashlib
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "kit41" / "c8" / "posthoc"), str(ROOT / "kit40")]
import diag_c8_wordings as W  # noqa: E402
import phil_answers_k40 as A  # noqa: E402

SEED, SHOTS, MAX_SENTENCES = 4114, 5, 16
KINDS = {"author", "line:pos", "line:neg", "closed", "peer_offers", "foreign", "unreviewed", "source:pos", "source:neg", "verified",
         "unknown"}
NUM = re.compile(r"^\[(\d+)\] (.*)$", re.M)
ATOM = re.compile(r"[a-z_]+\([^()]*\)")


def load(path):
    return [json.loads(x) for x in open(path, encoding="utf-8") if x.strip()]


def user(x):
    return [m["content"] for m in x["messages"] if m["role"] == "user"][-1]


def facts(text):
    return frozenset(re.sub(r"\s", "", f) for f in text.splitlines() if f.strip())


def kind(line):
    return "unknown" if line == "unknown" else W.pred_pol(re.sub(r"\s", "", line))


def example(row, question, tpls, worlds):
    """{"user", "assistant", "kinds", "sentences"} of an eligible row, else None"""
    if row.get("meta", {}).get("task") != "judge":
        return None
    u, a = user(row), [m["content"] for m in row["messages"] if m["role"] == "assistant"][-1]
    block = A.reader_block(a)
    k = u.find("Situation:\n[1] ")
    if block is None or k < 0 or not u.rstrip().endswith(question):
        return None
    sents, lines = dict(NUM.findall(u[k:])), dict(NUM.findall(block))
    if not 4 <= len(sents) <= MAX_SENTENCES or sents.keys() != lines.keys():
        return None
    if any(f != "unknown" and not ATOM.fullmatch(f) for f in lines.values()):
        return None
    if any(W.tpl(s) in tpls for s in sents.values()) or facts(row["meta"].get("facts", "")) in worlds:
        return None
    ks = [kind(f) for f in lines.values()]
    return {"user": u[k:].rstrip(), "assistant": block.rstrip("\n"), "kinds": ks, "sentences": [sents[i] for i in lines]} \
        if set(ks) <= KINDS else None


def choose(rows, question, tpls, worlds):
    pool = [e for e in (example(r, question, tpls, worlds) for r in rows) if e]
    random.Random(SEED).shuffle(pool)
    out, seen = [], set()
    for e in pool:
        if len(out) < SHOTS and not set(e["kinds"]) <= seen:
            out.append(e)
            seen |= set(e["kinds"])
    out += [e for e in pool if e not in out][:SHOTS - len(out)]
    return pool, out, KINDS - seen


def main():
    train, V, T, N = (load(p) for p in sys.argv[1:5])
    items = [("V", x) for x in V] + [("T", x) for x in T]
    assert len(items) == 320 and len({x["id"] for _, x in items}) == 320
    questions = {user(x).splitlines()[-1] for _, x in items}
    assert len(questions) == 1, questions
    tpls = {W.tpl(z["text"]) for x in V + T + N for z in x["meta"]["sentences"]}
    worlds = {facts(x["meta"]["facts"]) for x in V + T + N}
    pool, shots, missing = choose(train, questions.pop(), tpls, worlds)
    if missing or len(shots) != SHOTS:
        sys.exit(f"refused: {len(shots)} examples, kinds not shown: {sorted(missing)}")
    turns = [m for e in shots for m in ({"role": "user", "content": e["user"]}, {"role": "assistant", "content": e["assistant"]})]
    rows = []
    for arm in ("plain", "examples"):
        for tag, x in items:
            m = x["messages"]
            assert [q["role"] for q in m] == ["system", "user"]
            rows.append({"arm": arm, "set": tag, "id": x["id"], "messages": m if arm == "plain" else [m[0], *turns, m[1]]})
    data = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows).encode()
    Path(sys.argv[5]).write_bytes(data)
    cue = Counter()
    for e in shots:
        for s, k in zip(e["sentences"], e["kinds"]):
            if k.endswith((":pos", ":neg")):
                cue[f"{k[-3:]}, 'against' {'yes' if re.search(r'against', s, re.I) else 'no'}"] += 1
    print(json.dumps({"rows": len(rows), "eligible": len(pool), "examples": len(shots),
                      "example_sentences": [len(e["kinds"]) for e in shots],
                      "example_kinds": dict(sorted(Counter(k for e in shots for k in e["kinds"]).items())),
                      "example_cue": dict(sorted(cue.items())), "sha256": hashlib.sha256(data).hexdigest()}, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
