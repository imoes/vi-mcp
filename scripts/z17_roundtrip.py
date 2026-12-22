"""Z17 stage 2/3: arms, back-translator, mutations, negative control and scoring (PREREG_Z17 §3.3, §4; frozen ebcc8705 + Am. 1).

Pieces (all usable without a model; --dry replaces every model by a fixed fake):
- arm G: the clingo grammar (scripts/z17_grammar.py); arm T: per-predicate templates of the lexicon joined with "weil … und …" /
  "because … and …" without reordering, classical negation as "es ist nicht der Fall, dass …" / "it is not the case that …"
  (s(CASP)'s pattern, Arias et al. 2020 p. 67), entity classes as their own sentences;
- the back-translator: prompt (text + predicate signature with one-line English meanings + entity names; never the lexicon's words,
  never the grammar), a GBNF over the item's atoms, the parser, exact-set scoring;
- M1 (one leaf reason removed before rendering), M2 (default negation rendered as classical negation);
- N (one mechanical grammatical error injected into a G text) and the judge prompt with its GBNF;
- S0/S5 prompts (Map–Summarize, Alviano et al. KR 2026 p. 801).
Every model call: temperature 0, thinking off, NO max_tokens / n_predict, one request in flight, /slots read before.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import random
import re
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import z17_grammar as G  # noqa: E402

FACT_RX = re.compile(r"^(holds|because|because_not)\((.*)\)\.$")


def rng(seed: str) -> random.Random:
    return random.Random(int(hashlib.sha256(seed.encode()).hexdigest()[:16], 16))


# ── items ─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────

def entities(item: dict) -> list[str]:
    out = set()
    for t in item["target"]:
        out |= set(re.findall(r"[(,]([a-z]+)(?=[),])", t))
    preds = {re.match(r"-?([a-z_]+)\(", a.lstrip("-")).group(1) for a in item["answer_set"]}
    return sorted(out - preds)


def split_pair(inner: str) -> tuple[str, str]:
    depth = 0
    for i, ch in enumerate(inner):
        depth += ch == "("
        depth -= ch == ")"
        if ch == "," and depth == 0:
            return inner[:i], inner[i + 1:]
    raise ValueError(inner)


def structure(item: dict):
    holds = [t[6:-1] for t in item["target"] if t.startswith("holds(")]
    edges = [split_pair(t[8:-1]) for t in item["target"] if t.startswith("because(")]
    nedges = [split_pair(t[12:-1]) for t in item["target"] if t.startswith("because_not(")]
    return holds, edges, nedges


# ── arm T ─────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────

T_WORDS = {"de": {"because": "weil", "and": "und", "nd": "es nicht ableitbar ist, dass", "cneg": "es nicht der Fall ist, dass",
                  "cneg_main": "Es ist nicht der Fall, dass"},
           "en": {"because": "because", "and": "and", "nd": "it cannot be derived that", "cneg": "it is not the case that",
                  "cneg_main": "It is not the case that"}}


def t_clause(lex_by_pred: dict, atom: str, lang: str, main: bool) -> str:
    neg, p, args = G.parse_atom(atom)
    s = lex_by_pred[p]["templates"][lang].replace("{X}", args[0]).replace("{Y}", args[1] if len(args) > 1 else "")
    if neg:
        s = (T_WORDS[lang]["cneg_main"] if main else T_WORDS[lang]["cneg"]) + " " + s
    return s


def render_t(lex: dict, item: dict, lang: str) -> str:
    return " ".join(render_t_sentences(lex, item, lang))


def render_t_sentences(lex: dict, item: dict, lang: str) -> list[str]:
    by = {e["pred"]: e for e in lex["entries"]}
    holds, edges, nedges = structure(item)
    level = item["level"]
    derived = [a for a in holds if level.get(a, 0) > 0]
    shown = set(item["shown"])
    derived.sort(key=lambda a: (a not in shown, -level[a], a))
    reasons_of = {}
    for h, b in edges:
        reasons_of.setdefault(h, []).append(("pos", b))
    for h, n in nedges:
        reasons_of.setdefault(h, []).append(("nd", n))
    used = {b for _h, b in edges}
    classes = [a for a in holds if level.get(a, 0) == 0 and by[G.parse_atom(a)[1]]["kind"] == "noun" and a not in used]
    W = T_WORDS[lang]
    out = [t_clause(by, a, lang, True) for a in sorted(classes)]
    for h in derived:
        rs = sorted(reasons_of.get(h, []), key=lambda r: (r[0] == "nd", r[1]))
        parts = [t_clause(by, b, lang, False) if k == "pos" else W["nd"] + " " + t_clause(by, b, lang, False) for k, b in rs]
        body = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + f" {W['and']} " + parts[-1]
        out.append(t_clause(by, h, lang, True) + (", " if lang == "de" else " ") + W["because"] + " " + body)
    return [s[0].upper() + s[1:] + "." for s in out]


# ── back-translator ───────────────────────────────────────────────────────────────────────────────────────────────────────────────

def signature(lex: dict) -> list[str]:
    out = []
    for e in lex["entries"]:
        ar = 2 if e["kind"] == "verb" else 1
        args = "(X,Y)" if ar == 2 else "(X)"
        out.append(f"{e['pred']}{args}: {e['doc_en']}")
    return out


BT_SYSTEM = """You turn a text into logic facts. Write one fact per line and nothing else.
- holds(A).            for every statement the text makes, A an atom of the predicates below;
- because(H,B).        when the text says that H holds because of B (one line per reason);
- because_not(H,N).    when the text says that H holds because N cannot be derived (N is then not a statement of the text).
An atom is predicate(arguments) with the entity names given below, e.g. p(alpha) or r(alpha,beta). Write -p(alpha) when the text
says that alpha is NOT p (a plain negation, not "cannot be derived"). When the text calls an entity by a class noun with its name
(e.g. "the lamp alpha"), that states the class: holds(lamp(alpha)). Write every fact once."""


# v2 (stage-2 dev, after the pilot of 06.12.2026 20:00Z: the v1 reader left out reason statements and class nouns): an explicit
# procedure and one worked example with nonce words (no predicate of any lexicon), in German and English.
BT_SYSTEM_V2 = """You turn a text into logic facts. Write one fact per line and nothing else. Go through the text sentence by sentence:
1. Class nouns: whenever an entity is called by a class noun with its name ("the lamp alpha", "die Lampe alpha"), or a sentence says
   that it is one ("alpha is a lamp", "alpha eine Lampe ist"), write holds(lamp(alpha)). Do this for EVERY entity mentioned this way,
   also inside reasons and objects.
2. Statements: every claim of the text is a fact, the main claim of a sentence AND each of its reasons: write holds(A) for each.
3. Reasons: for "H because B and C" ("H, weil B und C") write because(H,B). and because(H,C). (one line per reason).
4. "because it cannot be derived that N" ("weil ... nicht ableitbar ist, dass N"): write because_not(H,N). and do NOT write holds(N).
5. A plain negation ("alpha is not p", "alpha ist nicht p", "kein") is the atom -p(alpha); it is a statement like any other.
An atom is predicate(arguments) with the predicates and entity names given below; the first argument is the subject.
Write every fact once.

Example (nonce words, not the predicates of the task). Predicates: blicket(X), dax(X), wug(X), gorps(X,Y).
Text: "The blicket alpha is dax, because the blicket beta gorps the blicket alpha and it cannot be derived that the blicket alpha is wug."
(German: "Das Blicket alpha ist dax, weil das Blicket beta das Blicket alpha gorpt und es nicht ableitbar ist, dass das Blicket alpha wug ist.")
Facts:
holds(blicket(alpha)).
holds(blicket(beta)).
holds(dax(alpha)).
holds(gorps(beta,alpha)).
because(dax(alpha),gorps(beta,alpha)).
because_not(dax(alpha),wug(alpha))."""

# v3 (Amendment 3): one sentence per call, the answer a rule; code expands it, so a reason cannot be listed without its edge and a
# "not derivable" atom cannot become a statement. v3e first lets the reader say the sentence in plain English: under the output grammar a
# reader that wants to copy a German word ("Rechnung") can be led into a predicate with the same first letters ("report") -- a hypothesis.
BT_SYSTEM_V3 = """You turn ONE sentence of a text into logic. You get the whole text as context and then the sentence. Write only what that sentence says:
1. A line "class lamp(alpha)." for every entity that the sentence calls by a class noun with its name ("the lamp alpha", "die Lampe alpha"),
   also inside reasons and objects.
2. A line "H <- B, C, not N." for the claim H of the sentence, with all its reasons after the arrow. A reason that holds is written as
   its atom; a reason "it cannot be derived that N" ("es nicht ableitbar ist, dass N") is written "not N". A claim without a reason
   is the line "H."
An atom is predicate(arguments) with the predicates and entity names given below, the arguments in the order of the meaning given there
(who does it comes first, also when the sentence is passive). A plain negation ("alpha is not p", "alpha ist nicht p", "kein") is -p(alpha).
Write every line once.

Example (nonce words, not the predicates of the task). Predicates: blicket(X), dax(X), wug(X), gorps(X,Y).
Sentence: "The blicket alpha is dax, because the blicket beta gorps the blicket alpha and it cannot be derived that the blicket alpha is wug."
(German: "Das Blicket alpha ist dax, weil das Blicket beta das Blicket alpha gorpt und es nicht ableitbar ist, dass das Blicket alpha wug ist.")
Answer:
class blicket(alpha).
class blicket(beta).
dax(alpha) <- gorps(beta,alpha), not wug(alpha)."""
BT_SYSTEM_V3E = BT_SYSTEM_V3.replace("""Write every line once.
""", """Write every line once.
Before these lines, write one line that starts with "# " and says the sentence in plain English.
""").replace("""Answer:
""", """Answer:
# The blicket alpha is dax because the blicket beta gorps the blicket alpha and it cannot be derived that the blicket alpha is wug.
""")

BT_VERSION = "v1"  # set by the driver (--bt-prompt); recorded in meta_start.json


def bt_messages(lex: dict, item: dict, text: str) -> list[dict]:
    user = ("Predicates (arguments; meaning):\n" + "\n".join(signature(lex)) + "\n\nEntity names: " + ", ".join(entities(item))
            + "\n\nText:\n" + text)
    system = BT_SYSTEM_V2 if BT_VERSION == "v2" else BT_SYSTEM
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def gbnf_bt(lex: dict, item: dict) -> str:
    un = [e["pred"] for e in lex["entries"] if e["kind"] != "verb"]
    bi = [e["pred"] for e in lex["entries"] if e["kind"] == "verb"]
    ents = entities(item)
    alt = lambda xs: " | ".join(json.dumps(x) for x in xs)
    return "\n".join([
        'root ::= fact ("\\n" fact)* "\\n"?',
        'fact ::= "holds(" atom ")." | "because(" atom "," atom ")." | "because_not(" atom "," atom ")."',
        'atom ::= "-"? ( un "(" ent ")" | bi "(" ent "," ent ")" )',
        f"un ::= {alt(un)}", f"bi ::= {alt(bi)}", f"ent ::= {alt(ents)}"])


def bt_messages_v3(lex: dict, item: dict, text: str, sentence: str) -> list[dict]:
    user = ("Predicates (arguments; meaning):\n" + "\n".join(signature(lex)) + "\n\nEntity names: " + ", ".join(entities(item))
            + "\n\nText:\n" + text + "\n\nSentence:\n" + sentence)
    return [{"role": "system", "content": BT_SYSTEM_V3E if BT_VERSION == "v3e" else BT_SYSTEM_V3}, {"role": "user", "content": user}]


def gbnf_bt_v3(lex: dict, item: dict) -> str:
    rest = gbnf_bt(lex, item).split("\n")[2:]  # atom, un, bi, ent
    return "\n".join([("root ::= \"# \" [^\\n]+ \"\\n\" lines" if BT_VERSION == "v3e" else "root ::= lines"),
                      'lines ::= line ("\\n" line)* "\\n"?',
                      'line ::= "class " un "(" ent ")." | atom (" <- " lit (", " lit)*)? "."',
                      'lit ::= "not "? atom'] + rest)


ATOM = r"-?[a-z_]+\([a-z]+(?:,[a-z]+)?\)"
RULE_RX = re.compile(rf"^({ATOM})(?: <- ((?:not )?{ATOM}(?:, (?:not )?{ATOM})*))?\.$")


def expand(text: str) -> tuple[set, list]:
    """A v3 answer -> (facts in the vocabulary of the target, lines that are neither a rule nor a class nor the "# " line)."""
    facts, bad = set(), []
    for line in (x.strip() for x in (text or "").split("\n")):
        if not line or line.startswith("# "):
            continue
        m = RULE_RX.match(line.removeprefix("class "))
        if not m:
            bad.append(line)
            continue
        h = m.group(1)
        facts.add(f"holds({h}).")
        for lit in re.findall(rf"(?:not )?{ATOM}", m.group(2) or ""):
            if lit.startswith("not "):
                facts.add(f"because_not({h},{lit[4:]}).")
            else:
                facts |= {f"because({h},{lit}).", f"holds({lit})."}
    return facts, bad


def as_rules(target: set) -> str:
    """The v3 answer that expands to a target (selftest, --dry)."""
    body, heads = {}, [f[6:-2] for f in sorted(target) if f.startswith("holds(")]
    for f in sorted(target):
        m = CLOSE_RX.match(f)
        if m:
            body.setdefault(m.group(2), []).append(("not " if m.group(1) == "because_not" else "") + m.group(3))
    return "\n".join(h + (" <- " + ", ".join(body[h]) if h in body else "") + "." for h in heads)


def parse_bt(text: str) -> tuple[set, list]:
    facts, bad = set(), []
    for line in (text or "").splitlines():
        line = line.strip().replace(" ", "")
        if not line:
            continue
        (facts.add if FACT_RX.match(line) else bad.append)(line)
    return facts, bad


CLOSE_RX = re.compile(r"^(because|because_not)\((-?[a-z_]+\([a-z,]+\)),(-?[a-z_]+\([a-z,]+\))\)\.$")


def close(got: set) -> set:
    """Reader closure (proposed, not yet a measure): "H because B" asserts H and B; "H because N cannot be derived" asserts H."""
    out = set(got)
    for f in got:
        m = CLOSE_RX.match(f)
        if m:
            out.add(f"holds({m.group(2)}).")
            if m.group(1) == "because":
                out.add(f"holds({m.group(3)}).")
    return out


def target_set(item: dict) -> set:
    return {t + "." for t in item["target"]}


def score(expected: set, got: set) -> dict:
    return {"exact": expected == got, "missing": sorted(expected - got), "extra": sorted(got - expected)}


# ── M1, M2 (mutated items, rendered by the grammar) ───────────────────────────────────────────────────────────────────────────────

def m1_item(item: dict, rnd: random.Random):
    """Remove one leaf reason B of H (a fact, used once, not a class atom, H keeps another reason): the target loses holds(B) and
    because(H,B). None if the item has no such edge."""
    holds, edges, nedges = structure(item)
    level = item["level"]
    uses = {}
    for h, b in edges:
        uses[b] = uses.get(b, 0) + 1
    n_reasons = {}
    for h, _b in edges + nedges:
        n_reasons[h] = n_reasons.get(h, 0) + 1
    named = set(entities(item))
    def named_elsewhere(b):  # every entity of B still occurs in another target atom, so its class atom keeps a token
        rest = [a for a in holds if a != b]
        return all(any(re.search(rf"[(,]{x}[),]", a) and not (G.parse_atom(a)[1] in CLASS_PREDS) for a in rest)
                   for x in G.parse_atom(b)[2])
    cands = [(h, b) for h, b in edges if level.get(b, 0) == 0 and uses[b] == 1 and n_reasons[h] >= 2
             and not (G.parse_atom(b)[1] in CLASS_PREDS and G.parse_atom(b)[2][0] in named) and named_elsewhere(b)]
    if not cands:
        return None
    h, b = rnd.choice(sorted(cands))
    drop = {f"holds({b})", f"because({h},{b})"}
    return dict(item, target=[t for t in item["target"] if t not in drop], m1_removed=sorted(drop))


def m2_item(item: dict):
    """Default negation rendered as classical: because_not(H,N) -> because(H,-N) + holds(-N). None without default negation."""
    holds, edges, nedges = structure(item)
    if not nedges:
        return None
    h, n = nedges[0]
    t = [x for x in item["target"] if x != f"because_not({h},{n})"] + [f"because({h},-{n})", f"holds(-{n})"]
    return dict(item, target=sorted(t), m2_swapped=[h, n])


CLASS_PREDS: set = set()


# ── N (mechanical errors) and the judge ───────────────────────────────────────────────────────────────────────────────────────────

# English verbs whose past tense equals the base form (a closed list of common irregular verbs)
ZERO_PAST = {"read", "set", "put", "cut", "hit", "let", "shut", "quit", "split", "spread", "cost", "hurt", "bet", "burst", "cast",
             "upset", "broadcast", "forecast", "thrust", "shed", "slit", "rid", "beat", "bid", "fit", "knit", "wed", "sweat"}


# German prepositions that take dative or accusative, and the others of the fragment
TWO_WAY = {"an", "auf", "hinter", "in", "neben", "über", "unter", "vor", "zwischen", "bei", "von", "zu", "mit", "aus", "nach", "für", "und"}


def inject_error(text: str, lang: str, lex: dict, rnd: random.Random):
    """One grammatical error, of a type applicable to the text. Returns (text, type) or None."""
    by = {e["pred"]: e for e in lex["entries"]}
    opts = []
    if lang == "de":
        # v3 (Amendment 3): only an object without a preposition ("wartet auf dem Rechner" is correct German), and dem -> den only
        # before a noun that is no dative plural ("den Praktikanten" would be one)
        dat_pl = {e["de"]["dat_pl"] for e in lex["entries"] if e["kind"] == "noun"}
        preps = {e["de"]["prep"] for e in lex["entries"] if e["kind"] == "verb"} | TWO_WAY
        for m in re.finditer(r"(\S+) (dem|den) (\S+)", text):
            if m.group(1).lower() not in preps and not (m.group(2) == "dem" and m.group(3) in dat_pl):
                new = "den" if m.group(2) == "dem" else "dem"
                opts.append(("case_article", lambda s, a=m.start(2), b=m.end(2), new=new: s[:a] + new + s[b:]))
                break
        # verb second in a "weil" clause: the clause's final finite verb (a lexicon form, glued prefix included, or "ist") is moved
        # behind the subject NP; the clause runs to the next comma or full stop and contains no "und" (v2: v1 could cut at "und")
        fins = sorted({e["de"]["prefix"] + e["de"]["pres_3sg"] for e in lex["entries"] if e["kind"] == "verb"} | {"ist"}, key=len, reverse=True)
        fin_alt = "|".join(re.escape(f) for f in fins)
        m = re.search(rf", weil ((?:der|die|das) \S+ [a-z]+) ((?:(?! und )[^.,])+?) ({fin_alt})([.,])", text)
        if m:
            opts.append(("verb_position", lambda s, m=m: s.replace(m.group(0), f", weil {m.group(1)} {m.group(3)} {m.group(2)}{m.group(4)}", 1)))
        if " ist " in text:
            opts.append(("agreement", lambda s: s.replace(" ist ", " sind ", 1)))
        for e in lex["entries"]:
            if e["kind"] == "verb" and e["de"]["prefix"]:
                pre, fin = e["de"]["prefix"], e["de"]["pres_3sg"]
                if re.search(rf" {fin} .*? {pre}[,.]", text):
                    opts.append(("separable_prefix", lambda s, pre=pre, fin=fin: re.sub(rf" {fin} (.*?) {pre}([,.])", rf" {pre}{fin} \1\2", s, 1)))
    else:
        if " is " in text:
            opts.append(("agreement", lambda s: s.replace(" is ", " are ", 1)))
        for e in lex["entries"]:
            # v2: no swap when the base form is also the past tense ("read", "set up"): "X read Y" is grammatical past
            if e["kind"] == "verb" and f" {e['en']['pres_3sg']} " in text and e["en"]["base"].split()[0] not in ZERO_PAST:
                v, b = e["en"]["pres_3sg"], e["en"]["base"]
                opts.append(("agreement", lambda s, v=v, b=b: s.replace(f" {v} ", f" {b} ", 1)))
        if re.search(r" an ", text):
            opts.append(("article", lambda s: s.replace(" an ", " a ", 1)))
        if re.search(r" a ", text):
            opts.append(("article", lambda s: s.replace(" a ", " an ", 1)))
        if " does not " in text:
            opts.append(("word_order", lambda s: s.replace(" does not ", " not does ", 1)))
    if not opts:
        return None
    kind, f = rnd.choice(opts)
    new = f(text)
    return (new, kind) if new != text else None


JUDGE_SYSTEM = {"de": """Du prüfst, ob ein deutscher Text grammatisch korrekt ist: Rechtschreibung, Kasus, Kongruenz, Artikel, Wortstellung,
Verbformen, Zeichensetzung. Der Inhalt darf seltsam sein; bewerte nur die Grammatik. Antworte genau mit "ja" oder mit "nein: " und der
Fehlerklasse.""",
                "en": """You check whether an English text is grammatical: spelling, agreement, articles, word order, verb forms, punctuation.
The content may be odd; judge only the grammar. Answer exactly "yes" or "no: " followed by the error class."""}
JUDGE_GBNF = {"de": 'root ::= "ja" | "nein: " cls\ncls ::= "Kasus" | "Kongruenz" | "Artikel" | "Wortstellung" | "Verbform" | "Zeichensetzung" | "Rechtschreibung" | "sonstiges"',
              "en": 'root ::= "yes" | "no: " cls\ncls ::= "agreement" | "article" | "word order" | "verb form" | "punctuation" | "spelling" | "other"'}


# v2 (stage-2 dev, after the pilot: the v1 judge passed 5/10 German and 4/10 English injected errors): a checklist of standard grammar
# checks, applied to every clause. The categories are general German/English grammar, not a list of the injected errors.
JUDGE_SYSTEM_V2 = {"de": """Du prüfst, ob ein deutscher Text grammatisch korrekt ist. Der Inhalt darf seltsam sein; bewerte nur die Grammatik.
Prüfe jeden Haupt- und Nebensatz einzeln:
- Kongruenz: stimmt das finite Verb in Person und Numerus mit dem Subjekt überein?
- Kasus: steht jedes Objekt im Kasus, den das Verb oder die Präposition verlangt (z. B. danken + Dativ, für + Akkusativ)?
- Artikel und Adjektivendungen: passen Genus, Numerus und Kasus?
- Wortstellung: Verbzweit im Hauptsatz, Verbletzt im Nebensatz nach "weil" und "dass"; trennbare Verben im Nebensatz zusammen.
- Zeichensetzung und Rechtschreibung.
Ein einziger Fehler macht den Text ungrammatisch. Antworte genau mit "ja" oder mit "nein: " und der Fehlerklasse.""",
                   "en": """You check whether an English text is grammatical. The content may be odd; judge only the grammar.
Check every main and subordinate clause on its own:
- agreement: does the finite verb agree with its subject in person and number?
- articles: "a" before a consonant sound, "an" before a vowel sound;
- word order and verb forms ("does not" + base form);
- punctuation and spelling.
A single error makes the text ungrammatical. Answer exactly "yes" or "no: " followed by the error class."""}

JUDGE_VERSION = "v1"  # set by the driver (--judge); v1 whole text, v2 whole text with the checklist, v2s each sentence with the checklist


def sentences(text: str) -> list[str]:
    """Split at a full stop followed by a space (the grammar's and arm T's sentence end; names and words contain no full stop)."""
    return [s if s.endswith(".") else s + "." for s in (x.strip() for x in re.split(r"(?<=\.)\s+", text or "")) if s]


def judge_messages(text: str, lang: str) -> list[dict]:
    system = JUDGE_SYSTEM_V2[lang] if JUDGE_VERSION in ("v2", "v2s") else JUDGE_SYSTEM[lang]
    return [{"role": "system", "content": system}, {"role": "user", "content": text}]


S0_USER = {"de": "Schreibe einen kurzen deutschen Text, der genau die folgenden Fakten und Begründungen ausdrückt, nicht mehr und nicht weniger. "
                 "holds(A) heißt: A gilt; because(H,B): H gilt, weil B gilt; because_not(H,N): H gilt, weil N nicht ableitbar ist; "
                 "-p(x) heißt: x ist nicht p.\n\n",
           "en": "Write a short English text that states exactly the following facts and reasons, nothing more and nothing less. "
                 "holds(A) means A holds; because(H,B): H holds because B holds; because_not(H,N): H holds because N cannot be derived; "
                 "-p(x) means x is not p.\n\n"}
S5_USER = {"de": "Formuliere den folgenden Text als flüssiges Deutsch. Behalte jede Aussage und jede Begründung, füge nichts hinzu, "
                 "lass nichts weg und behalte alle Namen.\n\n",
           "en": "Rewrite the following text as fluent English. Keep every statement and every reason, add nothing, leave nothing out and "
                 "keep all names.\n\n"}


def s0_messages(lex: dict, item: dict, lang: str) -> list[dict]:
    sig = "\n".join(signature(lex))
    return [{"role": "user", "content": S0_USER[lang] + "Predicates:\n" + sig + "\n\nFacts:\n" + "\n".join(sorted(item["target"]))}]


def s5_messages(t_text: str, lang: str) -> list[dict]:
    return [{"role": "user", "content": S5_USER[lang] + t_text}]


# ── model client ──────────────────────────────────────────────────────────────────────────────────────────────────────────────────

class StopWindow(Exception):
    """The booked window ends: no new request (PREREG_Z17 §6; the coordinator's hard stop)."""


def iso_ts(s: str) -> float:
    import calendar
    return calendar.timegm(time.strptime(s, "%Y-%m-%dT%H:%M:%SZ"))


LOOP = re.compile(r"(.{20,200}?)\1\1", re.S)


def guard_bt3(text: str):
    """Stop reason for a v3 reader stream: the corruption pattern, the same 20 to 200 characters three times running, or guard_bt."""
    if ARM_CORRUPT.search(text):
        return "corrupt_pattern"
    return "loop" if LOOP.search(text[-900:]) else guard_bt(text)


def guard_bt(text: str, run: int = 30):
    """Stop reason for a back-translator stream: `run` complete lines in a row that add no new fact (a loop; the score is a set, so
    repeats add nothing). Single repeats are allowed: a reader may name an entity's class again in every sentence. None = go on."""
    seen, since_new = set(), 0
    for l in (x.strip() for x in text.split("\n")[:-1]):
        if not l:
            continue
        since_new = since_new + 1 if l in seen else 0
        seen.add(l)
        if since_new >= run:
            return "no_new_fact_in_%d_lines" % run
    return None


ARM_CORRUPT = re.compile(r"(.)\1{19,}|333")


def guard_arm(text: str):
    """Stop reason for a free-text arm stream (S0/S5): the corruption pattern, or one complete line (over 20 characters) a third time."""
    if ARM_CORRUPT.search(text):
        return "corrupt_pattern"
    lines = [l.strip() for l in text.split("\n")[:-1] if len(l.strip()) > 20]
    return "repeated_line" if any(lines.count(l) >= 3 for l in set(lines)) else None


def draft(reply: dict):
    """[tokens generated, tokens drafted, drafts accepted] of a finished llama.cpp reply, None without timings. The draft length of a
    server (MTP n-max) is in no API field; these counts are the only trace of it that a reply carries."""
    t = reply.get("timings")
    return [t.get("predicted_n"), t.get("draft_n", 0), t.get("draft_n_accepted", 0)] if t else None


YES, NO = {"de": "ja", "en": "yes"}, {"de": "nein", "en": "no"}


def judge_score(top: list, lang: str):
    """log P(no) - log P(yes) of the judge's first token, from the top tokens [(token, logprob)] before the grammar is applied; higher
    = more likely ungrammatical. A side that is not among them counts as the least likely listed token; None if neither is."""
    def side(word):
        ps = [lp for t, lp in top if t.strip() and word.startswith(t.strip().lower())]
        return math.log(sum(map(math.exp, ps))) if ps else None
    yes, no = side(YES[lang]), side(NO[lang])
    if yes is None and no is None:
        return None
    floor = min(lp for _t, lp in top)
    return round((floor if no is None else no) - (floor if yes is None else yes), 4)


def client(base: str, stop_at: float | None = None, hard_stop: float | None = None, timeout: float = 600, guard=None, logprobs: int = 0):
    """(messages, grammar) -> dict. Temperature 0, thinking off, NO token cap, grammar per request. Before a request: /slots is read
    and the call waits (at most 120 s) while two or more slots are busy. No request starts after stop_at; a request's timeout never
    reaches past hard_stop (a timeout is a wall-clock limit, not a token cap)."""
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    url = base.rstrip("/") + "/v1/chat/completions"

    def slots_busy() -> int:
        try:
            s = json.load(opener.open(base.rstrip("/") + "/slots", timeout=10))
            return sum(1 for x in s if x.get("is_processing"))
        except Exception:
            return -1

    def call(messages, grammar):
        if stop_at and time.time() >= stop_at:
            raise StopWindow()
        t0 = time.monotonic()
        busy = slots_busy()
        while busy > 1 and time.monotonic() - t0 < 120:
            time.sleep(2)
            busy = slots_busy()
        if stop_at and time.time() >= stop_at:
            raise StopWindow()
        to = timeout if not hard_stop else max(5.0, min(timeout, hard_stop - time.time()))
        body = {"messages": messages, "temperature": 0, "chat_template_kwargs": {"enable_thinking": False}}
        if grammar:
            body["grammar"] = grammar
        if logprobs:
            body.update({"logprobs": True, "top_logprobs": logprobs})
        t = time.monotonic()
        if guard is None:
            req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
            r = json.load(opener.open(req, timeout=to))
            c = r["choices"][0]
            toks = (c.get("logprobs") or {}).get("content") or []
            if logprobs and (not toks or any(x.get("logprob") is None for x in toks)):
                raise RuntimeError("null or missing logprob")  # NaN logits, or a server that does not send them
            top = [(x["token"], x["logprob"]) for x in toks[0].get("top_logprobs") or []] if toks else None
            return {"top": top, "text": c["message"].get("content") or "", "finish": c.get("finish_reason"), "s": round(time.monotonic() - t, 3),
                    "usage": r.get("usage"), "draft": draft(r), "slots_busy_before": busy, "wait_s": round(t - t0, 3)}
        # streamed: the guard reads the text as it grows and ends the request on a protocol violation (closing the connection
        # ends the generation on the server); a content rule, not a length limit
        body["stream"] = True
        req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
        text, finish, usage, drafted, stopped = "", None, None, None, None
        resp = opener.open(req, timeout=to)
        try:
            for raw in resp:
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                ev = json.loads(data)
                usage = ev.get("usage") or usage
                drafted = draft(ev) or drafted
                for ch in ev.get("choices") or []:
                    if logprobs and any(x.get("logprob") is None for x in (ch.get("logprobs") or {}).get("content") or []):
                        raise RuntimeError("null logprob")  # NaN logits
                    text += (ch.get("delta") or {}).get("content") or ""
                    finish = ch.get("finish_reason") or finish
                stopped = guard(text)
                if stopped:
                    finish = "guard:" + stopped
                    break
        finally:
            resp.close()
        return {"text": text, "finish": finish, "s": round(time.monotonic() - t, 3), "usage": usage, "draft": drafted, "slots_busy_before": busy,
                "wait_s": round(t - t0, 3), "guard": stopped}
    return call


PROBE = [{"role": "user", "content": "Reply with the single word OK."}]


def health(base: str, stop_at: float | None = None, hard_stop: float | None = None, timeout: float = 120) -> str:
    """"ok", or the reason the server must not be used. A probe WITHOUT a grammar and with logprobs: a server whose logits are all NaN
    still writes grammar-valid text under a grammar, so a scored reader or judge reply cannot show the fault; a null logprob does.
    Ends at the first sign of a fault (closing the connection ends the generation); the timeout is wall clock, no token cap."""
    if stop_at and time.time() >= stop_at:
        raise StopWindow()
    to = timeout if not hard_stop else max(5.0, min(timeout, hard_stop - time.time()))
    body = {"messages": PROBE, "temperature": 0, "chat_template_kwargs": {"enable_thinking": False}, "stream": True,
            "cache_prompt": False, "logprobs": True, "top_logprobs": 1}
    req = urllib.request.Request(base.rstrip("/") + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
    text, seen, end = "", 0, time.monotonic() + to
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=to) as resp:
            for raw in resp:
                if time.monotonic() > end:
                    return "probe_timeout"
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:") or line[5:].strip() == "[DONE]":
                    continue
                for ch in json.loads(line[5:]).get("choices") or []:
                    text += (ch.get("delta") or {}).get("content") or ""
                    for tok in (ch.get("logprobs") or {}).get("content") or []:
                        seen += 1
                        if tok.get("logprob") is None:
                            return "null_logprob"
                if ARM_CORRUPT.search(text):
                    return "corrupt_pattern"
    except Exception as e:  # no answer is not a healthy answer
        return f"probe_error {type(e).__name__}: {str(e)[:120]}"
    if not seen:
        return "no_logprobs"
    return "ok" if text.strip().rstrip(".").upper() == "OK" else "wrong_answer"


def fake_reader(expected_of):
    """--dry: returns exactly the given set (to test the scoring), as text lines."""
    def call(messages, grammar, _exp=expected_of):
        return {"text": "\n".join(sorted(_exp())), "finish": "dry", "s": 0.0, "usage": None}
    return call


# ── selftest (no model) ───────────────────────────────────────────────────────────────────────────────────────────────────────────

def derived_atoms(item: dict) -> set:
    """Atoms with a positive level in the item (each gets one sentence in G and in T)."""
    return {a for a, l in item["level"].items() if l > 0}


def selftest(lex: dict, items: list[dict]) -> dict:
    global CLASS_PREDS
    CLASS_PREDS = {e["pred"] for e in lex["entries"] if e["kind"] == "noun"}
    rnd = rng("z17/selftest-rt")
    out = {"items": len(items), "t_rendered": 0, "gbnf_lines_ok": 0, "parse_roundtrip_exact": 0, "m1_eligible": 0, "m2_eligible": 0,
           "m1_render_ok": 0, "m2_render_ok": 0, "n_injected": {"de": {}, "en": {}}, "n_none": {"de": 0, "en": 0},
           "closure_identity_gold": 0, "closure_identity_m1": 0, "closure_identity_m2": 0,
           "split_lossless": 0, "split_g_eq_derived": 0, "split_n_eq_g": 0, "split_t_eq_renderer": 0, "split_texts": 0}
    # closure on fixed cases (Amendment 2): because => holds of both atoms; because_not => holds of the head only, nothing about N
    assert close({"because(p(a),q(a))."}) == {"because(p(a),q(a)).", "holds(p(a)).", "holds(q(a))."}
    assert close({"because(p(a),-q(a))."}) == {"because(p(a),-q(a)).", "holds(p(a)).", "holds(-q(a))."}
    assert close({"because_not(p(a),q(a))."}) == {"because_not(p(a),q(a)).", "holds(p(a))."}
    assert close({"holds(p(a)).", "because_not(r(a,b),q(b))."}) == {"holds(p(a)).", "because_not(r(a,b),q(b)).", "holds(r(a,b))."}
    assert close(set()) == set()
    assert sentences("A b, weil c. D e.") == ["A b, weil c.", "D e."] and sentences("") == []
    base = G.lexicon_facts(lex)
    gbnf_line = re.compile(r'^(holds|because|because_not)\(-?[a-z_]+\([a-z]+(,[a-z]+)?\)(,-?[a-z_]+\([a-z]+(,[a-z]+)?\))?\)\.$')
    for it in items:
        for lang in ("de", "en"):
            out["t_rendered"] += int(bool(render_t(lex, it, lang)))
        exp = target_set(it)
        out["gbnf_lines_ok"] += int(all(gbnf_line.match(x) for x in exp))
        got, bad = parse_bt("\n".join(sorted(exp)))
        out["parse_roundtrip_exact"] += int(score(exp, got)["exact"] and not bad)
        out["closure_identity_gold"] += int(close(exp) == exp)
        assert expand(as_rules(exp)) == (exp, [])
        m1 = m1_item(it, rnd)
        if m1:
            out["closure_identity_m1"] += int(close(target_set(m1)) == target_set(m1))
        if m2_item(it):
            out["closure_identity_m2"] += int(close(target_set(m2_item(it))) == target_set(m2_item(it)))
        if m1:
            out["m1_eligible"] += 1
            out["m1_render_ok"] += int(all(G.solve_item(l, base + "\n" + G.item_facts(m1)) for l in ("de", "en")))
        m2 = m2_item(it)
        if m2:
            out["m2_eligible"] += 1
            out["m2_render_ok"] += int(all(G.solve_item(l, base + "\n" + G.item_facts(m2)) for l in ("de", "en")))
        for lang in ("de", "en"):
            text = G.print_text(G.solve_item(lang, base + "\n" + G.item_facts(it))[0])
            r = inject_error(text, lang, lex, rnd)
            # the sentence split (judge unit v2s): lossless, one sentence per derived target atom for G and T, N keeps G's count
            nd = sum(1 for x in it["target"] if x.startswith("holds(") and x[6:-1] in derived_atoms(it))
            t_text = render_t(lex, it, lang)
            out["split_texts"] += 1
            out["split_lossless"] += int(" ".join(sentences(text)) == text and " ".join(sentences(t_text)) == t_text)
            out["split_g_eq_derived"] += int(len(sentences(text)) == nd)
            out["split_t_eq_renderer"] += int(sentences(t_text) == render_t_sentences(lex, it, lang))
            out["split_n_eq_g"] += int(r is None or len(sentences(r[0])) == len(sentences(text)))
            if r:
                out["n_injected"][lang][r[1]] = out["n_injected"][lang].get(r[1], 0) + 1
            else:
                out["n_none"][lang] += 1
    return out


def main():
    cmd, lexf, itemsf = sys.argv[1:4]
    lex = json.load(open(lexf, encoding="utf-8"))
    items = [json.loads(l) for l in open(itemsf, encoding="utf-8") if l.strip()]
    global CLASS_PREDS
    CLASS_PREDS = {e["pred"] for e in lex["entries"] if e["kind"] == "noun"}
    if cmd == "selftest":
        print(json.dumps(selftest(lex, items)))
    elif cmd == "show":
        it = items[int(sys.argv[4])]
        base = G.lexicon_facts(lex)
        rnd = rng("z17/show")
        for lang in ("de", "en"):
            g = G.print_text(G.solve_item(lang, base + "\n" + G.item_facts(it))[0])
            print(f"[G {lang}]", g)
            print(f"[T {lang}]", render_t(lex, it, lang))
            print(f"[N {lang}]", inject_error(g, lang, lex, rnd))
        m1 = m1_item(it, rnd)
        if m1:
            print("[M1 removed]", m1["m1_removed"], "|", G.print_text(G.solve_item("de", base + "\n" + G.item_facts(m1))[0]))
        m2 = m2_item(it)
        if m2:
            print("[M2]", G.print_text(G.solve_item("de", base + "\n" + G.item_facts(m2))[0]))
        print("[BT prompt]", json.dumps(bt_messages(lex, it, "<text>"), ensure_ascii=False)[:600])
        print("[GBNF]", gbnf_bt(lex, it)[:400])


if __name__ == "__main__":
    main()
