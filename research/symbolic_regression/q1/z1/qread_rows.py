"""Z1 question-aware reader (DRAFT_PREREG_Z1_qread.md): training rows, reading items, controls. CPU, no model.
  train DATA_IDS.zip SAFE_TRAIN.txt DEMONYMS.jsonl RT OUT_DIR N_COMP TEST.json USED.json ...    OUT_DIR/split/train.jsonl (the 0.6B reader), OUT_DIR/span/{train,held}.jsonl (the span arm, same questions)
  items RT OUT.json SET.json ...                                               the chain questions of these sets with their gold paragraphs, for qread_read.py
  controls RT OUT_DIR SET.json ...                                             a.json (near-miss name in paragraph 1), b.json (no paragraphs), c.json (start paragraph dropped), a_sheet.txt to check by hand
A TRAIN question is used if it is a chain question with two facts, not SAFE-noisy, shares no gold paragraph (Wikidata id, title, text), linked entity pair or wording with TEST or USED, and both values are STATED: in their
subject's own paragraph, letter for letter, in a sentence with a cue word of the relation (precheck.spot; for relations without cue words: letter for letter); no demonym as a place; prompt and target at most MAX_CHARS characters (8 GB of GPU memory).
Target: both facts in R3r's notation, one name per entity: the first subject as the question has it (the program's own template), the second subject as the first object.
NO-LINK rows (NOLINK of all): the second paragraph is another question's, about another entity that has the same second relation; the target is the first fact alone."""
import collections
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SEED, NOLINK, HELD, MAX_CHARS = "z1-qread-2026-12-09", 0.15, 0.03, 6000
CHAIN = ("compositional", "inference")
RELS = ['director', 'date of birth', 'father', 'date of death', 'publication date', 'country of citizenship', 'place of birth', 'spouse', 'mother', 'place of death', 'country of origin', 'country', 'performer', 'composer',
        'educated at', 'place of burial', 'employer', 'inception', 'award received', 'child', 'sibling', 'cause of death', 'founded by', 'producer', 'publisher', 'occupation', 'creator', 'has part', 'editor', 'presenter',
        'manufacturer', 'student of', 'doctoral advisor', 'record label']          # d0_docs.RELS
SYSTEM = "You translate between English text and logic facts precisely. Never invent facts that the text does not state."   # d0_docs.SYSTEM
FACT = re.compile(r'([a-z_]+)\(\s*"([^"]*)"\s*,\s*"([^"]*)"\s*\)')                    # d0_docs.FACT


def prompt(question, paras):
    text = "\n\n".join(f"{t}: {x}" for t, x in paras)
    return (f"Text:\n{text}\n\nQuestion: {question}\n\nWrite the two facts that answer the question as lines relation(\"Subject\", \"Object\"). using only these relations: "
            f"{', '.join(r.replace(' ', '_') for r in RELS)}. Leave out a fact that the text does not state. Nothing else.")


def lines(tr):
    return "\n".join(f'{r.replace(" ", "_")}("{s}", "{o}").' for s, r, o in tr)


def parse(txt):
    inv = {r.replace(" ", "_"): r for r in RELS}
    return [[s, inv[p], o] for p, s, o in FACT.findall(txt) if p in inv]


def gold_paras(x):
    """the gold paragraphs in the order of the question's ten paragraphs, not in the order of the hops"""
    sup = {t for t, _ in x["supporting_facts"]}
    return [(t, " ".join(s)) for t, s in x["context"] if t in sup]


def runtime(rt_dir):
    import qread_counts as N
    return N.runtime(rt_dir)


def start_name(rt, x):
    m = rt.matcher(x["question"])
    return m[1][0] if m and m[0][0] == x["type"] and m[1] else x["evidences"][0][0]


def train(zip_p, safe_p, dem_p, rt_dir, out, n_comp, test_p, used_p):
    import precheck as C
    P, rt = runtime(rt_dir)
    ns = C.rules(zip_p); norm = ns["norm"]
    C.load_demonyms(ns, dem_p)
    key = lambda s: norm(s)[:400]  # noqa: E731
    noisy = {" ".join(x.split()) for x in open(safe_p) if x.strip()}
    ban_ids = {q["_id"] for p in [test_p] + used_p for q in json.load(open(p))}
    B = collections.defaultdict(set)

    def info(x):
        sup = list(dict.fromkeys(t for t, _ in x["supporting_facts"])); ctx = {t: " ".join(s) for t, s in x["context"]}
        return {"ids": {i for i in x["entity_ids"].split("_") if i}, "t": {norm(t) for t in sup}, "x": {key(ctx[t]) for t in sup if t in ctx},
                "pairs": {frozenset((s, o)) for s, r, o in ns["triples"](x) if r not in ns["DATES"]}, "q": {norm(x["question"])}}
    seen = 0
    for x in ns["stream"]("data_ids/dev.json"):
        if x["_id"] in ban_ids:
            seen += 1
            for k, v in info(x).items():
                B[k] |= v
    assert seen == len(ban_ids), (seen, len(ban_ids))
    why, pool, by_rel2 = collections.Counter(), collections.defaultdict(list), collections.defaultdict(list)
    for x in ns["stream"]("data_ids/train.json"):
        if x["type"] not in CHAIN:
            continue
        f = info(x)
        if any(f[k] & B[k] for k in f):
            why["shares a paragraph, pair or wording"] += 1; continue
        if len(x["evidences"]) != 2 or " ".join(x["question"].split()) in noisy:
            why["noisy or not two facts"] += 1; continue
        ctx = {t: " ".join(s) for t, s in x["context"]}
        sup, ids = list(dict.fromkeys(t for t, _ in x["supporting_facts"])), [i for i in x["entity_ids"].split("_") if i]
        by = dict(zip(ids, sup)) if len(ids) == len(sup) else {}
        own = []
        for (sid, _r, _o), (s, r, o) in zip(ns["triples"](x), x["evidences"]):
            t = by.get(sid) or next((a for a in sup if norm(a) == norm(s) or norm(C.entity(a)) == norm(C.entity(s))), None)
            own.append((t, C.spot(ns, r, o, ctx[t]) if t in ctx else -1))
        if any(a < 0 for _t, a in own) or own[0][0] == own[1][0] or any(r not in RELS or (r.startswith("place") and norm(o) in C.DEMONYM) for _s, r, o in x["evidences"]):
            why["a value is not stated"] += 1; continue
        (s1, r1, o1), (_s2, r2, o2) = x["evidences"]
        tr = [[start_name(rt, x), r1, o1], [o1, r2, o2]]
        if parse(lines(tr)) != tr:
            why["not writable"] += 1; continue
        if len(prompt(x["question"], gold_paras(x))) + len(lines(tr)) + len(SYSTEM) > MAX_CHARS:
            why["too long"] += 1; continue
        row = {"id": x["_id"], "type": x["type"], "question": x["question"], "paras": gold_paras(x), "tr": tr, "second": own[1][0], "spot": own[1][1], "pair": sorted(f["ids"])}
        pool[x["type"]].append(row); by_rel2[r2].append((own[1][0], ctx[own[1][0]]))
    rnd = random.Random(SEED)
    for t in pool:
        rnd.shuffle(pool[t])
    take = pool["compositional"][:int(n_comp)] + pool["inference"]
    rows, span = [], []

    def add(q, paras, tr, kind, start=-1):
        rows.append({"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt(q["question"], paras)}, {"role": "assistant", "content": lines(tr)}],
                     "meta": {"task": f"qread_{kind}", "id": q["id"], "type": q["type"]}})
        c, at = "", -1
        for t, x in paras:
            c += f"{t}: "
            if kind == "read" and t == q["second"]:
                at = len(c) + start
            c += x + "\n\n"
        o2 = q["tr"][1][2] if kind == "read" else ""
        assert kind != "read" or c[at:at + len(o2)] == o2
        span.append({"question": q["question"], "context": c.strip(), "answer": o2, "start": at, "kind": kind, "qid": q["id"], "rel": q["tr"][1][1]})
    for q in take:
        add(q, q["paras"], q["tr"], "read", q["spot"])
    n_no, cand = int(NOLINK * (len(take) + len(pool["inference"])) / (1 - NOLINK)), pool["compositional"][int(n_comp):] + pool["inference"]
    rnd.shuffle(cand)
    for q in cand:
        if n_no <= 0:
            break
        o1, o2 = q["tr"][0][2], q["tr"][1][2]
        for _ in range(20):
            t, x = rnd.choice(by_rel2[q["tr"][1][1]])
            nx = f" {norm(t + ' ' + x)} "
            names = {norm(q["second"]), norm(o1), norm(C.entity(q["second"]))}
            if t not in dict(q["paras"]) and not any(f" {n} " in nx for n in names if n) and f" {norm(o2)} " not in nx and not (set(norm(o1).split()) & set(norm(C.entity(t)).split())):
                if sum(len(b) for _a, b in q["paras"]) + len(x) > MAX_CHARS - 1500:
                    continue
                add(q, [(t, x) if a == q["second"] else (a, b) for a, b in q["paras"]], q["tr"][:1], "nolink")
                n_no -= 1
                break
    for q in pool["inference"]:                                               # the thin type twice
        add(q, q["paras"], q["tr"], "read", q["spot"])
    rnd.shuffle(rows)
    o = Path(out); (o / "split").mkdir(parents=True, exist_ok=True); (o / "span").mkdir(exist_ok=True)
    with open(o / "split/train.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    qs = sorted({s["qid"] for s in span}); rnd.shuffle(qs); held = set(qs[:int(HELD * len(qs))])
    for name, sel in (("train", [s for s in span if s["qid"] not in held]), ("held", [s for s in span if s["qid"] in held])):
        rnd.shuffle(sel)
        with open(o / f"span/{name}.jsonl", "w", encoding="utf-8") as f:
            f.writelines(json.dumps({"id": f"{name}{n}"} | s, ensure_ascii=False) + "\n" for n, s in enumerate(sel))
    (o / "run.json").write_text(json.dumps({"base_model": "Qwen/Qwen3-0.6B", "kit": "Z1 question-aware reader, stated values", "rows": len(rows)}))
    tst = {q["_id"] for q in json.load(open(test_p))}
    used_rows = {r["meta"]["id"] for r in rows}
    over = collections.Counter()
    for q in take + cand:
        if q["id"] in used_rows:
            over["rows checked"] += 1
            over["Wikidata id"] += bool(set(q["pair"]) & B["ids"]); over["title"] += any(norm(t) in B["t"] for t, _ in q["paras"]); over["text"] += any(key(x) in B["x"] for _t, x in q["paras"])
            over["question"] += norm(q["question"]) in B["q"]
    chars = [sum(len(m["content"]) for m in r["messages"]) for r in rows]
    print(json.dumps({"banned_questions": len(ban_ids), "of_these_test": len(tst), "overlap_with_banned": over, "left_out": why, "eligible": {t: len(v) for t, v in pool.items()}, "rows": len(rows), "kinds": collections.Counter((r["meta"]["task"] + " " + r["meta"]["type"]) for r in rows),
                      "first_relations": collections.Counter(q["tr"][0][1] for q in take).most_common(8), "second_relations": collections.Counter(q["tr"][1][1] for q in take).most_common(12),
                      "chars_mean": round(sum(chars) / len(chars)), "chars_max": max(chars)}, indent=1))


def chain(sets):
    return [x for p in sets for x in json.load(open(p)) if x["type"] in CHAIN]


def items(out, sets):
    it = [{"id": x["_id"], "type": x["type"], "question": x["question"], "paras": gold_paras(x)} for x in chain(sets)]
    json.dump(it, open(out, "w"), ensure_ascii=False)
    print({"items": len(it), "prompt_chars_max": max(len(prompt(i["question"], i["paras"])) for i in it)})


def controls(rt_dir, out, sets):
    P, rt = runtime(rt_dir)
    Q, L = P.Q, P.L
    rnd, qs = random.Random(SEED + "-controls"), chain(sets)
    o = Path(out); o.mkdir(parents=True, exist_ok=True)
    pick = rnd.sample(sorted(qs, key=lambda x: x["_id"]), 100)
    item = lambda x, paras, **k: {"id": x["_id"], "type": x["type"], "question": x["question"], "paras": paras} | k  # noqa: E731

    def start_para(x):
        s = x["evidences"][0][0]
        return next((t for t, _ in gold_paras(x) if t == s or Q.norm(t) == Q.norm(s)), None)
    json.dump([item(x, []) for x in pick], open(o / "b.json", "w"), ensure_ascii=False)
    c = [(x, start_para(x)) for x in pick]
    json.dump([item(x, [p for p in gold_paras(x) if p[0] != t]) for x, t in c if t], open(o / "c.json", "w"), ensure_ascii=False)
    # a: only the bridge's first name is another one, in paragraph 1; paragraph 2 stays. "Harold Stevens" directed it, the biography is Robert Stevens's
    WORK = ("director", "composer", "performer")                              # people of works: no kinship, no gender, no rulers
    firsts = sorted({e[2].split()[0] for x in qs for e in x["evidences"][:1] if e[1] in WORK and len(e[2].split()) == 2 and re.fullmatch(r"[A-Z][a-z]{3,}", e[2].split()[0])})
    a, sheet = [], []
    for x in rnd.sample(sorted(qs, key=lambda x: x["_id"]), len(qs)):
        s, r, name = x["evidences"][0]
        t = start_para(x)
        w = name.split()
        text = dict(gold_paras(x)).get(t, "")
        second = next((p for p in gold_paras(x) if p[0] != t), None)
        if r not in WORK or len(w) != 2 or not re.fullmatch(r"[^\W\d_][\w'’-]{2,}", w[1]) or not re.fullmatch(r"[A-Z][a-z]{3,}", w[0]) or name not in text or second is None or not L.joins(name, second[0]):
            continue
        if re.search(r"\b" + re.escape(w[0]) + r"\b", text.replace(name, "")) or w[0] in x["question"] or w[1] in x["question"]:
            continue
        new = rnd.choice([f for f in firsts if f[0] != w[0][0] and f not in second[1] and f not in text and f not in x["question"]])
        paras = [(p, y.replace(name, f"{new} {w[1]}")) if p == t else (p, y) for p, y in gold_paras(x)]
        a.append(item(x, paras, old=name, new=f"{new} {w[1]}"))
        sheet.append(f"{len(a)}. {x['question']}\n   {name} -> {new} {w[1]} | {r} | gold answer {x['answer']}\n   [{t}] " + dict(paras)[t] + f"\n   [{second[0]}] {second[1][:300]}\n")
        if len(a) == 50:
            break
    # hand check of the 50 (09.12.2026): in three the second paragraph still gives the link away (the band, or the work's characters); and by code, every one whose second paragraph names the work itself
    hand = ("Grodan Boll", "The Red Telephone", "Waspman")
    n0, by = len(a), {x["_id"]: x for x in qs}
    a = [i for i in a if not any(h in i["question"] for h in hand) and Q.norm(start_para(by[i["id"]])) not in Q.norm(next(y for p, y in i["paras"] if p != start_para(by[i["id"]])) + " .")]
    print("a: drawn", n0, "kept", len(a))
    json.dump(a, open(o / "a.json", "w"), ensure_ascii=False)
    (o / "a_sheet.txt").write_text("\n".join(sheet))
    print({"a": len(a), "b": len(pick), "c": sum(bool(t) for _x, t in c)})


if __name__ == "__main__":
    c, *v = sys.argv[1:]
    if c == "train":
        train(*v[:7], v[7:])
    elif c == "items":
        items(v[0], v[1:])
    elif c == "controls":
        controls(v[0], v[1], v[2:])
