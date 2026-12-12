"""Z1, post hoc feasibility count (spent sets, CPU, no model): could the bridge rule work without being handed the gold paragraphs? Each DEV question has 10 paragraphs, 2 of them
gold for a chain question. For every chain question: which of the OTHER paragraphs' titles does the start paragraph mention? If exactly one, that one is taken as the bridge.
  strict   the title without its parenthetical stands in the start paragraph as a phrase
  loose    all its name words (3 letters or more, no titles or particles; at least 2) stand in it, in any order
Also restricted to the questions on which the bridge rule turns a wrong or missing answer of S into a right one.
usage: mention_count.py IDS_DEV.json NAME=DEV.json:MAIN.json:POST.json ..."""
import collections
import json
import re
import sys
import unicodedata

NOISE = {"the", "and", "of", "von", "van", "der", "den", "prince", "princess", "king", "queen", "duke", "duchess", "count", "countess", "earl", "sir", "lord", "lady", "emperor", "empress", "baron", "grand", "saint",
         "film", "song", "director", "musician", "actor", "composer", "album"}


def n(s):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()).split())


bare = lambda t: re.sub(r"\s*\([^)]*\)\s*$", "", t)  # noqa: E731
words = lambda t: {w for w in n(bare(t)).split() if len(w) > 2 and w not in NOISE}  # noqa: E731
ids = {q["_id"]: q for q in json.load(open(sys.argv[1]))}
tot = collections.defaultdict(collections.Counter)
for spec in sys.argv[2:]:
    name, rest = spec.split("=")
    devp, mainp, postp = rest.split(":")
    post = {q["id"]: q for q in json.load(open(postp))}
    for x in json.load(open(devp)):
        if x["type"] not in ("compositional", "inference"):
            continue
        y = ids[x["_id"]]
        sup = list(dict.fromkeys(t for t, _ in x["supporting_facts"]))
        title = dict(zip([q for q in y["entity_ids"].split("_") if q], sup))
        ev = y["evidences_id"]
        if len(ev) != 2 or ev[0][0] not in title or ev[1][0] not in title or ev[0][0] == ev[1][0]:
            continue
        T1, T2 = title[ev[0][0]], title[ev[1][0]]
        ctx = {t: " ".join(s) for t, s in x["context"]}
        if T1 not in ctx:
            continue
        text, bag = f" {n(ctx[T1])} ", set(n(ctx[T1]).split())
        others = [t for t in ctx if t != T1]
        q = post[x["_id"]]
        groups = ["all chain questions"] + (["S wrong or empty"] if not q["S"][1] else []) + (["bridge rule makes S right"] if q["S+b"][1] and not q["S"][1] else [])
        groups += ["bridge rule turns no answer into a wrong one"] if not q["S"][0] and q["S+b"][0] and not q["S+b"][1] else []
        own = words(T1)
        strict = [t for t in others if f" {n(bare(t))} " in text]
        loose = [t for t in others if len(words(t) - own) >= 1 and len(words(t)) >= 2 and words(t) <= bag]
        for kind, hit in (("strict", strict), ("loose", loose)):
            for g in groups:
                tot[(g, kind)]["n"] += 1
                tot[(g, kind)]["exactly one, the gold one" if hit == [T2] else "exactly one, a wrong one" if len(hit) == 1 else "none" if not hit else "several, gold among them" if T2 in hit else "several, all wrong"] += 1
for k, c in sorted(tot.items()):
    print(k, dict(c))
