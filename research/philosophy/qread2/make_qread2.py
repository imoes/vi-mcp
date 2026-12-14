"""qread2 (PREREG_qread2): writes every call to Qwen4, with prompt and output grammar. Calls no model.

usage: make_qread2.py PROMPTS_QREAD.jsonl TRAIN_B.jsonl EVAL_V.jsonl EVAL_T.jsonl EVAL_N.jsonl EVAL_KIT40.jsonl OUT.jsonl      -> summary as JSON

PROMPTS_QREAD (29a85ff8, 07.12.2026, before any call) holds V and T with and without the five training examples; it is used unchanged.
Blocks, each in its own fixed shuffled order (seed SEED):
  pilot   3 training situations that are not examples: does the server take the request? Not scored.
  E1      V, T and L (kit40's literal set, the control) with examples
  E2      V and T with examples, again
  P       V and T without examples
Grammar: "Facts:", exactly one line per sentence of the item, each "[i] " and ONE fact of the eight types or "unknown", then a
"Statements:" line. It comes from the instruction in the prompt; every fact of the training rows fits it (checked here).
EVAL_N is read only to keep its wordings and worlds out of the pilot rows, as make_qread_prompts does; nothing of N is written."""
import hashlib
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "kit41" / "qread"))
import make_qread_prompts as M  # noqa: E402

SEED, PILOT = 4115, 3
PROMPTS_SHA = "29a85ff8aa99e59c71d5b280cb16fdd122f2ee901ec1e25a519ceccf95e3f06c"
PARTS = {"s": ('"s" [1-9] [0-9]?', r"s[1-9][0-9]?"), "i": ("[v-z]", "[v-z]"), "p": ('"pos" | "neg"', "(?:pos|neg)"),
         "o": ('"fam_" [a-z]{1,12}', "fam_[a-z]{1,12}"), "r": ('("url_" | "doc_") [a-z]{1,12}', "(?:url|doc)_[a-z]{1,12}"),
         "k": ('"web" | "rag"', "(?:web|rag)")}
TYPES = {"author": "si", "line": "spoi", "closed": "s", "peer-offers": "s", "foreign": "s", "unreviewed": "s", "source": "sprk",
         "verified": "rs"}
FACT = "(?:" + "|".join(t.replace("-", "_") + r"\(" + ", ".join(PARTS[a][1] for a in args) + r"\)" for t, args in TYPES.items()) + ")"


def grammar(n):
    lines = " ".join(f'"[{i}] " f "\\n"' for i in range(1, n + 1))
    rules = [f'root ::= "Facts:\\n" {lines} "\\nStatements: " s (", " s){{0,8}}',
             'f ::= "unknown" | ' + " | ".join(TYPES)]
    for t, args in TYPES.items():
        rules.append(f'{t} ::= "{t.replace("-", "_")}(" ' + ' ", " '.join(args) + ' ")"')
    return "\n".join(rules + [f"{k} ::= {v[0]}" for k, v in PARTS.items()]) + "\n"


def pattern(n):
    """the same language as a Python expression: a reply that does not match was written without the grammar"""
    s = PARTS["s"][1]
    return "Facts:\n" + "".join(rf"\[{i}\] (?:unknown|{FACT})" + "\n" for i in range(1, n + 1)) + f"\nStatements: {s}(?:, {s}){{0,8}}"


def row(block, tag, id_, messages):
    n = len(M.NUM.findall(messages[-1]["content"]))
    return {"block": block, "set": tag, "id": id_, "sentences": n, "messages": messages, "grammar": grammar(n)}


def main():
    raw = Path(sys.argv[1]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PROMPTS_SHA:
        sys.exit("refused: not the prompt file of 07.12.2026")
    old = [json.loads(x) for x in raw.decode().splitlines()]
    train, V, T, N, k40 = (M.load(p) for p in sys.argv[2:7])
    L = [x for x in k40 if x["meta"]["subset"] == "L"]
    want = {x["id"]: len(x["meta"]["sentences"]) for x in V + T + L}
    assert len(L) == 160 and len(want) == 480
    for x in train:
        a = [m["content"] for m in x["messages"] if m["role"] == "assistant"][-1]
        if "Statements:" in a:
            for f in re.findall(r"\b(?:author|line|closed|peer_offers|foreign|unreviewed|source|verified)\([^()]*\)", a.split("Statements:")[0]):
                assert re.fullmatch(FACT, f), f
    ex = [r for r in old if r["arm"] == "examples"]
    turns = ex[0]["messages"][1:-1]
    assert len(turns) == 10 and all(r["messages"][1:-1] == turns for r in ex)
    system = ex[0]["messages"][0]
    assert all(x["messages"][0] == system for x in L)
    tpls = {M.W.tpl(z["text"]) for x in V + T + N for z in x["meta"]["sentences"]}
    worlds = {M.facts(x["meta"]["facts"]) for x in V + T + N}
    pool, shots, _ = M.choose(train, turns[0]["content"].splitlines()[-1], tpls, worlds)
    assert [e["user"] for e in shots] == [m["content"] for m in turns[::2]], "the examples are not those of 07.12."
    spare = [e for e in pool if e not in shots][:PILOT]
    blocks = {"pilot": [row("pilot", "train", f"train:{i}", [system, *turns, {"role": "user", "content": e["user"]}]) for i, e in enumerate(spare)]}
    blocks["E1"] = [row("E1", r["set"], r["id"], r["messages"]) for r in ex] + \
                   [row("E1", "L", x["id"], [system, *turns, x["messages"][1]]) for x in L]
    blocks["E2"] = [row("E2", r["set"], r["id"], r["messages"]) for r in ex]
    blocks["P"] = [row("P", r["set"], r["id"], r["messages"]) for r in old if r["arm"] == "plain"]
    rows = []
    for k, (name, b) in enumerate(blocks.items()):
        assert all(r["sentences"] == want.get(r["id"], r["sentences"]) for r in b)
        random.Random(SEED + k).shuffle(b)
        rows += b
    data = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows).encode()
    Path(sys.argv[7]).write_bytes(data)
    print(json.dumps({"calls": {n: len(b) for n, b in blocks.items()}, "total": len(rows),
                      "mean_prompt_chars": {n: round(sum(len(m["content"]) for r in b for m in r["messages"]) / len(b)) for n, b in blocks.items()},
                      "mean_sentences": {n: round(sum(r["sentences"] for r in b) / len(b), 2) for n, b in blocks.items()},
                      "sha256": hashlib.sha256(data).hexdigest()}, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
