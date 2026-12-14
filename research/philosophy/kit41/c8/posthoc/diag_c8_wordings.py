"""kit41 C8, post hoc (descriptive, decides nothing): are the reader's literal errors on the blind C8 sets concentrated on sentence
wordings the adapters never saw in training?

usage: diag_c8_wordings.py TRAIN_A.jsonl TRAIN_B.jsonl EVAL_KIT40.jsonl EVAL_C8_V.jsonl EVAL_C8_T.jsonl
                           NAME=READER_V.jsonl,READER_T.jsonl [...]   -> JSON on stdout

Template of a sentence: posthoc_k40.template (subjects <S>, origins <O>, references <U>, instances <I>) plus the source kinds
web/rag -> <K>. A template is "seen" when it occurs in the masked user text of a training row (stage A or stage B) as a whole
sentence: preceded by the start of the text, ". ", ": " or a newline, and ending with its own final period.
Per adapter and set: sentence classes (posthoc_k40.classify) for seen and unseen templates; facts_exact (score_k37 atoms) for items
whose sentences are all seen and for items with at least one unseen sentence; per gold predicate:polarity the sentence classes.
Pooled over adapters: every V/T template with its errors and the training count of its rarest content word (rarest_word). For comparison: the share of kit40 L sentences with a seen template.
The output has no timings, so two runs give byte-identical JSON. M (eval_c8_M.jsonl) is not read."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "kit40"))
import posthoc_k40 as P  # noqa: E402

S = P.S
KIND = re.compile(r"\b(?:web|rag)\b")


def tpl(text):
    return KIND.sub("<K>", P.template(text)).strip()


def training_text(paths):
    parts = []
    for path in paths:
        for line in open(path, encoding="utf-8"):
            x = json.loads(line)
            for m in x.get("messages") or []:
                if m.get("role") == "user":
                    parts.append("\n" + tpl(m["content"]))
    return "".join(parts)


def seen_fn(train):
    cache = {}

    def seen(t):
        if t not in cache:
            cache[t] = any(p + t in train for p in ("\n", ". ", ": "))
        return cache[t]
    return seen


def pred_pol(atom):
    name = atom.split("(")[0]
    if name in ("line", "source"):
        return f"{name}:{atom[len(name) + 1:-1].split(',')[1]}"
    return name


WORD = re.compile(r"[a-z]+")
STOP = frozenset("a an the of to in on for by with from and or as is was be been it its which that this there all about any "
                 "statement instance reference origin kind material evidence".split())


def rarest_word(t, counts):
    """the content word of a template with the fewest occurrences in the training user text (placeholders and STOP left out)"""
    words = sorted({w for w in WORD.findall(re.sub(r"<[A-Z]>", " ", t).lower()) if w not in STOP})
    return min(((counts[w], w) for w in words), default=(None, None))


def per_set(items, answers, seen):
    cls = {"seen": Counter(), "unseen": Counter()}
    items_exact = {"all_seen": [0, 0], "some_unseen": [0, 0]}
    by_pp, by_tpl = {}, Counter()
    for x in items:
        text = (answers.get(x["id"]) or {}).get("tuned", "")
        rows, _ = P.sentence_rows(x, text)
        flags = [seen(tpl(r["text"])) for r in rows]
        key = "all_seen" if all(flags) else "some_unseen"
        items_exact[key][1] += 1
        items_exact[key][0] += S.atoms_of(text) == S.gold_atoms(x["meta"]["facts"])
        for r, f in zip(rows, flags):
            c, _ = P.classify(r)
            cls["seen" if f else "unseen"][c] += 1
            pp = pred_pol(next(iter(r["gold"])))
            by_pp.setdefault(pp, Counter())[c] += 1
            if c != "correct":
                by_tpl[tpl(r["text"])] += 1
    return {"classes": {k: dict(sorted(v.items())) for k, v in cls.items()},
            "facts_exact": {k: {"exact": v[0], "items": v[1]} for k, v in items_exact.items()},
            "classes_by_predicate_polarity": {k: dict(sorted(v.items())) for k, v in sorted(by_pp.items())}}, by_tpl


def main():
    train_a, train_b, k40, pv, pt = sys.argv[1:6]
    train = training_text([train_a, train_b])
    seen = seen_fn(train)
    counts = Counter(WORD.findall(re.sub(r"<[A-Z]>", " ", train).lower()))
    V, T = S.load(pv), S.load(pt)
    out = {"templates": {}, "runs": {}}
    for name, items in (("V", V), ("T", T), ("kit40_L", [x for x in S.load(k40) if x["meta"]["subset"] == "L"])):
        sents = [tpl(s["text"]) for x in items for s in x["meta"]["sentences"]]
        uniq = set(sents)
        out["templates"][name] = {"sentences": len(sents), "sentences_seen": sum(map(seen, sents)),
                                  "templates": len(uniq), "templates_seen": sum(map(seen, uniq))}
    pooled = Counter()
    for arg in sys.argv[6:]:
        name, paths = arg.split("=", 1)
        av, at = paths.split(",")
        rv, tv = per_set(V, {r["id"]: r for r in S.load(av)}, seen)
        rt, tt = per_set(T, {r["id"]: r for r in S.load(at)}, seen)
        out["runs"][name] = {"V": rv, "T": rt}
        pooled += tv + tt
    total = Counter(tpl(s["text"]) for x in V + T for s in x["meta"]["sentences"])
    out["templates_pooled"] = [{"template": t, "errors": pooled[t], "sentences_x_adapters": n * len(out["runs"]), "seen": seen(t),
                                "rarest_word": rarest_word(t, counts)[1], "rarest_word_train_count": rarest_word(t, counts)[0]}
                               for t, n in sorted(total.items(), key=lambda kv: (-pooled[kv[0]], kv[0]))]
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
