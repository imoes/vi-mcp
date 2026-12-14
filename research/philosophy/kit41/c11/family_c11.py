"""kit41 C11, filter 2 (DRAFT_PREREG_kit41_c11): no word of the same family as a held-out test word may enter the training wordings.

usage: family_c11.py TRAIN_A.jsonl TRAIN_B.jsonl NAME=EVAL.jsonl [...]      -> counts as JSON on stdout (never a word of a test set)

trained    the words of the base kit's evidence sentences: numbered sentences whose Facts line is one line(...) or source(...) fact,
           and read_sentence rows with such a fact. Exact forms only.
held out   the words of the line/source sentences of the test sets that are not trained, in exactly that form.
banned(w)  a candidate word w is banned if it is not a trained word and is of the family of a held-out word h:
             - w == h, or
             - h has at least 4 letters, and w, or w without one leading negation (un-, in-, im-, ir-, non-, dis-, mis-), begins with
               h's key: its first 4 letters (3 if h has fewer than 6), y written as i; or
             - the same for an irregular form of h (IRREGULAR, also with a prefix: uphold - upheld).
Loose on the side of the ban and strict on the side of "trained", so that a held-out word cannot pass as trained because an
unrelated trained word begins alike (contributes - contradicts). Over-banning only costs candidate sentences.
Not covered: related words without a common beginning (doubt - dubious) and new combinations of trained words."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "c8" / "posthoc"))
import diag_c8_wordings as W  # noqa: E402

NUM = re.compile(r"^\[(\d+)\] (.*)$", re.M)
FACT = re.compile(r"(?:line|source)\([^()]*\)")
NEG = ("un", "in", "im", "ir", "non", "dis", "mis")
IRREGULAR = ("bear bore borne born", "hold held", "stand stood", "speak spoke spoken speech", "say said", "tell told tale", "give gave given gift",
             "take took taken", "find found", "fight fought", "bring brought", "lend lent loan", "throw threw thrown", "break broke broken",
             "strike struck", "cut", "come came", "go went gone", "stick stuck", "shake shook shaken", "lay laid", "lie lay lain", "see saw seen sight",
             "think thought", "seek sought", "fall fell fallen", "rise rose risen", "draw drew drawn", "write wrote written", "lead led", "mean meant",
             "keep kept", "leave left", "lose lost loss", "make made", "meet met", "pay paid", "run ran", "show shown", "sink sank sunk", "tear tore torn",
             "win won", "choose chose chosen choice", "prove proof", "believe belief", "defend defence defense", "oppose opponent")
GROUPS = [g.split() for g in IRREGULAR]


def words(text):
    return re.findall(r"[a-z]+", re.sub(r"<[A-Z]>", " ", W.tpl(text)).lower())


def forms(h):
    """h and its irregular relatives; a member of a group may carry a prefix and a regular ending (upholds -> upheld)"""
    out = {h}
    for g in GROUPS:
        for a in g:
            m = re.fullmatch(rf"([a-z]*?){a}(?:s|es|d|ed|ing)?", h)
            if m and len(a) >= 3:
                out |= {m.group(1) + b for b in g}
    return out


def key(h):
    n = h.replace("y", "i")
    return n[:4] if len(n) >= 6 else n[:3]


class Ban:
    def __init__(self, trained, test):
        self.trained = set(trained)
        self.held_out = {w for w in test if w not in self.trained}
        every = {f for h in self.held_out for f in forms(h)}
        self.keys = tuple(sorted({key(f) for f in every if len(f) >= 4}))
        self.exact = self.held_out | every

    def banned(self, w):
        w = w.lower()
        if w in self.trained:
            return False
        bare = [w[len(p):] for p in NEG if w.startswith(p) and len(w) - len(p) >= 4]
        return w in self.exact or any(v.replace("y", "i").startswith(self.keys) for v in [w, *bare]) if self.keys else w in self.exact


def trained_words(paths):
    out = set()
    for path in paths:
        for raw in open(path, encoding="utf-8"):
            x = json.loads(raw)
            u, a = ([m["content"] for m in x["messages"] if m["role"] == r][-1] for r in ("user", "assistant"))
            if x["meta"].get("task") == "read_sentence" and FACT.fullmatch(a.strip()):
                out.update(words(u.strip().splitlines()[-1]))
            elif "Situation:" in u and "Facts:" in a:
                sents = dict(NUM.findall(u.split("Situation:", 1)[1]))
                for i, f in NUM.findall(a.split("Facts:", 1)[1].split("Statements:", 1)[0]):
                    if i in sents and FACT.fullmatch(f.strip()):
                        out.update(words(sents[i]))
    return out


def test_words(path):
    return {w for x in W.S.load(path) for z in x["meta"]["sentences"] if any(FACT.fullmatch(f.strip()) for f in z["facts"]) for w in words(z["text"])}


def main():
    trained = trained_words(sys.argv[1:3])
    sets = {n: test_words(p) for n, p in (a.split("=", 1) for a in sys.argv[3:])}
    ban = Ban(trained, set().union(*sets.values()))
    vocab = {w for p in sys.argv[1:3] for raw in open(p, encoding="utf-8") for m in json.loads(raw)["messages"] if m["role"] == "user"
             for w in words(m["content"])}
    print(json.dumps({"trained_words": len(trained), "sets": {n: {"words": len(s), "held_out": len(s - trained)} for n, s in sets.items()},
                      "held_out": len(ban.held_out), "keys": len(ban.keys), "user_vocabulary": len(vocab),
                      "user_vocabulary_banned": sum(map(ban.banned, vocab)), "held_out_not_banned": sum(not ban.banned(w) for w in ban.held_out),
                      "trained_banned": sum(map(ban.banned, trained))}, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
