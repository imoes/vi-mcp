"""Z1: what 2Wiki TRAIN offers for a reader that is asked one (paragraph, entity, relation) question at a time. CPU only, no model.
(a) leakage: how many DEV evidence triples and (subject, relation) pairs also occur in TRAIN, by Wikidata id (evidences_id).
(b) supply per relation: STATED questions (a TRAIN evidence triple whose subject is the paragraph's own entity and whose object string
    occurs in that paragraph) and NOT-STATED ones, without any paragraph of DEV or TEST (title, entity id or identical text).
    N1 "known fact, not in this text": TRAIN evidence or a Wikidata claim of the R3r crawl gives a value for (entity, relation), and no form
       of any known value (string, label, alias, demonym, for a date its year) occurs in the paragraph.
    N2 "no word for it": the entity's kind fits the relation, TRAIN and crawl have no value, and no cue word of the relation occurs.
usage: python -I train_counts.py DATA_IDS.zip CRAWL_DIR R3R_TRAIN.jsonl FRESH6_DEV.json OUT.json USED.json [USED.json ...]"""
import collections
import json
import random
import re
import sys
import unicodedata
import zipfile

ZIP, CRAWL, R3R, F6, OUT, USED = *sys.argv[1:6], sys.argv[6:]
Z = zipfile.ZipFile(ZIP)


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def bare(t):
    return norm(re.sub(r"\s*\([^)]*\)\s*$", "", t))


def stream(name):
    """the records of one JSON array, without loading the file"""
    dec, buf, f = json.JSONDecoder(), "", __import__("codecs").getreader("utf8")(Z.open(name))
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


DATES = {"date of birth", "date of death", "publication date", "inception"}


def triples(x):
    """[(subject id, relation, object id or text)], one per evidence. evidences_id is EMPTY for every date-comparison question, so ids then come
    from the supporting titles (entity_ids has their order); a date is compared as its sorted words, a name without an id as text."""
    sup = list(dict.fromkeys(t for t, _ in x["supporting_facts"]))
    ids = dict(zip(sup, [i for i in x["entity_ids"].split("_") if i]))
    by = {norm(t): i for t, i in ids.items()} | {bare(t): i for t, i in ids.items()}
    look = lambda n: by.get(norm(n)) or by.get(bare(n))  # noqa: E731
    given = x["evidences_id"] if len(x["evidences_id"]) == len(x["evidences"]) else [[None, None, None]] * len(x["evidences"])
    out = []
    for (s, r, o), g in zip(x["evidences"], given):
        obj = " ".join(sorted(norm(o).split())) if r in DATES else str(g[2] or look(o) or "n:" + bare(o))
        out.append((g[0] or look(s) or "n:" + bare(s), r, obj))
    return out


# ---------- DEV and TEST ----------
dev = list(stream("data_ids/dev.json"))
held_title, held_text, held_id = set(), set(), set()
for name, recs in (("dev", dev), ("test", stream("data_ids/test.json"))):
    for x in recs:
        for t, s in x["context"]:
            held_title.add(norm(t)); held_text.add(norm(" ".join(s))[:400])
        held_id |= {q for q in x["entity_ids"].split("_") if q}
dev_titles = {norm(t) for x in dev for t, _ in x["context"]}

# ---------- TRAIN ----------
para, qid_title, tv, train_q, subj_rel = {}, {}, collections.defaultdict(set), 0, collections.defaultdict(set)
train_pid = set()
mism = nosub = ntrip = 0
for x in stream("data_ids/train.json"):
    train_q += 1
    sup = list(dict.fromkeys(t for t, _ in x["supporting_facts"]))
    q = [i for i in x["entity_ids"].split("_") if i]
    ctx = {t: " ".join(s) for t, s in x["context"]}
    if len(q) == len(sup):
        for t, i in zip(sup, q):
            train_pid.add(i)
            if t in ctx:
                qid_title.setdefault(i, t); para.setdefault(i, ctx[t])
    else:
        mism += 1
    for (s, r, o), e in zip(triples(x), x["evidences"]):
        nosub += s.startswith("n:"); ntrip += 1
        tv[(s, r)].add((o, e[2])); subj_rel[s].add(r)
tt = {(s, r, o) for (s, r), v in tv.items() for o, _ in v}
aliases = {}
for line in Z.open("data_ids/id_aliases.json"):
    d = json.loads(line); aliases[d["Q_id"]] = d["aliases"] + d["demonyms"]

# ---------- (a) leakage ----------
def leak(recs):
    trip, pair = {t for x in recs for t in triples(x)}, {t[:2] for x in recs for t in triples(x)}
    c = collections.defaultdict(collections.Counter)
    for x in recs:
        ts = triples(x)
        hit = [t in tt for t in ts]
        for k in ("all", x["type"]):
            c[k]["n"] += 1; c[k]["any triple"] += any(hit); c[k]["every triple"] += bool(hit) and all(hit); c[k]["last triple"] += bool(hit) and hit[-1]
    ent = {i for x in recs for i in x["entity_ids"].split("_") if i}
    return {"questions": len(recs), "triples": len(trip), "triples_in_train": len(trip & tt), "pairs": len(pair), "pairs_in_train": sum(p in tv for p in pair),
            "supporting_entities": len(ent), "supporting_entities_in_train": len(ent & train_pid), "by_type": c}


f6 = {q["_id"] for q in json.load(open(F6))}
used = {q["_id"] for p in USED for q in json.load(open(p))} | f6
free = [x for x in dev if x["_id"] not in used]
clean = [x for x in free if not any(t in tt for t in triples(x))]
by_rel = collections.defaultdict(collections.Counter)
for t in {t for x in dev for t in triples(x)}:
    by_rel[t[1]]["dev"] += 1; by_rel[t[1]]["in_train"] += t in tt

# ---------- (b) supply ----------
is_held = {i: bool(i in held_id or norm(t) in held_title or norm(para[i])[:400] in held_text) for i, t in qid_title.items()}
# what stays of the leakage when every held-out paragraph is left out of training (only facts of kept paragraphs are asked)
kept_facts = {(s, r, o) for (s, r, o) in tt if s in is_held and not is_held[s]}
dev_tr = {t for x in dev for t in triples(x)}
claims = {d["qid"]: d["claims"] for d in map(json.loads, open(CRAWL + "/claims.jsonl"))}
labels = {d["qid"]: [v for v in [d["label"], *d["aliases"]] if v] for d in map(json.loads, open(CRAWL + "/labels.jsonl"))}
demo = {d["qid"]: d["demonyms"] for d in map(json.loads, open(CRAWL + "/demonyms.jsonl"))}
pid = {v["pid"]: k for k, v in json.load(open(CRAWL + "/props.json")).items()}
r3r = {norm(json.loads(line)["meta"]["title"]) for line in open(R3R)}
COUNTRY = re.compile(r"\b(" + "|".join(sorted({re.escape(norm(w)) for ds in demo.values() for w in ds if len(norm(w)) > 3} |
                                               {re.escape(norm(w)) for q in demo for w in labels.get(q, [])[:1] if len(norm(w)) > 3})) + r")\b")
PERSON = {"date of birth", "date of death", "father", "mother", "spouse", "child", "sibling", "place of birth", "place of death", "place of burial", "cause of death",
          "country of citizenship", "educated at", "employer", "award received", "occupation", "student of", "doctoral advisor"}
PAR = r"\([^)]*\d{3,4}[^)]*\)"
CUE = {"father": r"father|\bson\b|daughter|parent|child|born to|heir|brother|sister|dynasty", "mother": r"mother|\bson\b|daughter|parent|child|born to|heir|brother|sister",
       "spouse": r"marri|wife|husband|spouse|widow|consort|wed\b|wedding|partner|queen|empress", "child": r"\bson\b|\bsons\b|daughter|child|father of|mother of|parent|heir",
       "sibling": r"brother|sister|sibling|twin|\bson\b|daughter", "place of birth": r"born|native|birth|hail|grew up|raised|\bfrom\b|PAR",
       "place of death": r"\bdie|death|dead|killed|murder|execut|suicide|assassin|battle|PAR", "cause of death": r"\bdie|death|dead|killed|murder|execut|suicide|assassin|cancer|attack|accident|crash|disease",
       "place of burial": r"buri|interr|tomb|grave|cemeter|mausole|crypt|remains", "educated at": r"educat|graduat|stud[iy]|universit|colleg|school|degree|alumn|attend|academ|train",
       "employer": r"work|employ|profess|join|staff|hired|universit|compan|teach|taught|lectur|position|career", "award received": r"award|prize|medal|hono|order of|\bwon\b|winn|knight|nomin|fellow|title|laureate",
       "date of death": r"\bdie|death|dead|killed|murder|execut|PAR", "country of citizenship": "COUNTRY",
       "composer": r"compos|music|score|song|soundtrack|lyric", "producer": r"produc", "country of origin": "COUNTRY"}
WORK = {"composer", "producer", "country of origin"}
hits = lambda form, nt: len(norm(form)) > 2 and f" {norm(form)} " in nt  # noqa: E731
year = lambda s: set(re.findall(r"\b\d{3,4}\b", s))  # noqa: E731
S = collections.defaultdict(collections.Counter)
pos_par = set()
POOL = collections.defaultdict(list)                     # (kind, relation) -> examples, for the hand check
for i, t in qid_title.items():
    text = para[i]; nt = f" {norm(text)} "; low = text.lower()
    rels = {r for r in subj_rel.get(i, ())} | {pid[p] for p in claims.get(i, {}) if p in pid}
    person, film = bool(subj_rel.get(i, set()) & PERSON), "director" in subj_rel.get(i, ())
    for r in rels:
        ev = tv.get((i, r), set())
        stated = any(hits(o, nt) for _q, o in ev)
        forms = [o for _q, o in ev] + [a for q_, _o in ev for a in aliases.get(q_, [])]
        for p, vs in claims.get(i, {}).items():
            if pid.get(p) == r:
                for v in vs:
                    forms += labels.get(v, []) + demo.get(v, []) if v.startswith("Q") else [v]
                    ev = ev | {(v, "")} if not ev else ev
        k = "held" if is_held[i] else "kept"
        if stated:
            S[r]["stated_" + k] += 1
            if k == "kept":
                pos_par.add(i)
                POOL[("stated", r)].append((t, sorted({o for _q, o in ev if o}), text))
                S[r]["stated_kept_in_r3r"] += norm(t) in r3r
        elif forms:
            dated = [f for f in forms if year(f)]
            if not any(hits(f, nt) for f in forms) and not any(year(f) & year(text) for f in dated):
                S[r]["N1_" + k] += 1
                if k == "kept":
                    POOL[("N1", r)].append((t, sorted(set(forms))[:4], text))
            else:
                S[r]["other_form_" + k] += 1
    if is_held[i]:
        continue
    for r, cue in CUE.items():
        if r in rels or not (film if r in WORK else person):
            continue
        c = cue.replace("|PAR", "")
        has = bool(COUNTRY.search(nt)) if cue == "COUNTRY" else bool(re.search(c, low)) or ("PAR" in cue and bool(re.search(PAR, text)))
        S[r]["N2_cue_present" if has else "N2_kept"] += 1
        if not has:
            POOL[("N2", r)].append((t, [], text))

rows = {}
for r, c in sorted(S.items(), key=lambda z: -z[1]["stated_kept"]):
    neg = c["N1_kept"] + c["N2_kept"]
    rows[r] = {"stated": c["stated_kept"], "of_which_R3r_paragraphs": c["stated_kept_in_r3r"], "N1": c["N1_kept"], "N2": c["N2_kept"], "pairs_1to1": min(c["stated_kept"], neg),
               "other_form": c["other_form_kept"], "stated_in_held_out": c["stated_held"], "N2_cue_present": c["N2_cue_present"]}


def one_to_one(cap, only=("N1", "N2")):
    return 2 * sum(min(v["stated"], sum(v[n] for n in only), cap) for v in rows.values())


res = {"train_questions": train_q, "id_count_mismatch": mism, "train_evidence_rows": ntrip, "of_which_subject_without_paragraph": nosub, "train_supporting_paragraphs": len(para), "held_out_of_them": sum(is_held.values()),
       "kept_paragraphs": len(para) - sum(is_held.values()), "kept_with_a_stated_fact": len(pos_par), "train_triples": len(tt),
       "leak_dev": leak(dev), "leak_fresh6": leak([x for x in dev if x["_id"] in f6]),
       "dev_triples_in_train_after_holding_out": len(dev_tr & kept_facts), "dev_triples_by_relation": {r: dict(c) for r, c in sorted(by_rel.items(), key=lambda z: -z[1]["dev"])[:14]},
       "unused_dev": dict(collections.Counter(x["type"] for x in free)), "unused_dev_without_train_triple": dict(collections.Counter(x["type"] for x in clean)),
       "stated_total": sum(v["stated"] for v in rows.values()), "N1_total": sum(v["N1"] for v in rows.values()), "N2_total": sum(v["N2"] for v in rows.values()),
       "rows_1to1_per_relation": {f"cap {c}": {"N1+N2": one_to_one(c), "N1 only": one_to_one(c, ("N1",))} for c in (500, 1000, 2000, 3000, 10 ** 9)}, "relations": rows}
json.dump(res, open(OUT, "w"), indent=1)
# the hand check: per kind, one example of each of the 12 relations with the most 1:1 pairs, then a second one until there are 24
rnd, top = random.Random("z1-train-2026-12-08"), sorted(rows, key=lambda r: -rows[r]["pairs_1to1"])[:12]
samp = [(k, r, *x) for k in ("stated", "N1", "N2") for r in top for x in rnd.sample(sorted(POOL[(k, r)]), min(2, len(POOL[(k, r)])))]
json.dump(samp, open(OUT + ".sample.json", "w"), ensure_ascii=False, indent=1)
res["r3r_titles"] = len(r3r); res["r3r_titles_in_a_dev_context"] = len(r3r & dev_titles)
print("R3r titles:", len(r3r), "of which in a DEV context:", len(r3r & dev_titles))
print(json.dumps({k: v for k, v in res.items() if k != "relations"}, indent=1))
for r, v in rows.items():
    print(f"{r:24}", v)
# what the hand check leaves over: dates and nationalities give wrong N1 labels ("English" for British, a year that differs from Wikidata)
SAFE = ["father", "spouse", "place of birth", "composer", "mother", "place of death", "educated at", "cause of death", "producer", "sibling", "employer",
        "award received", "child", "place of burial"]
for cap in (1000, 2000, 3000, 10 ** 9):
    a = 2 * sum(min(rows[r]["stated"], rows[r]["N1"] + rows[r]["N2"], cap) for r in SAFE)
    b = 2 * sum(min(rows[r]["stated"], rows[r]["N2"], cap) for r in ("date of death", "country of citizenship", "country of origin"))
    print(f"checked 1:1 rows, cap {cap}: {a} + {b} (N2 only) = {a + b}; the 14 relations with N1 only: {2 * sum(min(rows[r]['stated'], rows[r]['N1'], cap) for r in SAFE)}")
REV = {"father": ["child"], "mother": ["child"], "child": ["father", "mother"], "spouse": ["spouse"], "sibling": ["sibling"]}
kin = [t for t in dev_tr if t[1] in REV]
print("DEV kin triples", len(kin), "whose reverse is kept in TRAIN", sum(any((o, q, s) in kept_facts for q in REV[r]) for s, r, o in kin))
