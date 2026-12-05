"""kit41 C10 builder (PREREG_kit41_c10): "against" in a non-polar role — minimal pairs on kit40 L prompts (RESEARCH_kit41_c8 §C10).

usage: build_c10.py SEED_PKG EVAL_KIT40.jsonl EVAL_C4.jsonl EVAL_C9.jsonl OUT_EVAL_C10.jsonl   -> summary JSON on stdout

Worlds: kit40 worlds used neither by C4 nor by C9, whose L sentences hold at least one positive line or source fact. Per H family
(F1-F4) these worlds, sorted by id, are ordered by random.Random(4110).sample(eligible, len(eligible)) and the first 10 are taken.
Per world two reader items on the L prompt (the kit40 L item's system text, the same numbered sentences and closing question):
  arm P: every sentence whose fact is line(S, pos, O, I) or source(S, pos, R, K) is rewritten with one untrained positive verb,
         a fixed template taken verbatim from C8's V/T sentences (RESEARCH_kit41_c8):
           line:   "Instance I buttresses statement S with material from origin O."  |  "Instance I bolsters statement S, citing origin O."
           source: "Reference R (K) affirms statement S."  |  "Reference R, of kind K, endorses statement S."
                   |  "The external reference R of kind K seconds statement S."
         the template per sentence: random.Random(f"c10:{world}:{i}").choice; every other sentence is the kit40 L sentence.
  arm Q: the same, with "Against expectations, " in front of each rewritten sentence (its first letter lower-cased). Nothing else
         differs: not the other sentences, not the facts, not the gold.
meta: arm, world, family, orig_id, the facts and gold of the kit40 item, the sentences as shown, `changed` (the rewritten sentence
indices) and `verbs` (index -> verb).
Self-checks (assert): every kit40 L sentence holds exactly one fact; P and Q prompts differ exactly by the prefix on the changed
lines; the rewritten sentence names exactly the arguments of its fact; the gold equals the seed solver's verdict on the facts."""
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "kit40"))
import score_k40 as K  # noqa: E402

PT, S = K.PT, K.S
SEED = 4110
PER_FAMILY = 10
PREFIX = "Against expectations, "
LINE_T = {"buttresses": "Instance {I} buttresses statement {S} with material from origin {O}.",
          "bolsters": "Instance {I} bolsters statement {S}, citing origin {O}."}
SOURCE_T = {"affirms": "Reference {R} ({K}) affirms statement {S}.",
            "endorses": "Reference {R}, of kind {K}, endorses statement {S}.",
            "seconds": "The external reference {R} of kind {K} seconds statement {S}."}
FACT = re.compile(r"^(line|source)\((\w+),\s*pos,\s*(\w+),\s*(\w+)\)$")
PROMPT_LINE = re.compile(r"^\[(\d+)\] (.*)$")


def rewrite(world, i, fact):
    m = FACT.match(fact.strip())
    if not m:
        return None, None
    kind, s, a, b = m.groups()
    rnd = random.Random(f"c10:{world}:{i}")
    if kind == "line":
        verb = rnd.choice(sorted(LINE_T))
        text = LINE_T[verb].format(I=b, S=s, O=a)
    else:
        verb = rnd.choice(sorted(SOURCE_T))
        text = SOURCE_T[verb].format(R=a, K=b, S=s)
    words = set(re.findall(r"\w+", text))
    assert {s, a, b} <= words, (world, i, text)
    return verb, text


def lower_first(text):
    return text[0].lower() + text[1:]


def build_user(orig_user, new_texts):
    out = []
    for raw in orig_user.split("\n"):
        m = PROMPT_LINE.match(raw)
        if m and int(m.group(1)) in new_texts:
            raw = f"[{m.group(1)}] {new_texts[int(m.group(1))]}"
        out.append(raw)
    return "\n".join(out)


def main():
    pkg, items = S.K36.load_pkg(sys.argv[1]), S.load(sys.argv[2])
    used = {json.loads(l)["meta"]["world"] for p in sys.argv[3:5] for l in open(p, encoding="utf-8")}
    by_world = {}
    for x in items:
        by_world.setdefault(x["meta"]["world"], {})[x["meta"]["subset"]] = x
    out, taken, verbs_used = [], {}, Counter()
    for fam in ("F1", "F2", "F3", "F4"):
        eligible = sorted((w for w, d in by_world.items() if d["H"]["meta"]["family"] == fam and w not in used
                           and any(FACT.match(f.strip()) for s in d["L"]["meta"]["sentences"] for f in s["facts"])), key=str)
        taken[fam] = random.Random(SEED).sample(eligible, len(eligible))[:PER_FAMILY]
        for w in taken[fam]:
            L = by_world[w]["L"]
            facts = list(dict.fromkeys(K.facts_from(L["meta"]["facts"])))
            said = PT.parse_verdict(pkg, PT.speak(pkg, PT.verdict(pkg, facts)))
            assert said["answers"] == L["meta"]["gold"]["answers"] and said["duties"] == L["meta"]["gold"]["duties"], ("gold", w)
            p_texts, verbs = {}, {}
            for i, s in enumerate(L["meta"]["sentences"], 1):
                assert len(s["facts"]) == 1, (w, i)
                verb, text = rewrite(w, i, s["facts"][0])
                if verb:
                    p_texts[i], verbs[i] = text, verb
                    verbs_used[verb] += 1
            q_texts = {i: PREFIX + lower_first(t) for i, t in p_texts.items()}
            user = [m for m in L["messages"] if m["role"] == "user"][-1]["content"]
            for arm, texts in (("P", p_texts), ("Q", q_texts)):
                msgs = [dict(m) for m in L["messages"]]
                msgs[-1]["content"] = build_user(user, texts)
                sents = [dict(s, text=texts.get(i, s["text"])) for i, s in enumerate(L["meta"]["sentences"], 1)]
                out.append({"id": f"kit41c10:{arm}:{w}", "set": f"kit41c10_{arm}", "messages": msgs,
                            "meta": {"subset": "L", "arm": arm, "world": w, "family": fam, "orig_id": L["id"],
                                     "facts": L["meta"]["facts"], "gold": L["meta"]["gold"], "sentences": sents,
                                     "changed": sorted(texts), "verbs": {str(i): v for i, v in sorted(verbs.items())},
                                     "task": L["meta"].get("task")}})
            p, q = out[-2]["messages"][-1]["content"].split("\n"), out[-1]["messages"][-1]["content"].split("\n")
            assert len(p) == len(q) and all(a == b or (PROMPT_LINE.match(a) and int(PROMPT_LINE.match(a).group(1)) in q_texts
                                                       and b == f"[{PROMPT_LINE.match(a).group(1)}] {PREFIX}{lower_first(PROMPT_LINE.match(a).group(2))}")
                                            for a, b in zip(p, q)), w
    with open(sys.argv[5], "w", encoding="utf-8", newline="\n") as f:
        for o in out:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
    print(json.dumps({"excluded_worlds_c4_c9": len(used), "worlds": sum(len(v) for v in taken.values()), "items": len(out),
                      "worlds_by_family": {f: len(v) for f, v in taken.items()}, "taken": taken,
                      "rewritten_sentences": sum(verbs_used.values()), "verbs": dict(sorted(verbs_used.items()))}, indent=1))


if __name__ == "__main__":
    main()
