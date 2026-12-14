"""qread3 stage 1 (PREREG_qread3): writes every call to Qwen4. Calls no model.

usage: make_qread3.py TRAIN_C7.jsonl EVAL_V.jsonl EVAL_T.jsonl EVAL_M.jsonl EVAL_N.jsonl I5_P.jsonl OUT.jsonl      -> summary as JSON

One prompt for all blocks: the items' own system text plus SEVERAL, then SHOTS solved training situations, then the item.
Examples come from C7's stage-B judge rows (sentences with one to three facts, constructions K1-K5). A row is eligible if it has 4 to
MAX_SENTENCES numbered sentences, at least one line with two or more facts, every line is "unknown" or facts of the eight types joined by
"; ", no sentence has a template of V, T, M, N or P, and its facts are not those of an item there. Choice as in qread: shuffled with SEED;
rows that add a kind of fact not yet shown first, then further rows. Refused if SHOTS rows do not show every kind.
EVAL_N is read only to exclude; nothing of it is printed or used.

Blocks, each in its own fixed order:
  pilot  4 training situations that are not examples, the last one without the grammar. Not scored.
  M      all 320 items of M (two or three facts per sentence)                                   decides
  C      the V and T items of HALF worlds (one fact per sentence), same prompt and grammar       control
  R      REPEAT items of M again
  F      M's items of the same HALF worlds, without the grammar
  P      I5's 600 items in free wording
Grammar: "Facts:", one line per sentence, each "[i] " and "unknown" or one to MAX_FACTS facts joined by "; ", then a "Statements:" line."""
import hashlib
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "qread2"), str(ROOT / "kit41" / "qread")]
import make_qread2 as Q2  # noqa: E402

M = Q2.M
SEED, SHOTS, PILOT, MAX_SENTENCES, MAX_FACTS, HALF, REPEAT = 4116, 5, 4, 12, 6, 160, 40
PINS = ("270c40f4ae4760d7c2d8d0ead35cad786da733ecfde5528e282254b9dc58d813", "2790620e3d485c40b6cfda1656a093d14fdac72e750bd326af392144f25fab79",
        "baf289d22f35b3358f86b25e72521de44fcff4ad389d262cdcf19394da8e1c1f", "a68a04a9e992ff0258a90cefa55e79066855a6f2dfe04065d2804c1b9017bd6b",
        "23118fae424e8d586914d6b3f0f31cee83350249375370fbacc9cef79848b998", "ee92eac8f61ef525be3c228640377c58c9fbc7d892a0bad0e0351a4029ecfb33")
SEVERAL = '\n\nIf a sentence states several facts, write all of them on its line, separated by "; ".'
LINE = re.compile(rf"unknown|{Q2.FACT}(?:; {Q2.FACT}){{0,{MAX_FACTS - 1}}}")


def grammar(n):
    g = Q2.grammar(n).split("\n")
    assert g[1].startswith("f ::= ")
    lines = " ".join(f'"[{i}] " l "\\n"' for i in range(1, n + 1))
    g[0] = f'root ::= "Facts:\\n" {lines} "\\nStatements: " s (", " s){{0,8}}'
    g[1:2] = [f'l ::= "unknown" | f ("; " f){{0,{MAX_FACTS - 1}}}', "f ::= " + " | ".join(Q2.TYPES)]
    return "\n".join(g)


def pattern(n):
    s = Q2.PARTS["s"][1]
    return "Facts:\n" + "".join(rf"\[{i}\] (?:{LINE.pattern})" + "\n" for i in range(1, n + 1)) + f"\nStatements: {s}(?:, {s}){{0,8}}"


def example(row, question, tpls, worlds):
    if row.get("meta", {}).get("task") != "judge":
        return None
    u, a = M.user(row), [m["content"] for m in row["messages"] if m["role"] == "assistant"][-1]
    block, k = M.A.reader_block(a), u.find("Situation:\n[1] ")
    if block is None or k < 0 or not u.rstrip().endswith(question):
        return None
    sents, lines = dict(M.NUM.findall(u[k:])), dict(M.NUM.findall(block))
    if not 4 <= len(sents) <= MAX_SENTENCES or sents.keys() != lines.keys() or not all(LINE.fullmatch(f) for f in lines.values()):
        return None
    if any(M.W.tpl(s) in tpls for s in sents.values()) or M.facts(row["meta"].get("facts", "")) in worlds:
        return None
    per = [f.split("; ") for f in lines.values()]
    ks = [M.kind(f) for fs in per for f in fs]
    if max(map(len, per)) < 2 or not set(ks) <= M.KINDS or not re.fullmatch(pattern(len(per)), block.strip()):
        return None
    return {"user": u[k:].rstrip(), "assistant": block.rstrip("\n"), "kinds": ks, "per": [0 if f == ["unknown"] else len(f) for f in per],
            "lines": list(zip(sents.values(), lines.values()))}


def choose(rows, question, tpls, worlds):
    pool = [e for e in (example(r, question, tpls, worlds) for r in rows) if e]
    random.Random(SEED).shuffle(pool)
    out, seen = [], set()
    for e in pool:
        if len(out) < SHOTS and not set(e["kinds"]) <= seen:
            out.append(e)
            seen |= set(e["kinds"])
    out += [e for e in pool if e not in out][:SHOTS - len(out)]
    return pool, out, M.KINDS - seen


def texts(x):
    return [s for _, s in M.NUM.findall(M.user(x))]


def main():
    for p, want in zip(sys.argv[1:7], PINS):
        if hashlib.sha256(Path(p).read_bytes()).hexdigest() != want:
            sys.exit(f"refused: {Path(p).name} is not the pinned file")
    train, V, T, Mm, N, P = (M.load(p) for p in sys.argv[1:7])
    VT = V + T
    tag = {x["id"]: "V" for x in V} | {x["id"]: "T" for x in T}
    by_world = {x["meta"]["world"]: x for x in VT}
    assert (len(VT), len(Mm), len(P), len(by_world)) == (320, 320, 600, 320)
    assert all(M.facts(x["meta"]["facts"]) == M.facts(by_world[x["meta"]["world"]]["meta"]["facts"]) for x in Mm), "M and V/T: other worlds"
    system = V[0]["messages"][0]
    questions = {M.user(x).splitlines()[-1] for x in VT + Mm + P}
    assert len(questions) == 1 and all(x["messages"][0] == system and len(x["messages"]) == 2 for x in VT + Mm + P)
    tpls = {M.W.tpl(s) for x in VT + Mm + N + P for s in texts(x)}
    worlds = {M.facts(x["meta"]["facts"]) for x in VT + Mm + N + P}
    pool, shots, missing = choose(train, questions.pop(), tpls, worlds)
    if missing or len(shots) != SHOTS:
        sys.exit(f"refused: {len(shots)} examples, kinds not shown: {sorted(missing)}")
    head = [{"role": "system", "content": system["content"] + SEVERAL}] + \
           [m for e in shots for m in ({"role": "user", "content": e["user"]}, {"role": "assistant", "content": e["assistant"]})]

    def row(block, set_, id_, user, free=False):
        n = len(M.NUM.findall(user))
        return {"block": block, "set": set_, "id": id_, "sentences": n, "messages": [*head, {"role": "user", "content": user}],
                "grammar": None if free else grammar(n)}
    half = set(random.Random(SEED).sample(sorted(by_world), HALF))
    again = set(random.Random(SEED + 1).sample(sorted(x["id"] for x in Mm), REPEAT))
    spare = [e for e in pool if e not in shots][:PILOT]
    blocks = {"pilot": [row("pilot", "train", f"train:{i}", e["user"], i == PILOT - 1) for i, e in enumerate(spare)],
              "M": [row("M", "M", x["id"], M.user(x)) for x in Mm],
              "C": [row("C", tag[x["id"]], x["id"], M.user(x)) for x in VT if x["meta"]["world"] in half],
              "R": [row("R", "M", x["id"], M.user(x)) for x in Mm if x["id"] in again],
              "F": [row("F", "M", x["id"], M.user(x), True) for x in Mm if x["meta"]["world"] in half],
              "P": [row("P", "P", x["id"], M.user(x)) for x in P]}
    rows = []
    for k, (name, b) in enumerate(blocks.items()):
        if name != "pilot":
            random.Random(SEED + 10 + k).shuffle(b)
        rows += b
    data = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows).encode()
    Path(sys.argv[7]).write_bytes(data)
    cue = Counter(f"{M.kind(f)[-3:]}, 'against' {'yes' if 'against' in s.lower() else 'no'}" for e in shots for s, l in e["lines"]
                  for f in l.split("; ") if M.kind(f).endswith((":pos", ":neg")))
    print(json.dumps({"calls": {n: len(b) for n, b in blocks.items()}, "total": len(rows), "eligible": len(pool),
                      "example_facts_per_sentence": dict(sorted(Counter(n for e in shots for n in e["per"]).items())),
                      "example_kinds": dict(sorted(Counter(k for e in shots for k in e["kinds"]).items())),
                      "example_cue": dict(sorted(cue.items())), "mean_prompt_chars": round(sum(len(m["content"]) for r in rows for m in r["messages"]) / len(rows)),
                      "sha256": hashlib.sha256(data).hexdigest()}, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
