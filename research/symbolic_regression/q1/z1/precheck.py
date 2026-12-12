"""Z1 pre-check (PLAN_Z1_precheck.md): which lists of R3r does code correct against checked 2Wiki facts? CPU, no model.
  draw  DATA_IDS.zip SAFE_TRAIN.txt R3R_TRAIN.jsonl DEMONYMS.jsonl OUT_DIR N   N unseen TRAIN paragraphs, those of TRAIN questions drawn at random with equal shares per type, as in every Z1 set
                                                                       -> OUT_DIR/paragraphs.json (for q1_read_v2.py: one pseudo-question per paragraph, four equal "types") and OUT_DIR/facts.json
  dry   DATA_IDS.zip SAFE_DEV.txt DEMONYMS.jsonl DEV_SET.json ... -- OUT_DIR   the same two files for the paragraphs of spent DEV questions (self-test and forecast only)
  count OUT_DIR RT READS.jsonl ... -- OUT.json                         the corrections and the stop rule's first half
  confirm OUT_DIR RT COUNT.json MODEL_DIR CACHE OUT.json               reported only: which corrections an extractive reader not trained by us (deberta-v3-base-squad2) gives too
  sheet OUT_DIR COUNT.json JUDGE_DIR                                   the blind reader's items: SAMPLE corrections + CONTROLS facts R3r has right
  judge COUNT.json JUDGE_DIR [CONFIRM.json]                                           the stop rule's second half
One LIST = R3r's output for one paragraph. One CORRECTION = one (paragraph, relation). A checked fact = a TRAIN triple about the paragraph's own entity, not only from questions that SAFE calls noisy, whose value
stands in the paragraph letter for letter, in a sentence with a cue word of the relation (build_planb_rows.py's rule "stated"); only plan B's 22 relations, whose labels were hand-checked; no demonym as a place."""
import collections
import json
import random
import re
import sys
import unicodedata
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED, SAMPLE, CONTROLS, NEED_LISTS, MAX_WRONG = "z1-precheck-2026-12-08", 100, 50, 100, 0.10
# relations with one value by nature: another value contradicts the fact and is replaced. Everywhere else the missing value is added and the list keeps its own.
ONE = {"father", "mother", "date of birth", "date of death", "place of birth", "place of death", "place of burial", "cause of death", "inception", "country"}
PLACES = {"place of birth", "place of death", "place of burial", "country"}
HANDCHECKED = {"father", "spouse", "place of birth", "composer", "mother", "place of death", "educated at", "cause of death", "producer", "sibling", "employer", "award received", "child", "place of burial",
               "date of death", "country of citizenship", "country of origin", "director", "country", "date of birth", "publication date", "performer"}   # build_planb_rows.py SAFE14 + N2ONLY + NONEG
DEMONYM = set()


def rules(zip_p=None):
    """norm, stream, triples, CUE, PAR, verbatim from train_counts.py (as in build_planb_rows.py)"""
    s = (HERE / "train_counts.py").read_text()
    ns = {"collections": collections, "json": json, "re": re, "unicodedata": unicodedata, "__import__": __import__, "Z": zipfile.ZipFile(zip_p) if zip_p else None}
    exec(s[s.index("def norm(s):"):s.index("# ---------- DEV and TEST")], ns)
    exec(s[s.index('PAR = r"'):s.index("WORK = {")], ns)
    return ns


def cue_ok(ns, r, sent):
    cue = ns["CUE"].get(r)
    if cue is None or cue == "COUNTRY":
        return True
    return bool(re.search(cue.replace("|PAR", ""), sent.lower())) or ("PAR" in cue and bool(re.search(ns["PAR"], sent)))


def spot(ns, r, v, text):
    """the first place where v stands letter for letter in a sentence with a cue word; -1 if none"""
    ends = [m.end() for m in re.finditer(r"[.!?]\s+(?=[A-Z\"])", text)] + [len(text)]
    for m in re.finditer(r"(?<!\w)" + re.escape(v) + r"(?!\w)", text):
        a = m.start()
        if cue_ok(ns, r, text[max([0] + [e for e in ends if e <= a]):min(e for e in ends if e > a)]):
            return a
    return -1


def entity(t):
    return re.sub(r"\s*\(.*?\)\s*$", "", t).strip()


def collect(ns, recs, noisy):
    """paragraph and title by entity id; values by (id, relation): {text: [object id, from a clean question]}"""
    title, para, vals = {}, {}, collections.defaultdict(dict)
    for x in recs:
        bad = " ".join(x["question"].split()) in noisy
        ctx = {t: " ".join(s) for t, s in x["context"]}
        sup, ids = list(dict.fromkeys(t for t, _ in x["supporting_facts"])), [i for i in x["entity_ids"].split("_") if i]
        if len(sup) == len(ids):
            for t, i in zip(sup, ids):
                if t in ctx:
                    title.setdefault(i, t); para.setdefault(i, ctx[t])
        for (s, r, o), e in zip(ns["triples"](x), x["evidences"]):
            old = vals[(s, r)].get(e[2], [o, False])
            vals[(s, r)][e[2]] = [old[0], old[1] or not bad]
    return title, para, vals


def write(ns, out, order, title, para, vals):
    """paragraphs.json and facts.json for the entity ids in order"""
    need = {o for i in order for (s, _r), v in (((i, r), vals[(i, r)]) for r in REL[i]) for o, _c in v.values()}
    alias = {}
    for line in ns["Z"].open("data_ids/id_aliases.json"):
        d = json.loads(line)
        if d["Q_id"] in need:
            alias[d["Q_id"]] = d["aliases"] + d["demonyms"]
    types = ("compositional", "comparison", "inference", "bridge_comparison")
    per = len(order) // 4
    qs, facts = [], {}
    for n, i in enumerate(order):
        t, text = title[i], para[i]
        qs.append({"_id": f"P{n:04d}", "type": types[min(n // max(1, per), 3)], "question": "", "context": [[t, [text]]], "supporting_facts": [[t, 0]], "evidences": []})
        f = {}
        for r in sorted(REL[i] & HANDCHECKED):
            v = vals[(i, r)]
            good = {o: spot(ns, r, o, text) for o, (_q, clean) in v.items() if clean and ns["norm"](o) and ns["norm"](o) != ns["norm"](entity(t))
                    and not (r.startswith("place") and ns["norm"](o) in DEMONYM)}
            good = sorted((a, o) for o, a in good.items() if a >= 0)
            if good:
                f[r] = {"checked": [o for _a, o in good], "known": sorted(set(v) | {a for q, _c in v.values() for a in alias.get(q, [])}), "aliases": {o: alias.get(v[o][0], []) for _a, o in good}}
        facts[f"P{n:04d}"] = {"entity": i, "title": t, "text": text, "facts": f}
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    json.dump(qs, open(out / "paragraphs.json", "w"), ensure_ascii=False)
    json.dump(facts, open(out / "facts.json", "w"), ensure_ascii=False, indent=0)
    c = collections.Counter(r for x in facts.values() for r in x["facts"])
    return {"paragraphs": len(qs), "with_a_checked_fact": sum(bool(x["facts"]) for x in facts.values()), "checked_pairs": sum(c.values()), "by_relation": dict(c.most_common())}


REL = collections.defaultdict(set)


def load_demonyms(ns, p):
    DEMONYM.update(ns["norm"](w) for line in open(p) for w in json.loads(line)["demonyms"])


def draw(zip_p, safe_p, r3r_p, dem_p, out, n):
    ns = rules(zip_p); norm = ns["norm"]
    load_demonyms(ns, dem_p)
    key = lambda s: norm(s)[:400]  # noqa: E731
    ht, hx, hi = set(), set(), set()
    for name in ("dev", "test"):
        for x in ns["stream"](f"data_ids/{name}.json"):
            for t, s in x["context"]:
                ht.add(norm(t)); hx.add(key(" ".join(s)))
            hi |= {q for q in x["entity_ids"].split("_") if q}
    rt, rx = set(), set()
    for line in open(r3r_p):
        x = json.loads(line); rt.add(norm(x["meta"]["title"]))
        u = x["messages"][1]["content"]; rx.add(key(u[len("Text:\n"):u.index("\n\nWrite every fact")]))
    noisy = {" ".join(x.split()) for x in open(safe_p) if x.strip()}
    by_type = collections.defaultdict(list)

    def train():
        for x in ns["stream"]("data_ids/train.json"):
            by_type[x["type"]].append((x["_id"], [i for i in x["entity_ids"].split("_") if i]))
            yield x
    title, para, vals = collect(ns, train(), noisy)
    for s, r in vals:
        REL[s].add(r)
    why, pool, seen = collections.Counter(), [], set()
    for i in sorted(title):
        t, k = norm(title[i]), key(para[i])
        w = "DEV or TEST" if i in hi or t in ht or k in hx else "R3r trained on it" if t in rt or k in rx else "same paragraph twice" if k in seen or t in seen else "empty" if not k else ""
        if w:
            why[w] += 1
        else:
            pool.append(i); seen |= {k, t}
    ok, rnd, order, taken, asked = set(pool), random.Random(SEED), [], set(), collections.Counter()
    lists = {t: rnd.sample(sorted(v), len(v)) for t, v in sorted(by_type.items())}
    k = 0
    while len(order) < int(n):                                                  # one question of each type in turn; its unseen paragraphs
        for t in lists:
            new = [i for i in lists[t][k][1] if i in ok and i not in taken][:int(n) - len(order)]
            order += new; taken |= set(new); asked[t] += bool(new)
        k += 1
    res = write(ns, out, order, title, para, vals)
    over = {"DEV/TEST title": sum(norm(title[i]) in ht for i in order), "DEV/TEST text": sum(key(para[i]) in hx for i in order), "DEV/TEST id": sum(i in hi for i in order),
            "R3r title": sum(norm(title[i]) in rt for i in order), "R3r text": sum(key(para[i]) in rx for i in order), "twice": len(order) - len(set(order))}
    print(json.dumps({"train_paragraphs": len(title), "left_out": why, "pool": len(pool), "questions_drawn": dict(asked), "overlap_of_the_sample": over, "with_and_in_a_checked_value": sum(
        " and " in o for x in json.load(open(Path(out) / "facts.json")).values() for f in x["facts"].values() for o in f["checked"])} | res, indent=1))


def dry(zip_p, safe_p, dem_p, sets, out):
    ns = rules(zip_p)
    load_demonyms(ns, dem_p)
    want = {q["_id"] for p in sets for q in json.load(open(p))}
    recs = [x for x in ns["stream"]("data_ids/dev.json") if x["_id"] in want]
    noisy = {" ".join(x.split()) for x in open(safe_p) if x.strip()}
    title, para, vals = collect(ns, recs, noisy)
    for s, r in vals:
        REL[s].add(r)
    print(json.dumps({"questions": len(recs)} | write(ns, out, sorted(title), title, para, vals), indent=1))


def runtime(rt_dir):
    sys.path.insert(0, str(HERE))
    sys.argv = ["ask_pipeline.py", "x", "x", "x", rt_dir, "precheck", "x", "x", "x"]
    import ask_pipeline as P
    return P, P.L.Runtime()


def compare(P, rt, rel, fact, got, text):
    """(class, values added, values removed). right | and (a checked name cut at "and") | level (a place and the larger place it stands next to) | wrong (one-valued: another value) | missing"""
    Q = P.Q
    n = Q.norm
    checked = fact["checked"]
    cut = [(g, c) for g in got for c in checked if " and " in c and n(c).startswith(n(g) + " and ")]
    if cut and not any(n(g) == n(c) for g in got for c in checked):
        return "and", [cut[0][1]], [cut[0][0]]
    if any(P.same(rt, g, k) for g in got for k in fact["known"]):
        return "right", [], []
    if rel in PLACES and any(re.search(rf"(?<!\w)(?:{re.escape(a)}),?\s+(?:in\s+)?(?:{re.escape(b)})(?!\w)", text) for g in got for c in checked for a, b in ((g, c), (c, g))):
        return "level", [], []
    if got and rel in ONE:
        return "wrong", checked[:1], sorted(set(got))
    return "missing", checked, []


def count(out_dir, rt_dir, reads_p, res_p):
    P, rt = runtime(rt_dir)
    facts = json.load(open(Path(out_dir) / "facts.json"))
    reads = {}
    for p in reads_p:
        for line in open(p):
            x = json.loads(line)
            for rd in x["reads"]:
                reads.setdefault((x["id"], rd["title"]), rd)
                reads.setdefault(rd["title"], rd)
    items, rows, unread, loops = [], collections.defaultdict(collections.Counter), [], 0
    for pid, x in facts.items():
        rd = reads.get((pid, x["title"])) or reads.get(x["title"])
        if rd is None:
            unread.append(pid)
            continue
        loops += rd["stats"]["stopped_repetition"]
        mine = [t for t in rd["triples"] if P.Q.norm(t[0]) == P.Q.norm(entity(x["title"])) or P.S.name_tokens(t[0]) & P.S.name_tokens(x["title"])]
        for r, f in x["facts"].items():
            got = [t[2] for t in mine if t[1] == r]
            c, add, rem = compare(P, rt, r, f, got, x["text"])
            rows[r][c] += 1
            items.append({"id": pid, "title": x["title"], "rel": r, "class": c, "add": add, "remove": rem, "got": got, "checked": f["checked"], "aliases": sum(f["aliases"].values(), [])})
    by = lambda cs: {i["id"] for i in items if i["class"] in cs}  # noqa: E731
    read = len(facts) - len(unread)
    tot = collections.Counter(i["class"] for i in items)
    res = {"lists": read, "unread": len(unread), "stopped_in_a_loop": loops, "lists_with_a_checked_fact": sum(bool(x["facts"]) for p, x in facts.items() if p not in set(unread)), "checked_pairs": len(items), "classes": tot,
           "corrections": tot["wrong"] + tot["missing"], "LISTS_TO_CORRECT": len(by({"wrong", "missing"})), "lists_wrong_value": len(by({"wrong"})), "lists_missing_value": len(by({"missing"})),
           "corrections_where_R3r_lists_nothing": sum(i["class"] == "missing" and not i["got"] for i in items), "lists_only_and": len(by({"and"}) - by({"wrong", "missing"})), "corrections_whose_value_contains_and": sum(any(" and " in v for v in i["add"]) for i in items if i["class"] in ("wrong", "missing")),
           "checked_pairs_whose_value_contains_and": sum(any(" and " in v for v in i["checked"]) for i in items), "by_relation": {r: dict(c) for r, c in sorted(rows.items(), key=lambda z: -z[1]["wrong"] - z[1]["missing"])}}
    res["first_half"] = "INCOMPLETE" if unread else "go on to the hand check" if res["LISTS_TO_CORRECT"] >= NEED_LISTS else "STOP: too few lists"
    json.dump(res | {"items": items}, open(res_p, "w"), ensure_ascii=False, indent=0)
    print(json.dumps(res, indent=1))


def confirm(out_dir, rt_dir, count_p, model, cache, res_p):
    P, rt = runtime(rt_dir)
    P.MODEL, P.CACHE = model, cache
    ask, facts, yes = P.Reader(), json.load(open(Path(out_dir) / "facts.json")), []
    for i in json.load(open(count_p))["items"]:
        if i["class"] in ("wrong", "missing"):
            a = ask(i["rel"], i["title"], facts[i["id"]]["text"])
            if a["answered"] and any(P.same(rt, a["span"], v) for v in i["checked"] + i["aliases"]):
                yes.append([i["id"], i["rel"]])
    json.dump(yes, open(res_p, "w"))
    print({"confirmed_corrections": len(yes), "lists": len({p for p, _r in yes})})


def ask_forms():
    s, ns = (HERE / "probe_qa.py").read_text(), {}
    exec(s[s.index("ASK = {"):s.index("def run(")], ns)
    return ns["ASK"]


def sheet(out_dir, count_p, jdir):
    facts, d, ask, rnd = json.load(open(Path(out_dir) / "facts.json")), json.load(open(count_p)), ask_forms(), random.Random(SEED + "-hand")
    fix = [i for i in d["items"] if i["class"] in ("wrong", "missing")]
    ok = [i for i in d["items"] if i["class"] == "right"]
    pick = [dict(i, part="correction") for i in rnd.sample(fix, min(SAMPLE, len(fix)))] + [dict(i, part="control") for i in rnd.sample(ok, min(CONTROLS, len(ok)))]
    rnd.shuffle(pick)
    jdir = Path(jdir); key = {}
    half = (len(pick) + 1) // 2
    for h, part in (("r1", pick[:half]), ("r2", pick[half:])):
        (jdir / h).mkdir(parents=True)
        its = []
        for i in part:
            c = f"H{len(key) + 1:03d}"
            key[c] = dict(i, half=h)
            its.append({"item": c, "question": ask[i["rel"]].format(entity(i["title"])), "paragraph": facts[i["id"]]["text"]})
        json.dump(its, open(jdir / h / "items.json", "w"), ensure_ascii=False, indent=0)
    json.dump(key, open(jdir / "key.json", "w"), ensure_ascii=False, indent=0)
    print({"corrections": len(fix), "sampled": sum(k["part"] == "correction" for k in key.values()), "controls": sum(k["part"] == "control" for k in key.values())})


def toks(s):
    return set(re.sub(r"[^a-z0-9 ]", " ", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()).split())


def alike(a, b):
    x, y = toks(a), toks(b)
    return bool(x and y and (x <= y or y <= x))


def backed(k, vals):
    """does the blind reader back the item? a correction: every added value is named and no removed one; a control: a checked value (or a value R3r gave) is named"""
    named = lambda v: any(alike(v, w) for w in vals)  # noqa: E731
    if k["part"] == "control":
        return any(named(v) for v in k["checked"] + k["aliases"] + k["got"])
    return all(named(v) or (len(k["add"]) == 1 and any(named(a) for a in k["aliases"])) for v in k["add"]) and not any(named(v) for v in k["remove"])


def judge(count_p, jdir, conf_p=None):
    """readers' labels r1/labels.json, r2/labels.json: {"H001": ["value", ...]}, [] = not stated. Items they do not back go to the second judge (second/items.json), whose yes/no decides (second/labels.json)"""
    jdir = Path(jdir); key = json.load(open(jdir / "key.json"))
    lab = {}
    for h in ("r1", "r2"):
        lab |= json.load(open(jdir / h / "labels.json"))
    assert set(lab) == set(key), "labels incomplete"
    no = [c for c in key if not backed(key[c], lab[c])]
    sec = jdir / "second"
    if not (sec / "labels.json").exists():
        sec.mkdir(exist_ok=True)
        rnd, text = random.Random(SEED + "-second"), {i["item"]: i for h in ("r1", "r2") for i in json.load(open(jdir / h / "items.json"))}
        yes = [c for c in key if c not in no and key[c]["part"] == "correction"]
        pick = no + rnd.sample(yes, min(len(no), len(yes)))                     # as many backed corrections as blinds: the judge cannot tell which items are in doubt
        rnd.shuffle(pick)
        its = []
        for c in pick:
            vs = [("add", v) for v in (key[c]["add"] or key[c]["checked"][:1])] + [("remove", v) for v in key[c]["remove"]]
            rnd.shuffle(vs)
            its += [{"item": f"{c}.{n}", "question": text[c]["question"], "paragraph": text[c]["paragraph"], "value": v, "_role": role} for n, (role, v) in enumerate(vs)]
        json.dump({i["item"]: i.pop("_role") for i in its}, open(jdir / "second_key.json", "w"))
        json.dump(its, open(sec / "items.json", "w"), ensure_ascii=False, indent=0)
        print({"not backed": len(no), "items for the second judge": len(its)})
        return
    role, say = json.load(open(jdir / "second_key.json")), json.load(open(sec / "labels.json"))
    assert set(say) == set(role), "second judge incomplete"
    good = lambda c: all((say[k] is True) == (role[k] == "add") for k in role if k.split(".")[0] == c)  # noqa: E731
    n = collections.Counter()
    wrong = []
    for c, k in key.items():
        ok = good(c) if c in no else True
        n[k["part"], "n"] += 1; n[k["part"], "wrong"] += not ok
        n[k["part"], "wrong", k["class"]] += not ok
        if not ok:
            wrong.append({"item": c, "reader": lab[c], "second": {x: say[x] for x in say if x.split(".")[0] == c}} | {x: k[x] for x in ("part", "title", "rel", "class", "add", "remove", "got", "checked")})
    blind = {c for c in {k.split(".")[0] for k in role} if c not in no}
    share = n["correction", "wrong"] / max(1, n["correction", "n"])
    d = json.load(open(count_p))
    res = {"first_half": d["first_half"], "corrections_judged": n["correction", "n"], "wrong": n["correction", "wrong"], "share_wrong": round(share, 4), "wrong_by_class": {c: n["correction", "wrong", c] for c in ("wrong", "missing")},
           "judged_by_class": dict(collections.Counter(k["class"] for k in key.values() if k["part"] == "correction")), "controls": n["control", "n"], "controls_not_backed": n["control", "wrong"],
           "not_backed_by_the_reader": len(no), "backed_ones_the_second_judge_rejects": sum(not good(c) for c in blind), "of_backed_ones_shown": len(blind)}
    if conf_p:
        yes, bad = {tuple(x) for x in json.load(open(conf_p))}, {w["item"] for w in wrong}
        sub = [c for c, k in key.items() if k["part"] == "correction" and (k["id"], k["rel"]) in yes]
        res["reported_only_confirmed"] = {"lists": len({p for p, _r in yes}), "judged": len(sub), "wrong": sum(c in bad for c in sub)}
    res["OUTCOME"] = d["first_half"] if not d["first_half"].startswith("go") else "STOP: too many corrections are wrong" if share > MAX_WRONG else "GO: step 2 can be put to the user"
    json.dump(res | {"wrong_items": wrong}, open(jdir / "result.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    c, *a = sys.argv[1:]
    cutat = a.index("--") if "--" in a else None
    if c == "draw":
        draw(*a)
    elif c == "dry":
        dry(a[0], a[1], a[2], a[3:cutat], a[cutat + 1])
    elif c == "count":
        count(a[0], a[1], a[2:cutat], a[cutat + 1])
    elif c == "confirm":
        confirm(*a)
    elif c == "sheet":
        sheet(*a)
    elif c == "judge":
        judge(*a)
