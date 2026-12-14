"""qread3 stage 4 (PREREG_qread3_stage4): the clause splitter. Pure code, no model, no knowledge of the facts.

split(text) -> list of pieces; split_traced(text) -> (pieces, sorted names of the rules that fired). A piece is a clause of the sentence made
to stand alone by surface rules; a sentence the rules cannot split safely is returned unchanged as [text]. Nothing is invented: every word of
a piece comes from the sentence (a copied subject, a statement name put in for a pronoun or for "which", a capital letter and a final period
are the only changes).

Rules, in order, on the sentence without its final period (PREREG_qread3_stage4, "The splitter"):
  R1 split at "; ".
  R2 split at the clause connectors ", and ", ", while ", ", whereas ", ", but ", and at the commas of a list "A, B, and C" (a list item that
     starts with a verb-like word gets the first item's subject, R5).
  R3 split at a bare " and " whose right side starts with a verb-like word or a determiner (never an identifier).
  R4 split at ", which " when the word before is a statement name; "which" becomes that name.
  R5 subject copy for a right side that starts with a verb-like word: the left clause's words up to and including its first identifier, if
     at most SUBJ_WORDS words; if the right side's first word occurs in the left clause, the left clause's words before it (head repetition).
  R6 in a piece that names no statement, "it"/"its" become the last statement name before the piece ("its" -> "<name>'s").
A split is kept only if:
  G1 each side has at least MIN_WORDS words, and the right side at least MIN_OWN words of its own before a copied subject;
  G2 each side names a statement or holds a pronoun R6 can resolve;
  G3 a right side starting with a preposition is never split off;
  G4 a right side that needs a subject (R5) and finds none is not split off;
  G5 a right side starting with "the/its/a passage" that names no source is not split off (`verified` is one fact in the definition).
Noun-phrase coordination ("w and z each ...", "from both fam_a and fam_b") is not distributed: such a piece keeps its facts.
"""
import re

NAMED = re.compile(r"(?<![\w-])(s[1-9][0-9]?|fam_[a-z]{1,12}|(?:url|doc)_[a-z]{1,12}|[v-z])(?![\w-])")
STMT = re.compile(r"(?<![\w-])s[1-9][0-9]?(?![\w-])")
PRON = re.compile(r"(?<![\w-])(it|its|It|Its)(?![\w-])")
SOURCE = re.compile(r"(?<![\w-])(?:url|doc)_[a-z]{1,12}(?![\w-])")
MIN_WORDS, MIN_OWN, SUBJ_WORDS = 3, 2, 4
CLAUSE = (", and ", ", while ", ", whereas ", ", but ")
DETS = {"the", "a", "an", "another", "all", "both", "each", "every", "any", "no", "this", "that", "these", "those", "their", "its", "other",
        "web", "rag", "statement"}
PREPS = {"for", "against", "from", "through", "about", "to", "with", "by", "in", "on", "of", "at", "via", "under"}
RULES = ("R1", "R2", "R3", "R4", "R5", "R6")


def _words(s):
    return s.split()


def _first(s):
    w = _words(s)
    return w[0].lower().strip(",") if w else ""


def _kind(right):
    """'id' (starts with an identifier), 'prep', 'det' (a clause with its own subject), 'verb' (anything else)"""
    f = _first(right)
    if NAMED.fullmatch(f) or f == "instance":
        return "id"
    if f in PREPS:
        return "prep"
    if f in DETS:
        return "det"
    return "verb"


def _subject(left):
    m = NAMED.search(left)
    if not m:
        return None
    subj = left[:m.end()]
    return subj if len(_words(subj)) <= SUBJ_WORDS else None


def _has_stmt(piece, before):
    return bool(STMT.search(piece)) or (bool(PRON.search(piece)) and bool(STMT.search(before)))


def _ok(left, right, before):
    return (len(_words(left)) >= MIN_WORDS and len(_words(right)) >= MIN_WORDS
            and _has_stmt(left, before) and _has_stmt(right, before + " " + left))


def _split_at(part, before, seps, bare_and, rule, fired):
    """split part at the first separator that passes the guards; recurse on both sides"""
    for sep in seps:
        start = 0
        while True:
            i = part.find(sep, start)
            if i < 0:
                break
            left, right = part[:i], part[i + len(sep):]
            start = i + 1
            if len(_words(right)) < MIN_OWN:
                continue  # G1: the right side's own words, before any copied subject ("found and checked" stays one)
            kind = _kind(right)
            if re.match(r"(the|its|a) passage\b", right, re.I) and not SOURCE.search(right):
                continue  # G5
            if kind == "prep":
                continue  # G3
            if bare_and and kind == "id":
                continue  # R3: never before an identifier
            copied = False
            low = [w.lower() for w in _words(left)]
            if kind == "verb" and _first(right) in low:
                right = " ".join(_words(left)[:low.index(_first(right))] + [right])
                copied = True
            elif kind == "verb":
                subj = _subject(left)
                if subj is None:
                    continue  # G4
                right = subj + " " + right
                copied = True
            if not _ok(left, right, before):
                continue  # G1, G2
            fired.add(rule)
            if copied:
                fired.add("R5")
            return (_split_at(left, before, seps, bare_and, rule, fired)
                    + _split_at(right, before + " " + left, seps, bare_and, rule, fired))
    return [part]


def _which(part, before, fired):
    m = re.search(r", which ", part)
    if not m:
        return [part]
    left, right = part[:m.start()], part[m.end():]
    last = list(NAMED.finditer(left))
    if not last or not STMT.fullmatch(last[-1].group(0)):
        return [part]
    right = last[-1].group(0) + " " + right
    if not _ok(left, right, before):
        return [part]
    fired.add("R4")
    return [left] + _which(right, before + " " + left, fired)


def _list_commas(part, fired):
    """'A, B, and C' -> 'A', 'B, and C' when every comma item passes the guards (the ', and ' split follows in R2)"""
    if ", and " not in part:
        return [part]
    head, tail = part.rsplit(", and ", 1)
    items = head.split(", ")
    if len(items) < 2:
        return [part]
    subj = _subject(items[0])
    out, copied = [items[0]], False
    for x in items[1:]:
        if _kind(x) == "verb":
            if subj is None:
                return [part]
            x, copied = subj + " " + x, True
        out.append(x)
    seen = ""
    for x in out:
        if len(_words(x)) < MIN_WORDS or not _has_stmt(x, seen):
            return [part]
        seen += " " + x
    fired.add("R2")
    if copied:
        fired.add("R5")
    return out[:-1] + [out[-1] + ", and " + tail]


def _resolve(piece, before, fired):
    if STMT.search(piece):
        return piece
    names = STMT.findall(before)
    if not names or not PRON.search(piece):
        return piece
    fired.add("R6")
    name = names[-1]
    return PRON.sub(lambda m: name + "'s" if m.group(1).lower() == "its" else name, piece)


def _finish(piece):
    piece = piece.strip().rstrip(".").strip()
    first = piece.split()[0] if piece.split() else ""
    if NAMED.fullmatch(re.sub(r"('s)?[,;:]?$", "", first)):
        return piece + "."
    return piece[:1].upper() + piece[1:] + "."


def split_traced(text):
    """(the pieces of one sentence in order, the sorted rules that fired); an unsplit sentence gives ([text], [])"""
    fired = set()
    body = text.strip()
    body = body[:-1] if body.endswith(".") else body
    parts = body.split("; ")
    if len(parts) > 1:
        if any(not _has_stmt(p, "") and not PRON.search(p) for p in parts) or any(len(_words(p)) < MIN_WORDS for p in parts):
            parts = [body]
        else:
            fired.add("R1")
    out, before = [], ""
    for p in parts:
        for q in _list_commas(p, fired):
            for r in _split_at(q, before, CLAUSE, False, "R2", fired):
                for s in _which(r, before, fired):
                    for t in _split_at(s, before, (" and ",), True, "R3", fired):
                        out.append(t)
                        before += " " + t
    if len(out) == 1:
        return [text], []
    pieces, seen = [], ""
    for p in out:
        pieces.append(_finish(_resolve(p, seen, fired)))
        seen += " " + p
    return pieces, sorted(fired)


def split(text):
    return split_traced(text)[0]
