"""Z1: choose the written form of an answer among forms that stand verbatim in the paragraph, learned from 2Wiki TRAIN only (PLAN_Z1_form.md). CPU.
  build ZIP OUT.jsonl       TRAIN mentions (no DEV or TEST paragraph): paragraph span, relation, its candidate forms, which of them are accepted
  train OUT.jsonl MODEL.pt              logistic regression on candidate forms; threshold from held-out paragraphs
A FORM FAMILY: family() below. ACCEPTED: equal, after the official normalisation, to
the gold object or one of its Wikidata aliases (id_aliases.json), as the official scorer does."""
import codecs
import collections
import json
import random
import re
import string
import sys
import zipfile
import zlib

LINK = {"of", "de", "von", "van", "der", "den", "la", "le", "du", "di", "da", "del", "and", "the", "zu", "y", "ibn", "bin", "al", "mac", "ua", "&"}
TITLES = {"prince", "princess", "king", "queen", "emperor", "empress", "duke", "duchess", "count", "countess", "sir", "lord", "lady", "grand", "saint", "st", "captain",
          "colonel", "general", "dr", "archduke", "archduchess", "tsar", "sultan", "sheikh", "infanta", "infante", "marquis", "marquess", "baron", "earl", "president", "pope", "cardinal"}
TOK = re.compile(r"[^\W_]+(?:['’.\-][^\W_]+)*\.?|[^\w\s]", re.U)
HARM_MAX = 0.01
SKIP_REL = ("date", "inception", "country", "occupation")


def off(s):
    s = "".join(ch for ch in s.lower() if ch not in set(string.punctuation))
    return " ".join(re.sub(r"\b(a|an|the)\b", " ", s).split())


def tokens(text):
    return [(m.group(), m.start(), m.end()) for m in TOK.finditer(text)]


def cap(w):
    return w[:1].isupper() or w[:1].isdigit()


def run(tk, k, text):
    """end index of a run of capitalised words starting at k (numbers and roman numerals included), or k if there is none"""
    n = k
    while n < len(tk) and cap(tk[n][0]) and (n == k or text[tk[n - 1][2]:tk[n][1]] == " "):
        n += 1
        if tk[n - 1][0].endswith((".", "'s", "\u2019s")) and len(tk[n - 1][0]) > 4:
            break
    return n


def family(text, a, b):
    """The natural forms of the name around text[a:b]: [(form, start, end)]. A name = leading title words, a core of capitalised words, then tails
    ("of X", "von X", ", X"), at most 4. Forms: with or without the titles (or a leading possessive), with the first 0, 1, 2 ... tails.
    Nothing is split inside the core. Empty if the mention is not one of the forms."""
    tk = tokens(text)
    k = next((n for n, t in enumerate(tk) if t[1] <= a < t[2]), None)
    if k is None or not cap(tk[k][0]):
        return []
    while k > 0 and cap(tk[k - 1][0]) and text[tk[k - 1][2]:tk[k][1]] == " " and not (tk[k - 1][0].endswith(".") and len(tk[k - 1][0]) > 4):
        k -= 1
    core_end = run(tk, k, text)
    starts = [k]
    n = k
    while n < core_end - 1 and (tk[n][0].lower().rstrip(".") in TITLES or tk[n][0].endswith(("'s", "\u2019s"))):
        n += 1
        starts.append(n)
    ends, m = [core_end], core_end
    for _ in range(4):
        if m + 1 >= len(tk):
            break
        w = tk[m][0].lower()
        if w in LINK - {"and", "&"}:
            q = m + 1
            if q < len(tk) and tk[q][0].lower() in LINK - {"and", "&"}:
                q += 1
        elif w == ",":
            q = m + 1
        else:
            break
        e = run(tk, q, text) if q < len(tk) else q
        if e == q or (w == "," and tk[q][0][:1].isdigit() and not re.match(r"\d+(st|nd|rd|th)$", tk[q][0])):
            break
        ends.append(e); m = e
    out = {}
    for p in starts:
        for e in ends:
            x, y = tk[p][1], tk[e - 1][2]
            for tail in ("'s", "\u2019s"):
                if text[x:y].endswith(tail):
                    y -= len(tail)
            if text[y - 1] == "." and len(tk[e - 1][0]) > 4:
                y -= 1
            out.setdefault(text[x:y], (x, y))
    if text[a:b] not in out:
        return []
    return [(f, x, y) for f, (x, y) in out.items()]


def feats(text, f, s, e, rel):
    left = TOK.findall(text[max(0, s - 40):s])
    right = TOK.findall(text[e:e + 40])
    w = TOK.findall(f)
    lw, rw = (left[-1] if left else "^"), (right[0] if right else "$")
    d = {"rel": rel, "n": str(min(len(w), 8)), "l": ("C" if cap(lw) else "c") if lw != "^" else "^", "r": rw if not rw[0].isalnum() else ("C" if cap(rw) else "c"),
         "first_title": str(w[0].lower().rstrip(".") in TITLES), "left_title": str(lw.lower().rstrip(".") in TITLES), "comma_in": str("," in f), "of_in": str("of" in [x.lower() for x in w]),
         "cut_comma": str(rw == "," and len(right) > 1 and cap(right[1])), "cut_of": str(rw.lower() in ("of", "von", "de")), "last": w[-1].lower() if w else "", "firstw": w[0].lower() if w else "",
         "lw": lw.lower(), "rw": rw.lower(), "comma_tail": f.split(",")[-1].strip().lower() if "," in f else "", "cutw": right[1].lower() if rw == "," and len(right) > 1 else ""}
    d |= {f"rel*{k}": rel + "*" + d[k] for k in ("n", "first_title", "left_title", "comma_in", "of_in", "cut_comma", "cut_of", "r", "l")}
    return d


def stream(Z, name):
    dec, f = json.JSONDecoder(), codecs.getreader("utf8")(Z.open(name))
    buf = f.read(1 << 22).lstrip()[1:]
    while True:
        buf = buf.lstrip(" \n\r\t,")
        if buf[:1] == "]":
            return
        try:
            x, k = dec.raw_decode(buf)
        except json.JSONDecodeError:
            more = f.read(1 << 22)
            if not more:
                return
            buf += more
            continue
        yield x
        buf = buf[k:]
        if len(buf) < 1 << 16:
            buf += f.read(1 << 22)


def build(zip_p, out_p, limit=10 ** 9):
    Z = zipfile.ZipFile(zip_p)
    held = {t for n in ("dev", "test") for x in stream(Z, f"data_ids/{n}.json") for t, _ in x["context"]}
    held_id = {i for x in stream(Z, "data_ids/dev.json") for i in x["entity_ids"].split("_")}
    alias = {}
    for line in Z.open("data_ids/id_aliases.json"):
        d = json.loads(line); alias[d["Q_id"]] = d["aliases"] + d["demonyms"]
    seen, rows = set(), []
    for x in stream(Z, "data_ids/train.json"):
        if len(x["evidences_id"]) != len(x["evidences"]):
            continue
        sup = list(dict.fromkeys(t for t, _ in x["supporting_facts"]))
        ids = dict(zip([i for i in x["entity_ids"].split("_") if i], sup))
        ctx = {t: " ".join(s) for t, s in x["context"]}
        for (s, r, o), g in zip(x["evidences"], x["evidences_id"]):
            t = ids.get(g[0])
            if t is None or t in held or g[0] in held_id or r.startswith(SKIP_REL) or (g[0], r, o) in seen or t not in ctx or not g[2]:
                continue
            seen.add((g[0], r, o))
            m = re.search(r"(?<!\w)" + re.escape(o) + r"(?!\w)", ctx[t])
            if not m:
                continue
            fam = family(ctx[t], m.start(), m.end())
            acc = {off(o)} | {off(v) for v in alias.get(g[2], [])}
            if not fam:
                continue
            rows.append({"title": t, "rel": r, "gold": o, "in_alias": g[2] in alias, "text": ctx[t], "cand": [[f, a, b, int(off(f) in acc)] for f, a, b in fam]})
    random.Random("z1-form-2026-12-08").shuffle(rows)
    c = collections.Counter(r["rel"] for r in rows)
    keep, n = [], collections.Counter()
    for r in rows:                                                  # at most 8,000 per relation: director would swamp the rest
        if n[r["rel"]] < 8000 and len(keep) < limit:
            n[r["rel"]] += 1; keep.append(r)
    with open(out_p, "w") as f:
        for r in keep:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    multi = [r for r in keep if len(r["cand"]) > 1]
    print(json.dumps({"mentions": len(rows), "kept": len(keep), "more_than_one_form": len(multi), "with_alias_entry": sum(r["in_alias"] for r in keep),
                      "relations": c.most_common(16), "kept_by_relation": n.most_common(16)}))


class Chooser:
    """logistic regression on hashed features (torch on the CPU: the environment with clingo has no scikit-learn)"""
    BITS = 18

    def __init__(self, tau):
        import torch
        self.t, self.tau = torch, tau
        self.emb, self.bias = torch.zeros(1 << self.BITS), 0.0

    def ids(self, d):
        return [zlib.crc32(f"{k}={v}".encode()) & ((1 << self.BITS) - 1) for k, v in d.items()]

    def fit(self, data):
        t = self.t
        t.manual_seed(1)
        X = t.tensor([self.ids(d) for d, _y in data]); y = t.tensor([float(v) for _d, v in data])
        w, b = t.zeros(1 << self.BITS, requires_grad=True), t.zeros(1, requires_grad=True)
        opt = t.optim.Adam([w, b], lr=0.02)
        for _ep in range(12):
            for k in t.randperm(len(y)).split(4096):
                z = w[X[k]].sum(1) + b
                loss = t.nn.functional.binary_cross_entropy_with_logits(z, y[k]) + 2e-6 * (w[X[k]] ** 2).sum()
                opt.zero_grad(); loss.backward(); opt.step()
        self.emb, self.bias = w.detach(), float(b)

    def prob(self, text, cand, rel):
        X = self.t.tensor([self.ids(feats(text, f, a, b, rel)) for f, a, b in cand])
        return self.t.sigmoid(self.emb[X].sum(1) + self.bias).tolist()

    def choose(self, text, a, b, rel):
        """(form, gain): the better form of the mention text[a:b], or the mention itself"""
        cand = family(text, a, b)
        if len(cand) < 2:
            return text[a:b], 0.0
        p = self.prob(text, cand, rel)
        own = next(k for k, c in enumerate(cand) if c[0] == text[a:b])
        k = max(range(len(p)), key=p.__getitem__)
        return (cand[k][0], p[k] - p[own]) if p[k] - p[own] >= self.tau else (text[a:b], p[k] - p[own])

    def save(self, path):
        self.t.save({"emb": self.emb, "bias": self.bias, "tau": self.tau}, path)

    @classmethod
    def load(cls, path):
        c = cls(0.0)
        d = c.t.load(path); c.emb, c.bias, c.tau = d["emb"], d["bias"], d["tau"]
        return c


def train(data_p, model_p):
    rows = [json.loads(line) for line in open(data_p)]
    rows = [r for r in rows if len(r["cand"]) > 1]
    titles = sorted({r["title"] for r in rows}); random.Random(1).shuffle(titles)
    out = set(titles[:len(titles) // 5])
    tr, te = [r for r in rows if r["title"] not in out], [r for r in rows if r["title"] in out]
    ch = Chooser(1.1)
    ch.fit([(feats(r["text"], f, a, b, r["rel"]), y) for r in tr for f, a, b, y in r["cand"]])
    # every candidate of a held-out mention plays the pipeline's answer once, each mention weighted 1
    ev = []
    for r in te:
        p = ch.prob(r["text"], [c[:3] for c in r["cand"]], r["rel"]); k = max(range(len(p)), key=p.__getitem__)
        for q, c in enumerate(r["cand"]):
            ev.append((p[k] - p[q], c[3], r["cand"][k][3], 1 / len(r["cand"]), r["rel"]))
    long = lambda r: max(r["cand"], key=lambda c: len(c[0]))[3]  # noqa: E731
    short = lambda r: min(r["cand"], key=lambda c: len(c[0]))[3]  # noqa: E731
    res = {"train_mentions": len(tr), "held_out_mentions": len(te), "chosen_form_accepted": round(sum(e[2] * e[3] for e in ev) / len(te), 4), "longest_accepted": round(sum(map(long, te)) / len(te), 4),
           "shortest_accepted": round(sum(map(short, te)) / len(te), 4), "some_form_accepted": round(sum(any(c[3] for c in r["cand"]) for r in te) / len(te), 4), "tau": {}}
    rel = collections.defaultdict(list)
    for r in te:
        p = ch.prob(r["text"], [c[:3] for c in r["cand"]], r["rel"]); rel[r["rel"]].append((r["cand"][max(range(len(p)), key=p.__getitem__)][3], long(r), short(r)))
    res["by_relation (n, chosen, longest, shortest)"] = {k: [len(v)] + [round(sum(x[z] for x in v) / len(v), 3) for z in range(3)] for k, v in sorted(rel.items(), key=lambda z: -len(z[1]))[:12]}
    good, bad = sum(e[3] for e in ev if e[1]), sum(e[3] for e in ev if not e[1])
    for tau in [x / 100 for x in range(5, 100, 5)]:
        harm = sum(e[3] for e in ev if e[1] and e[0] >= tau and not e[2]) / good
        fix = sum(e[3] for e in ev if not e[1] and e[0] >= tau and e[2]) / bad
        res["tau"][f"{tau:.2f}"] = [round(harm, 4), round(fix, 4)]
        if harm <= HARM_MAX and ch.tau > 1:
            ch.tau = tau
            res["chosen"] = {"tau": tau, "harm": round(harm, 4), "fix": round(fix, 4)}
    ch.save(model_p)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    build(sys.argv[2], sys.argv[3]) if sys.argv[1] == "build" else train(sys.argv[2], sys.argv[3])
