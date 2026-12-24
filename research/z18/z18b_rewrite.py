"""Z18b (PREREG_Z18B.md §4): the rewrite of ProntoQA's plural universal sentences, by fixed rules, no model.

    "Wumpuses are tumpuses."     -> "Every wumpus is a tumpus."        (condition W, primary)
    "Wumpuses are not fruity."   -> "Every wumpus is not fruity."
    "Tumpuses are impuses."      -> "Every tumpus is an impus."
    "Wumpuses are tumpuses."     -> "All wumpuses are tumpuses."       (secondary arm A, rewrite_sentence_all)

Rule (one sentence at a time):
- A sentence without the word "are" is left unchanged (class "unchanged").
- A sentence "<Subject> are [not] <word>." is rewritten (class "rewritten") when <Subject>, lower-cased, is the plural of one of
  the ten fictional concept nouns below. <word> is either the plural of one of those nouns (it becomes "a"/"an" + the singular)
  or anything else, which is an adjective and stays as it is. The quantifier is always "Every".
- Every other sentence with "are" is left unchanged and counted as "unrewritable" (PREREG_Z18B §4: a gate bar of 0).
- The article follows the generator's own rule (syntax.py inflect, ProntoQA v1 066f73fc, lines 359-361): "an" before a word that
  starts with a, e, i, o or u and not with "eu"; else "a".

The noun table is the fictional ontology of the ProntoQA v1 generator (run_experiment.py generate_question: the ten
available_concept_names of the fictional ontology; plurals from its Morphology table). test_z18b.py checks the table against the
generator itself. Nothing here reads a test item.
"""
import re

NOUNS = {
    "wumpus": "wumpuses", "yumpus": "yumpuses", "zumpus": "zumpuses", "dumpus": "dumpuses", "rompus": "rompuses",
    "numpus": "numpuses", "tumpus": "tumpuses", "vumpus": "vumpuses", "impus": "impuses", "jompus": "jompuses",
}
SINGULAR = {p: s for s, p in NOUNS.items()}

_ARE = re.compile(r"\bare\b")
_PLURAL_UNIVERSAL = re.compile(r"^([A-Z][a-z]*) are (not )?([a-z]+)\.$")


def article(word):
    return "an" if word[:1] in ("a", "e", "i", "o", "u") and not word.startswith("eu") else "a"


def rewrite_sentence(sentence):
    """One sentence -> (text, cls), cls in {'rewritten', 'unchanged', 'unrewritable'}."""
    if not _ARE.search(sentence):
        return sentence, "unchanged"
    m = _PLURAL_UNIVERSAL.match(sentence)
    if not m:
        return sentence, "unrewritable"
    subject, negation, word = m.group(1).lower(), m.group(2) or "", m.group(3)
    if subject not in SINGULAR:
        return sentence, "unrewritable"
    if word in SINGULAR:
        obj = article(SINGULAR[word]) + " " + SINGULAR[word]
    elif word in NOUNS:
        return sentence, "unrewritable"      # a singular noun after a plural subject is not a generator form
    else:
        obj = word
    return f"Every {SINGULAR[subject]} is {negation}{obj}.", "rewritten"


def rewrite_sentence_all(sentence):
    """The secondary arm A (PREREG_Z18B §4): the same sentences as rewrite_sentence, mapped to "All <subject> are [not] <word>."
    with the plural nouns kept: the frame that is frequent in the reader training data, the plural morphology unchanged."""
    text, cls = rewrite_sentence(sentence)
    if cls != "rewritten":
        return sentence, cls
    return "All " + sentence[0].lower() + sentence[1:], "rewritten"


def rewrite_sentences(sentences, rule=None):
    """A list of sentences -> (rewritten list, {'rewritten': n, 'unchanged': n, 'unrewritable': n})."""
    rule = rule or rewrite_sentence
    out, counts = [], {"rewritten": 0, "unchanged": 0, "unrewritable": 0}
    for s in sentences:
        text, cls = rule(s)
        out.append(text)
        counts[cls] += 1
    return out, counts
