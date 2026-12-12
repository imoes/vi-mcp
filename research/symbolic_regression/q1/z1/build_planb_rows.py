"""Z1 plan B: training rows for the extractive reader from 2Wiki TRAIN (DRAFT_PREREG_Z1_planb.md §2). CPU, no model.
Row: {"id", "question", "context", "answer", "start", "rel", "title", "kind"}; kind stated | N1 | N2 | wrong-paragraph; answer "" and start -1 for the last three.
- No paragraph of DEV or TEST (title, Wikidata id or text). No triple that only SAFE's noisy TRAIN questions give.
- stated: a TRAIN triple about the paragraph's own entity whose value stands in the paragraph letter for letter, for the relations of train_counts.CUE in a sentence with a cue
  word of the relation (or life dates in parentheses): "Boston silversmith" is no place of birth. Marked: the first such place.
- N1 a known value, none of its forms in the text; N2 no known value and no cue word. Rules and cue words of train_counts.py; N1 not for dates and countries.
- 17 relations 1:1, at most CAP per side, hard negatives (N1) first; 5 relations without natural negatives: FIVE stated and FIVE with the paragraph of another entity asked the same relation.
- 5 % of the paragraphs are held out (held.jsonl).
usage: python -I build_planb_rows.py DATA_IDS.zip CRAWL_DIR SAFE_TRAIN_WRONG.txt OUT_DIR"""
import collections
import importlib.util
import json
import random
import re
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED, CAP, FIVE, HELD = "z1-planb-2026-12-08", 1000, 500, 0.05
SAFE14 = ["father", "spouse", "place of birth", "composer", "mother", "place of death", "educated at", "cause of death", "producer", "sibling", "employer", "award received", "child", "place of burial"]
N2ONLY = ["date of death", "country of citizenship", "country of origin"]
NONEG = ["director", "country", "date of birth", "publication date", "performer"]


def piece(path, start, end):
    """a verbatim part of train_counts.py, so that its rules exist once"""
    s = path.read_text()
    return s[s.index(start):s.index(end)]


def load_ask():
    src = (HERE / "probe_qa.py").read_text()
    ns = {}
    exec(src[src.index("ASK = {"):src.index("def run(")], ns)
    return ns["ASK"]


def main(zip_p, crawl, safe_p, out_dir):
    ns = {"collections": collections, "json": json, "re": re, "__import__": __import__}
    import unicodedata
    ns |= {"unicodedata": unicodedata, "Z": zipfile.ZipFile(zip_p), "CRAWL": crawl}
    tc = HERE / "train_counts.py"
    exec(piece(tc, "def norm(s):", "# ---------- DEV and TEST"), ns)
    norm, bare, stream, triples = ns["norm"], ns["bare"], ns["stream"], ns["triples"]
    ask, rnd = load_ask(), random.Random(SEED)
    entity = lambda t: re.sub(r"\s*\(.*?\)\s*$", "", t).strip()  # noqa: E731
    held_title, held_text, held_id = set(), set(), set()
    for name in ("dev", "test"):
        for x in stream(f"data_ids/{name}.json"):
            for t, s in x["context"]:
                held_title.add(norm(t)); held_text.add(norm(" ".join(s))[:400])
            held_id |= {q for q in x["entity_ids"].split("_") if q}
    noisy = {" ".join(x.split()) for x in open(safe_p) if x.strip()}
    para, title, tv, clean, subj_rel, n_noisy = {}, {}, collections.defaultdict(set), set(), collections.defaultdict(set), 0
    for x in stream("data_ids/train.json"):
        bad = " ".join(x["question"].split()) in noisy
        n_noisy += bad
        ctx = {t: " ".join(s) for t, s in x["context"]}
        for t, i in zip(dict.fromkeys(t for t, _ in x["supporting_facts"]), [i for i in x["entity_ids"].split("_") if i]):
            if t in ctx:
                title.setdefault(i, t); para.setdefault(i, ctx[t])
        for (s, r, o), e in zip(triples(x), x["evidences"]):
            tv[(s, r)].add((o, e[2])); subj_rel[s].add(r)
            if not bad:
                clean.add((s, r, e[2]))
    alias = {}
    for line in ns["Z"].open("data_ids/id_aliases.json"):
        d = json.loads(line); alias[d["Q_id"]] = d["aliases"] + d["demonyms"]
    exec(piece(tc, 'claims = {d["qid"]', "r3r = {"), ns)
    exec(piece(tc, "COUNTRY = re.compile", "S = collections.defaultdict"), ns)
    claims, labels, demo, pid, CUE, PAR, COUNTRY, PERSON, WORK, hits, year = (ns[k] for k in ("claims", "labels", "demo", "pid", "CUE", "PAR", "COUNTRY", "PERSON", "WORK", "hits", "year"))
    pool, dropped = collections.defaultdict(list), collections.Counter()

    def cue_ok(r, sent):
        if r not in CUE or CUE[r] == "COUNTRY":
            return True
        return bool(re.search(CUE[r].replace("|PAR", ""), sent.lower())) or ("PAR" in CUE[r] and bool(re.search(PAR, sent)))

    for i in sorted(title):
        t, text = title[i], para[i]
        if i in held_id or norm(t) in held_title or norm(text)[:400] in held_text:
            dropped["held-out paragraph"] += 1
            continue
        nt, low = f" {norm(text)} ", text.lower()
        ends = [m.end() for m in re.finditer(r"[.!?]\s+(?=[A-Z\"])", text)] + [len(text)]
        rels = set(subj_rel.get(i, ())) | {pid[p] for p in claims.get(i, {}) if p in pid}
        for r in sorted(rels):
            ev = tv.get((i, r), set())
            good = sorted(o for _q, o in ev if (i, r, o) in clean)
            if any(hits(o, nt) for _q, o in ev):
                if not good:
                    dropped["only in noisy questions"] += 1
                    continue
                spots = sorted((m.start(), o) for o in good for m in re.finditer(r"(?<!\w)" + re.escape(o) + r"(?!\w)", text))
                spot = next(((a, o) for a, o in spots if cue_ok(r, text[max([0] + [e for e in ends if e <= a]):min(e for e in ends if e > a)])), None)
                if spot is None:
                    dropped["no cue word in the value's sentence" if spots else "not letter for letter"] += 1
                else:
                    pool[(r, "stated")].append((i, spot[1], spot[0]))
                continue
            forms = [o for _q, o in ev] + [a for q_, _o in ev for a in alias.get(q_, [])]
            for p, vs in claims.get(i, {}).items():
                if pid.get(p) == r:
                    for v in vs:
                        forms += labels.get(v, []) + demo.get(v, []) if v.startswith("Q") else [v]
            if r in SAFE14 and forms and not any(hits(f, nt) for f in forms):
                pool[(r, "N1")].append((i, "", -1))
        person, film = bool(subj_rel.get(i, set()) & PERSON), "director" in subj_rel.get(i, ())
        for r, cue in CUE.items():
            if r in rels or not (film if r in WORK else person):
                continue
            has = bool(COUNTRY.search(nt)) if cue == "COUNTRY" else bool(re.search(cue.replace("|PAR", ""), low)) or ("PAR" in cue and bool(re.search(PAR, text)))
            if not has:
                pool[(r, "N2")].append((i, "", -1))

    rows = []

    def add(kind, r, items, ctx_of=None):
        for i, o, a in items:
            rows.append({"question": ask[r].format(entity(title[i])), "context": para[ctx_of[i]] if ctx_of else para[i], "answer": o, "start": a, "rel": r, "title": title[i],
                         "kind": kind, "par": ctx_of[i] if ctx_of else i})
    for r in SAFE14 + N2ONLY:
        st, n1, n2 = (rnd.sample(pool[(r, k)], len(pool[(r, k)])) for k in ("stated", "N1", "N2"))
        n = min(len(st), len(n1) + len(n2), CAP)
        add("stated", r, st[:n]); add("N1", r, n1[:n]); add("N2", r, n2[:max(0, n - len(n1))])
    for r in NONEG:
        st = rnd.sample(pool[(r, "stated")], 2 * FIVE)
        other = {a[0]: b[0] for a, b in zip(st[FIVE:], st[FIVE + 1:] + st[FIVE:FIVE + 1])}
        add("stated", r, st[:FIVE]); add("wrong-paragraph", r, [(i, "", -1) for i, _o, _a in st[FIVE:]], other)
    pars = sorted({x["par"] for x in rows}); rnd.shuffle(pars)
    held = set(pars[:int(HELD * len(pars))])
    rnd.shuffle(rows)
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    for name, sel in (("train", [x for x in rows if x["par"] not in held]), ("held", [x for x in rows if x["par"] in held])):
        with open(out / f"{name}.jsonl", "w") as f:
            for n, x in enumerate(sel):
                assert x["start"] < 0 or x["context"][x["start"]:x["start"] + len(x["answer"])] == x["answer"]
                f.write(json.dumps({"id": f"{name}{n}"} | x, ensure_ascii=False) + "\n")
    c = collections.defaultdict(collections.Counter)
    for x in rows:
        c[x["rel"]][x["kind"]] += 1
    k = collections.Counter(x["kind"] for x in rows)
    print(json.dumps({"rows": len(rows), "train": sum(x["par"] not in held for x in rows), "held": sum(x["par"] in held for x in rows), "paragraphs": len(pars), "kinds": k, "noisy_train_questions": n_noisy, "dropped": dropped,
                      "stated_available": {r: len(pool[(r, "stated")]) for r in SAFE14 + N2ONLY + NONEG}, "by_relation": c}, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
