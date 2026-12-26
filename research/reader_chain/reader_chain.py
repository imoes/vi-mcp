"""Reader chain, version 1.0 (docs/READER_CHAIN.md, revision 2, commit 2ab7e49d; approved by the coordinator 2026-12-26).

Chain A from qread3: numbered sentences -> (clause split, only if gate G1 admits it) -> one reader call per sentence -> the reply's
facts -> clingo decides through the kollektiv package (clingo_object.philosophy_train.verdict).

Code instead of AI: everything here is code. The model only turns one sentence into facts; it does not vote, repair, retry or judge.
This file holds no model call. The calling client (OpenAI-compatible request with llama.cpp's grammar field) comes with gate G1.

Interface:
  sentences(text)                  -> [sentence]       numbered "[n] ..." lines or a list; free text is refused (FreeTextRefused)
  split_clauses(sentence)          -> [piece]          the stage-4 splitter, unchanged (split_s4.py, sha256 pinned in CHAIN)
  pieces(sentence)                 -> [piece]          split_clauses if CHAIN["clause_split"], else [sentence]
  line_facts(line_text)            -> Counter          the atoms of one Facts line, whitespace removed
  reply_lines(reply)               -> {n: Counter}     the numbered lines of a reply's Facts block (text before "Statements:")
  reply_facts(reply)               -> Counter          every atom of a reply's Facts block
  sentence_facts([piece replies])  -> Counter          a sentence's line = the multiset sum of its pieces' line [1]
  gold_facts(fact strings)         -> Counter          a world's facts, whitespace removed
  load_program(path)               -> program          the kollektiv package, refused unless it is the pinned file
  derive_facts(facts, program)     -> Verdict          code only: clingo via philosophy_train.verdict, then philosophy_train.speak
Every failure is a named class; nothing becomes a default answer silently.
"""
import hashlib
import re
import runpy
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import split_s4  # noqa: E402  (frozen byte copy of vi-mcp-sr c6b56692 research/philosophy/qread3s4/split_s4.py)

CHAIN = {
    "version": "1.0",
    "design": "docs/READER_CHAIN.md revision 2 (2ab7e49d)",
    "reader": {
        "model": "Qwen/Qwen3-4B-GGUF",
        "file": "Qwen3-4B-Q8_0.gguf",
        "revision": "bc640142c66e1fdd12af0bd68f40445458f3869b",
        "gguf_sha256": "8c2f07f26af9747e41988551106f149b03eb9b5cb6df636027b6bf6278473300",
        "adapter_sha256": None,
        "prompt": "o0-five-examples",          # stage 1's system text with the SEVERAL sentence and the five examples, order o0
        "grammar": "make_qread3.grammar(1)",  # research/philosophy/qread3/make_qread3.py
        "server_build": "server-cuda-b12973",
        "request": {"temperature": 0, "seed": 0, "cache_prompt": False, "chat_template_kwargs": {"enable_thinking": False}},
    },
    "program": {"file": "kollektiv120.py", "sha256": "e5e6a546b87f30e71899c1db03bcef7ab7a127298d7f58a9ee31161a623621d9"},
    "splitter": {"file": "split_s4.py", "sha256": "ef9fe91e3e7064d85f4bf3c3d6dc5f047aed9ff581afd817fb162d6ff3fdd1b3"},
    "clause_split": False,   # decided by gate G1 (docs/READER_CHAIN.md §5); until then: one call per sentence
}

PREDICATES = ("author", "line", "closed", "peer_offers", "foreign", "unreviewed", "source", "verified")
ATOM = re.compile(r"\b(" + "|".join(PREDICATES) + r")\(([^()]*)\)")
NUMBERED = re.compile(r"^\[(\d+)\]\s*(.*)$", re.M)
FAILURES = ("void", "verdict_failed")


class FreeTextRefused(ValueError):
    """Version 1.0 reads numbered sentences or a list of sentences; free text is not split into sentences (§0 of the design note)."""


@dataclass
class Verdict:
    verdict: dict | None
    spoken: str | None
    failure: str | None
    facts: list = field(default_factory=list)
    chain: str = CHAIN["version"]


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sentences(text):
    """[sentence] from a list (each item stripped, empty items dropped) or from numbered lines "[1] ...", "[2] ..." in order.
    Anything else is free text and refused with a named reason."""
    if isinstance(text, list):
        return [s.strip() for s in text if isinstance(s, str) and s.strip()]
    lines = [x for x in text.strip().splitlines() if x.strip()]
    got = [NUMBERED.match(x.strip()) for x in lines]
    if not lines or not all(got):
        raise FreeTextRefused("free text: version 1.0 reads numbered sentences '[n] ...' or a list (docs/READER_CHAIN.md §0)")
    if [int(m.group(1)) for m in got] != list(range(1, len(got) + 1)):
        raise FreeTextRefused("numbered sentences must be [1], [2], ... in order without gaps")
    return [m.group(2).strip() for m in got]


def split_clauses(sentence):
    return split_s4.split(sentence)


def pieces(sentence):
    return split_clauses(sentence) if CHAIN["clause_split"] else [sentence]


def _atom(m):
    return f"{m.group(1)}({re.sub(r'\s', '', m.group(2))})"


def line_facts(line_text):
    return Counter(_atom(m) for m in ATOM.finditer(line_text))


def _facts_block(reply):
    return reply.split("Statements:")[0]


def reply_lines(reply):
    return {int(m.group(1)): line_facts(m.group(2)) for m in NUMBERED.finditer(_facts_block(reply))}


def reply_facts(reply):
    return Counter(_atom(m) for m in ATOM.finditer(_facts_block(reply)))


def sentence_facts(piece_replies):
    """a sentence's line: the multiset sum of line [1] of each piece's reply (an unsplit sentence has one piece)"""
    out = Counter()
    for r in piece_replies:
        out += reply_lines(r).get(1, Counter())
    return out


def gold_facts(fact_strings):
    return Counter(re.sub(r"\s", "", f) for f in fact_strings if f.strip())


def _philosophy_train():
    from clingo_object import philosophy_train
    return philosophy_train


def load_program(path):
    """the kollektiv package dict, refused unless the file is the pinned one"""
    if sha256_file(path) != CHAIN["program"]["sha256"]:
        raise SystemExit(f"refused: {Path(path).name} is not the pinned kollektiv package")
    ns = runpy.run_path(str(path))
    return [v for v in ns.values() if isinstance(v, dict) and "generator" in v][0]


def _tuples(facts):
    """atoms 'p(a,b)' -> ('p', 'a', 'b'), each once, in first-appearance order (a Counter keeps insertion order)"""
    out = []
    for atom in facts:
        m = re.match(r"^(\w+)\((.*)\)$", atom)
        out.append(tuple([m.group(1)] + m.group(2).split(",")))
    return list(dict.fromkeys(out))


def derive_facts(facts, program, void=None):
    """clingo decides from the facts. facts: Counter or list of atoms. void: a named reason the reading is unusable (then no solver
    call). A fact list the package rejects is the failure 'verdict_failed', never an answer."""
    if void:
        return Verdict(None, None, "void")
    tup = _tuples(facts)
    pt = _philosophy_train()
    try:
        v = pt.verdict(program, tup)
    except Exception:  # noqa: BLE001 - a rejected fact list is a named failure
        return Verdict(None, None, "verdict_failed", tup)
    return Verdict(v, pt.speak(program, v), None, tup)
