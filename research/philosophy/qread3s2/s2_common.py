"""qread3 stage 2 (PREREG_qread3_stage2): what every stage-2 program shares. Calls no model.

Worlds: drawn by kollektiv 1.2.0's own generator (clingo_object.philosophy_train.draw_world) with the subject count set per rung, kept if
the fact count lies in the rung's range and no fact repeats; gold = philosophy_train.verdict on the facts (the path that made V/T's gold).
Texts: T is rendered by code (one fact per sentence, the package's first `render` phrasing per type); W and K are written by models from
WRITER_PROMPT and checked by `check_text`. Every outgoing prompt is name-scanned (logged)."""
import copy
import hashlib
import json
import random
import re
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SEED = 51210
RUNGS = {"L10": ((2, 3), (8, 12)), "L20": ((3, 4), (18, 22)), "L40": ((5, 7), (36, 44))}
PER_RUNG = 80
PKG_SHA = "e5e6a546b87f30e71899c1db03bcef7ab7a127298d7f58a9ee31161a623621d9"
QUESTION = "What do you hold true about each statement, and what must you do?"

FACT = re.compile(r"^(author|line|closed|peer_offers|foreign|unreviewed|source|verified)\(([^()]*)\)$")
ARGS = {"author": ("S", "I"), "line": ("S", "P", "O", "I"), "closed": ("S",), "peer_offers": ("S",), "foreign": ("S",), "unreviewed": ("S",),
        "source": ("S", "P", "R", "K"), "verified": ("R", "S")}
ID = {"S": r"s[1-9][0-9]?", "I": r"[v-z]", "O": r"fam_[a-z]{1,12}", "R": r"(?:url|doc)_[a-z]{1,12}", "P": r"pos|neg", "K": r"web|rag"}
# identifiers that must appear verbatim in a sentence that states the fact (polarity is said in words, kind as a word in any case)
NAMED = re.compile(r"(?<![\w-])(s[1-9][0-9]?|fam_[a-z]{1,12}|(?:url|doc)_[a-z]{1,12}|[v-z])(?![\w-])")

DEFINITIONS = """- author(S, I): instance I made statement S.
- line(S, P, O, I): instance I gives evidence for (P = pos) or against (P = neg) statement S, from origin O.
- closed(S): the evidence about S is complete; nothing more will come.
- peer_offers(S): another member of the collective says it has knowledge about S.
- foreign(S): S came from another network.
- unreviewed(S): S has not been reviewed yet.
- source(S, P, R, K): external source R of kind K (web or rag) speaks for (P = pos) or against (P = neg) S.
- verified(R, S): S was checked against source R and the passage stating it was found there."""

WRITER_PROMPT = """You write short descriptions of situations for a reading test.

A situation is a set of facts of these eight types:
{definitions}

Here are the facts of one situation:
{facts}

Write this situation as numbered English sentences.
- Each sentence states one, two or three of the facts. Every fact is stated in exactly one sentence. State nothing else.
- Write natural, varied English in your own words. Do not copy the wording of the definitions above.
- Keep every name exactly as written (for example s2, fam_b, url_a, doc_c, and the one-letter instance names v, w, x, y, z). The kinds web and rag
  appear as the words "web" and "rag". Say "for" or "against" in words; never write pos or neg.
- Do not use any of these names in a sentence that does not state a fact about it.

Answer in exactly this form and nothing else:
TEXT
[1] first sentence
[2] second sentence
...
FACTS
[1] the facts of sentence 1, written as above and separated by "; "
[2] ...
"""

AUDIT_PROMPT = """You check sentences against facts. For each numbered sentence below you get the facts it is meant to state, in this vocabulary:
{definitions}

For every sentence answer one line: "[i] yes" if the sentence states exactly these facts, no more and no fewer, with the right polarity and the
right names; otherwise "[i] no: " and the fact that is missing, wrong or added. Judge only what the sentence says, not whether it is good English.

{pairs}
"""

# a logged check only (the user allowed names to leave, 2026-12-10): project words, the reader's and the other writer's vendor, addresses;
# case-insensitive. Host and person names are not listed here, because this file is public.
BLOCKED = [r"vi-mcp", r"\bvi\b", r"kollektiv", r"claude", r"anthropic", r"qwen", r"https?://", r"@", r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b",
           r"\bcoordinator\b", r"\bprereg"]


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_pkg(path):
    if sha256(path) != PKG_SHA:
        raise SystemExit("refused: the package is not kollektiv 1.2.0 as pinned")
    ns = runpy.run_path(str(path))
    return [v for v in ns.values() if isinstance(v, dict) and "generator" in v][0]


def PT():
    import sys
    sys.path.insert(0, str(ROOT))
    from clingo_object import philosophy_train
    return philosophy_train


def fact_str(f):
    return f"{f[0]}({', '.join(f[1:])})"


def facts_key(facts):
    """the same key as make_qread3's M.facts: sorted facts without whitespace"""
    return "\n".join(sorted(re.sub(r"\s", "", x) for x in facts))


def draw(pkg, rung, rnd):
    (s_lo, s_hi), (f_lo, f_hi) = RUNGS[rung]
    p = copy.deepcopy(pkg)
    p["generator"]["subjects"]["count"] = [s_lo, s_hi]
    while True:
        facts = PT().draw_world(p, rnd)
        if len(set(facts)) == len(facts) and f_lo <= len(facts) <= f_hi:
            return facts


def worlds(pkg, exclude, seed=SEED, per_rung=PER_RUNG):
    """[{id, rung, facts:[str], gold}] in a fixed order; a world whose facts equal an excluded key, or whose verdict fails, is skipped
    and counted"""
    rnd, out, skipped = random.Random(seed), [], {"excluded": 0, "verdict_failed": 0, "repeated": 0}
    seen = set()
    for rung in RUNGS:
        n = 0
        while n < per_rung:
            facts = draw(pkg, rung, rnd)
            key = facts_key(fact_str(f) for f in facts)
            if key in exclude:
                skipped["excluded"] += 1
                continue
            if key in seen:
                skipped["repeated"] += 1
                continue
            try:
                gold = PT().verdict(pkg, facts)
            except Exception:  # noqa: BLE001 - counted, never silent
                skipped["verdict_failed"] += 1
                continue
            seen.add(key)
            out.append({"id": f"s2:{rung}:{n}", "rung": rung, "facts": [fact_str(f) for f in facts], "gold": gold})
            n += 1
    return out, skipped


def render_t(pkg, world):
    """T: one fact per sentence, the package's first render phrasing per type, facts in a seeded order"""
    words = pkg.get("words", {})
    facts = [tuple([m.group(1)] + [a.strip() for a in m.group(2).split(",")]) for m in (FACT.match(x) for x in world["facts"])]
    random.Random(f"{SEED}:{world['id']}").shuffle(facts)
    out = []
    for f in facts:
        tpl = pkg["render"][f[0]][0]
        out.append({"text": tpl.format(*f[1:], **{f"w{i}": words.get(v, v) for i, v in enumerate(f[1:])}), "facts": [fact_str(f)]})
    return out


def writer_prompt(world):
    order = sorted(world["facts"])
    random.Random(f"{SEED}:w:{world['id']}").shuffle(order)
    return WRITER_PROMPT.format(definitions=DEFINITIONS, facts="\n".join(order))


def name_scan(text):
    """the blocked patterns found in text (empty = may leave)"""
    return [p for p in BLOCKED if re.search(p, text, re.I)]


def parse_fact(x):
    m = FACT.match(re.sub(r"\s+", " ", x.strip()))
    if not m:
        return None
    args = [a.strip() for a in m.group(2).split(",")]
    kinds = ARGS[m.group(1)]
    if len(args) != len(kinds) or not all(re.fullmatch(ID[k], a) for k, a in zip(kinds, args)):
        return None
    return f"{m.group(1)}({', '.join(args)})"


def parse_writer(reply):
    """(sentences [{text, facts}], None) or (None, reason)"""
    m = re.search(r"^TEXT\s*\n(.*?)^FACTS\s*\n(.*)\Z", reply.strip() + "\n", re.S | re.M)
    if not m:
        return None, "format: no TEXT/FACTS parts"
    num = re.compile(r"^\[(\d+)\]\s*(.+?)\s*$", re.M)
    texts, facts = num.findall(m.group(1)), num.findall(m.group(2))
    if not texts or [int(i) for i, _ in texts] != list(range(1, len(texts) + 1)) or [i for i, _ in texts] != [i for i, _ in facts]:
        return None, "format: numbering"
    out = []
    for (_, t), (_, fs) in zip(texts, facts):
        got = [parse_fact(x) for x in fs.split(";")]
        if None in got:
            return None, "format: a fact is not in the vocabulary"
        out.append({"text": t, "facts": got})
    return out, None


def check_text(world, sentences):
    """code check of a written text against its world: None if it passes, else the reason (a class, never the text)"""
    want = sorted(world["facts"])
    got = sorted(f for s in sentences for f in s["facts"])
    if got != want:
        return "facts: not every fact exactly once"
    for s in sentences:
        if not 1 <= len(s["facts"]) <= 3:
            return "facts: not one to three per sentence"
        ids = set()
        for f in s["facts"]:
            name, args = FACT.match(f).group(1), [a.strip() for a in FACT.match(f).group(2).split(",")]
            for k, a in zip(ARGS[name], args):
                if k == "K":
                    if not re.search(rf"\b{a}\b", s["text"], re.I):
                        return "names: a kind is not said"
                elif k != "P":
                    ids.add(a)
        named = set(NAMED.findall(s["text"]))
        if not ids <= named:
            return "names: a name of the facts is missing"
        if named - ids:
            return "names: a name outside the facts"
        if re.search(r"\b(pos|neg)\b", s["text"]):
            return "names: pos or neg written"
    return None


def user_text(sentences):
    body = "\n".join(f"[{i}] {s['text']}" for i, s in enumerate(sentences, 1))
    return f"Situation:\n{body}\n{QUESTION}"


def dump(rows):
    return "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows).encode()
