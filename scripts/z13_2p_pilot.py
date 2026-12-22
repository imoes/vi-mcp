"""Z13-2P development pilot (PREREG_Z13_2P_DRAFT v2 §4, §4a): intent cards, fixed rules 1-5, leak check, back-mapping,
rewrites, exclusion and the pilot report. No model call is made here: writers and back-mappers are separate sessions; this
script writes their prompts and checks their outputs. Counts only in the report, no names.

  python3 z13_2p_pilot.py PILOT_DIR init Z13_2_DATA_DIR       # config, glossary check, cards (386 = 193 dev items x P1, P2)
  python3 z13_2p_pilot.py PILOT_DIR writer-prompts ROUND      # batches of <= 25 cards that need a text in ROUND -> prompts/
  python3 z13_2p_pilot.py PILOT_DIR writer-ingest ROUND       # outputs/w<ROUND>-*.jsonl -> attempts, rules, leak
  python3 z13_2p_pilot.py PILOT_DIR backmap-prompts ROUND     # every attempt of ROUND, seeded order, batches of <= 50
  python3 z13_2p_pilot.py PILOT_DIR backmap-ingest ROUND      # outputs/b<ROUND>-*.jsonl -> back-mapping, decisions
  python3 z13_2p_pilot.py PILOT_DIR report

Decisions (§4): a rule or leak failure is rewritten at most twice, then the card is excluded as "not paraphrasable" with its
rule; a back-mapping mismatch is rewritten once (only if no back-mapping rewrite was used); after a back-mapping rewrite any
failure excludes the card with the failing part. Back-mapping runs on every attempt, also on rule failures, so that the
calibration rule of §4a can be applied (it needs back-mapping of paraphrases that fail only Jaccard or length).
"""
import hashlib
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO))
from z13_2_kb import FACT, Kb2, short  # noqa: E402

SEED = "z13-2p-pilot-2026"
JACCARD = 0.5            # §4 rule 2, open until the pilot (§4a)
WORD_CAP = 40            # §4 rule 5, open until the pilot (§4a)
REGISTERS = ("chat message", "ticket text", "terse command", "polite request")
HOST_ROLES = ("node", "host", "guest")
W_BATCH, B_BATCH = 25, 50
PUNCT = ".,;:!?'\"()[]{}<>„“”«»‚‘’`"

WRITER_RULES = """You write questions for a test of how well software understands questions about a server inventory.
For each card below, write one question (or request) that asks for exactly what the card's intent says.
- Write in the card's language: "en" means English, "de" means German. Use the card's register (the style of the text).
- Use your own words. Do not copy the wording of the intent; rephrase it.
- Use every name listed in "names" exactly as written there (same letters, same upper/lower case), each as a whole word.
- Do not mention any other server, machine, service, image or software name.
- One question or request only, at most 40 words. No digits and no numbers, except inside the given names.
- Do not reveal or guess anything the answer depends on: no counts, no names of machines that might be in the answer, no
  operating system names, no verdict.
Output: write all lines to the file named below with the Write tool, one JSON object per line and one line per card:
{"card": "<card id>", "text": "<your question>"}
Use the Write tool exactly once for that file. Use no other tool and do not read any file."""

REWRITE_NOTE = "These cards need a new question. Write a fresh question for each card, following the same instructions."

# Protocol change in the calibration (user decision 29.11.2026, relayed: "Verbotene Wörter nennen (Empfohlen)"): from pilot
# round 3 on, and for the test cards from round 1 on, the writer gets the banned words of rule 1 and the template 4-grams of
# rule 2. Rule 1 itself is unchanged.
BANNED_FROM_ROUND = 3
BANNED_NOTE = """Banned wording (these cards are checked for it automatically):
- Each card lists "banned_words". Do not use any of these words, and no word that begins with one of them (for example,
  if "count" is banned, "counting" and "counts" are banned too; a banned word of at least 4 letters also bans any word it
  begins, so "containers" bans "container"). A banned word of 2-3 letters is banned only as a whole word.
- Do not use any of the banned four-word sequences listed below for the card's language (case does not matter)."""

BACKMAP_RULES = """Below is a list of questions about a server inventory and a list of descriptions A-G of what a question can ask
for. For each question:
- pick the one description that asks for the same thing ("none" if no description fits), and
- fill that description's placeholders (the words in curly braces) with the names as they appear in the question, copied
  exactly.
Output: write all lines to the file named below with the Write tool, one JSON object per line and one line per question:
{"q": "<question id>", "choice": "<letter or none>", "fill": {"<placeholder>": "<name from the question>", ...}}
Use the Write tool exactly once for that file. Use no other tool and do not read any file."""


def seed_of(d):
    return json.loads((Path(d) / "config.json").read_text()).get("seed", SEED)


def jl(p):
    return [json.loads(x) for x in open(p)] if Path(p).exists() else []


def wjl(p, rows):
    Path(p).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def opaque(*parts):
    return hashlib.sha256("/".join(map(str, parts)).encode()).hexdigest()[:10]


def words(s):
    return re.findall(r"[a-zäöüß0-9]+", s.lower())


def word_match(a, ws):           # literal_audit.py (Z13-2 dev/literal_audit.py, 28.11.2026), unchanged
    for w in ws:
        if w == a:
            return True
        s, l_ = (w, a) if len(w) <= len(a) else (a, w)
        if len(s) >= 4 and l_.startswith(s):
            return True
    return False


def strip_names(text, names):
    for n in sorted(names, key=len, reverse=True):
        text = re.sub(re.escape(n), " ", text, flags=re.I)
    return text


def occurs(name, text):           # whole token, case-sensitive; sentence punctuation may follow
    return re.search(r"(?<![\w./:@-])" + re.escape(name) + r"(?![\w/:@-]|\.\w)", text) is not None


def grams(ws, n=4):
    return {tuple(ws[i:i + n]) for i in range(len(ws) - n + 1)}


class Ctx:
    def __init__(self, pdir):
        self.d = Path(pdir)
        self.cfg = json.loads((self.d / "config.json").read_text())
        z2 = Path(self.cfg["z13_2_data"])
        kb = Kb2(z2 / "kb/kb.lp")
        self.hosts = {n.lower() for n in kb.known_names()}
        self.units = {u.lower() for u in kb.known_units()}
        self.images = {i.lower() for i in kb.known_images()}
        self.fqdn = defaultdict(set)
        for line in (z2 / "kb/kb.lp").read_text().splitlines():
            m = FACT.match(line.strip())
            if m and m.group(1) == "kb_src":
                h = json.loads("[" + m.group(2) + "]")[0]
                self.fqdn[short(h)].add(h)
        self.templates = json.loads((REPO / "z13_2_templates.json").read_text())
        self.glossary = {k: v for k, v in json.loads((REPO / "z13_2p_glossary.json").read_text()).items() if k != "_doc"}
        self.all_t = [re.sub(r"\{\w+\}", " ", s) for k, v in self.templates.items() if k != "_doc"
                      for lang in v.values() for s in lang]
        self.t_grams = set().union(*(grams(words(t)) for t in self.all_t))
        self.items = {i["id"]: i for i in jl(z2 / "items" / self.cfg.get("items", "dev_items.jsonl"))}
        self.banned_from = self.cfg.get("banned_from_round", BANNED_FROM_ROUND)

    def norm(self, tok):
        t = tok.strip(PUNCT).lower()
        if t in self.hosts or t in self.units or t in self.images:
            return t
        if "." in t and t.split(".")[0] in self.hosts:
            return t.split(".")[0]
        return t

    def name_class(self, t):
        return "host" if t in self.hosts else "unit" if t in self.units else "image" if t in self.images else None


def glossary_check(c):
    out = {}
    for typ, g in c.glossary.items():
        ws = words(re.sub(r"\{\w+\}", " ", g))
        own = [re.sub(r"\{\w+\}", " ", s) for lang in c.templates[typ].values() for s in lang]
        out[typ] = {"rule1_pred_words": [p for p in typ.split("_") if word_match(p, ws)],
                    "rule2_4grams": len(grams(ws) & c.t_grams),
                    "rule2_max_jaccard_own_type": round(max(jac(ws, words(t)) for t in own), 3)}
        out[typ]["pass"] = not out[typ]["rule1_pred_words"] and not out[typ]["rule2_4grams"] and \
            out[typ]["rule2_max_jaccard_own_type"] <= JACCARD
    return out


def jac(a, b):
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if a | b else 0.0


def init(pdir, z2, items="dev_items.jsonl", banned_from=BANNED_FROM_ROUND, seed=SEED):
    """Pilot: init PILOT_DIR Z13_2_DATA (dev items, list from round 3). Test (PREREG_Z13_2P §4, §5):
    init TEST_DIR Z13_2_DATA test_items.jsonl 1 z13-2p-test-2026 (test items, list from round 1, own seed)."""
    d = Path(pdir)
    (d / "prompts").mkdir(parents=True, exist_ok=True)
    (d / "outputs").mkdir(exist_ok=True)
    (d / "config.json").write_text(json.dumps({"z13_2_data": str(Path(z2).resolve()), "seed": seed, "jaccard": JACCARD,
                                               "word_cap": WORD_CAP, "items": items, "banned_from_round": banned_from},
                                              indent=1) + "\n")
    c = Ctx(d)
    gc = glossary_check(c)
    (d / "glossary_check.json").write_text(json.dumps(gc, indent=1) + "\n")
    if not all(v["pass"] for v in gc.values()):
        print(json.dumps(gc, indent=1))
        sys.exit("glossary fails rules 1-2; fix it before making cards")
    cards = []
    for iid in sorted(c.items):
        it = c.items[iid]
        for level in ("P1", "P2"):
            rnd = random.Random(f"{seed}/{iid}/{level}")
            shown = {}
            for role, v in it["args"].items():
                if level == "P1":
                    shown[role] = v
                elif role in HOST_ROLES and len(c.fqdn.get(v, ())) == 1 and rnd.random() < 0.5:
                    shown[role] = next(iter(c.fqdn[v]))
                else:
                    shown[role] = v.upper()
            cards.append({"cid": opaque(seed, iid, level), "item": iid, "type": it["type"], "lang": it["lang"],
                          "form": it["form"], "level": level, "register": rnd.choice(REGISTERS), "names": shown,
                          "variant_kind": {r: ("verbatim" if level == "P1" else "fqdn" if "." in s and r in HOST_ROLES
                                               else "upper") for r, s in shown.items()},
                          "intent": c.glossary[it["type"]].format(**shown)})
    wjl(d / "cards.jsonl", cards)
    wjl(d / "attempts.jsonl", [])
    (d / "state.json").write_text(json.dumps({x["cid"]: {"status": "write", "round": 0, "rule_rewrites": 0,
                                                         "bm_rewrites": 0} for x in cards}, indent=1) + "\n")
    print(json.dumps({"cards": len(cards), "glossary": "pass", "levels": Counter(x["level"] for x in cards),
                      "variant_kinds": Counter(k for x in cards for k in x["variant_kind"].values())}, default=dict))


def writer_prompts(pdir, rnd_no):
    d = Path(pdir)
    st = json.loads((d / "state.json").read_text())
    cards = [x for x in jl(d / "cards.jsonl") if st[x["cid"]]["status"] == "write"]
    random.Random(f"{seed_of(d)}/writer/{rnd_no}").shuffle(cards)
    batches = [cards[i:i + W_BATCH] for i in range(0, len(cards), W_BATCH)]
    banned = rnd_no >= json.loads((d / "config.json").read_text()).get("banned_from_round", BANNED_FROM_ROUND)
    c = Ctx(d) if banned else None
    for k, b in enumerate(batches, 1):
        name = f"w{rnd_no}-{k:02d}"
        body = [{"card": x["cid"], "language": x["lang"], "register": x["register"], "names": list(x["names"].values()),
                 "intent": x["intent"]} | ({"banned_words": [p for p in x["type"].split("_") if p]} if banned else {})
                for x in b]
        extra = ""
        if banned:
            langs = sorted({x["lang"] for x in b})
            seqs = {lg: sorted(" ".join(g) for g in set().union(*(grams(words(re.sub(r"\{\w+\}", " ", s)))
                                                                for v in c.templates.values() if isinstance(v, dict)
                                                                for s in v[lg])))
                    for lg in langs}
            extra = "\n\n" + BANNED_NOTE + "".join(f"\n\nBanned four-word sequences ({lg}):\n" + "; ".join(seqs[lg])
                                                   for lg in langs)
        text = WRITER_RULES + ("\n\n" + REWRITE_NOTE if rnd_no > 1 else "") + extra + \
            f"\n\nFile to write: {{OUT}}/{name}.jsonl\n\nCards:\n" + "\n".join(json.dumps(r, ensure_ascii=False) for r in body)
        (d / "prompts" / f"{name}.txt").write_text(text + "\n")
    print(json.dumps({"round": rnd_no, "cards": len(cards), "batches": len(batches)}))


def check(c, card, text):
    names = list(card["names"].values())
    own = {c.norm(n) for n in names}
    res = {}
    rest = strip_names(text, names)
    ws = words(rest)
    res["r1"] = not [p for p in card["type"].split("_") if word_match(p, ws)]
    res["r2_4gram"] = not (grams(ws) & c.t_grams)
    tmpl = re.sub(r"\{\w+\}", " ", c.templates[card["type"]][card["lang"]][card["form"]])
    res["jaccard"] = round(jac(ws, words(tmpl)), 3)
    res["r2_jaccard"] = res["jaccard"] <= c.cfg["jaccard"]
    toks = [t for t in re.split(r"\s+", text) if t]
    others = Counter(c.name_class(n) for n in (c.norm(t) for t in toks) if n not in own and c.name_class(n))
    res["other_names"] = dict(others)
    present = all(occurs(n, text) for n in names)
    if card["level"] == "P1":
        res["r3"] = present and not others
    else:
        res["r4"] = present and all(c.norm(n) == c.norm(v) for n, v in zip(names, card["names"].values())) and not others
    res["words"] = len(toks)
    res["r5"] = text.count("?") <= 1 and len(toks) <= c.cfg["word_cap"] and not re.search(r"\d", rest)
    ref = c.items[card["item"]]["reference"].get("answer")
    # §4 leak check: answer values are counts (rule 5 bans digits), names of answer guests, OS strings, images, units. A
    # consistency label (agree / disagree / one_source) is not an answer value in that list (fixed 29.11.2026 before any
    # decision of round 1: the first ingest counted the label as a leak).
    vals = ref if isinstance(ref, list) else []
    low = rest.lower()
    res["leak"] = not any(v and (v.lower() in low or v.lower().replace("_", " ") in low) for v in map(str, vals)
                          if v.lower() not in own)
    keys = ["r1", "r2_4gram", "r2_jaccard", "r3" if card["level"] == "P1" else "r4", "r5", "leak"]
    res["failed"] = [k for k in keys if not res[k]]
    return res


def writer_ingest(pdir, rnd_no):
    d = Path(pdir)
    c = Ctx(d)
    st = json.loads((d / "state.json").read_text())
    cards = {x["cid"]: x for x in jl(d / "cards.jsonl")}
    att = jl(d / "attempts.jsonl")
    got, bad = {}, Counter()
    for f in sorted((d / "outputs").glob(f"w{rnd_no}-*.jsonl")):
        for line in f.read_text().splitlines():
            if not line.strip():
                continue
            try:
                r = json.loads(line)
                got[r["card"]] = str(r["text"]).strip()
            except (json.JSONDecodeError, KeyError):
                bad["unparsable_line"] += 1
    want = [cid for cid, s in st.items() if s["status"] == "write"]
    for cid in want:
        if cid not in got:
            bad["card_without_text"] += 1
            continue
        res = check(c, cards[cid], got[cid])
        att.append({"cid": cid, "round": rnd_no, "text": got[cid], "pid": opaque(c.cfg["seed"], cid, rnd_no, "bm"), **res})
        st[cid].update(status="backmap", round=rnd_no)
    bad["unknown_card"] = len(set(got) - set(want))
    wjl(d / "attempts.jsonl", att)
    (d / "state.json").write_text(json.dumps(st, indent=1) + "\n")
    rows = [a for a in att if a["round"] == rnd_no]
    print(json.dumps({"round": rnd_no, "attempts": len(rows), "problems": dict(bad),
                      "failed": Counter(k for a in rows for k in a["failed"]), "clean": sum(not a["failed"] for a in rows)},
                     default=dict))


def letters(c):
    return {chr(65 + i): t for i, t in enumerate(sorted(c.glossary))}


def backmap_prompts(pdir, rnd_no):
    d = Path(pdir)
    c = Ctx(d)
    # Back-mapped: every attempt of the round that does not already fail a rule that forces a rewrite regardless of its
    # meaning (r1, r2_4gram, r3/r4, leak). The calibration rule of §4a needs back-mapping only of attempts that pass every
    # rule except Jaccard or length (changed 29.11.2026 before round-1 back-mapping, to stay within the approved sessions).
    hard = {"r1", "r2_4gram", "r3", "r4", "leak"}
    rows = [a for a in jl(d / "attempts.jsonl") if a["round"] == rnd_no and not (set(a["failed"]) & hard)]
    random.Random(f"{c.cfg['seed']}/backmap/{rnd_no}").shuffle(rows)
    L = letters(c)
    choices = "\n".join(f"{k}: {c.glossary[t]}" for k, t in L.items())
    batches = [rows[i:i + B_BATCH] for i in range(0, len(rows), B_BATCH)]
    for k, b in enumerate(batches, 1):
        name = f"b{rnd_no}-{k:02d}"
        qs = "\n".join(json.dumps({"q": a["pid"], "question": a["text"]}, ensure_ascii=False) for a in b)
        (d / "prompts" / f"{name}.txt").write_text(BACKMAP_RULES + f"\n\nFile to write: {{OUT}}/{name}.jsonl\n\n"
                                                   f"Descriptions:\n{choices}\n\nQuestions:\n{qs}\n")
    print(json.dumps({"round": rnd_no, "questions": len(rows), "batches": len(batches)}))


def backmap_ingest(pdir, rnd_no):
    d = Path(pdir)
    c = Ctx(d)
    L = letters(c)
    st = json.loads((d / "state.json").read_text())
    cards = {x["cid"]: x for x in jl(d / "cards.jsonl")}
    att = jl(d / "attempts.jsonl")
    got, bad = {}, Counter()
    for f in sorted((d / "outputs").glob(f"b{rnd_no}-*.jsonl")):
        for line in f.read_text().splitlines():
            if line.strip():
                try:
                    r = json.loads(line)
                    got[r["q"]] = r
                except (json.JSONDecodeError, KeyError):
                    bad["unparsable_line"] += 1
    for a in att:
        if a["round"] != rnd_no:
            continue
        card, it = cards[a["cid"]], c.items[cards[a["cid"]]["item"]]
        r = got.get(a["pid"])
        if r is None and set(a["failed"]) & {"r1", "r2_4gram", "r3", "r4", "leak"}:
            a["bm"], a["bm_fail"] = None, []          # not back-mapped by design (see backmap_prompts)
        elif r is None:
            a["bm"], a["bm_fail"] = None, ["no_backmap"]
            bad["question_without_backmap"] += 1
        else:
            typ = L.get(str(r.get("choice", "")).strip().upper())
            fill = r.get("fill") or {}
            roles = list(it["args"])
            fails = []
            if typ != card["type"]:
                fails.append("type")
            else:
                if c.norm(str(fill.get(roles[0], ""))) != it["args"][roles[0]].lower():
                    fails.append("entity")
                if len(roles) > 1 and c.norm(str(fill.get(roles[1], ""))) != it["args"][roles[1]].lower():
                    fails.append("second_argument")
            a["bm"], a["bm_fail"] = {"type": typ, "fill": {k: str(v) for k, v in fill.items()}}, fails
        s = st[a["cid"]]
        if not a["failed"] and not a["bm_fail"]:
            s["status"] = "accepted"
        elif s["bm_rewrites"] > 0:
            s["status"], s["reason"] = "excluded", (a["failed"] or a["bm_fail"])[0]
        elif a["failed"]:
            if s["rule_rewrites"] < 2:
                s["status"] = "write"
                s["rule_rewrites"] += 1
            else:
                s["status"], s["reason"] = "excluded", "not_paraphrasable:" + a["failed"][0]
        else:
            s["status"] = "write"
            s["bm_rewrites"] += 1
    bad["unknown_question"] = len(set(got) - {a["pid"] for a in att if a["round"] == rnd_no})
    wjl(d / "attempts.jsonl", att)
    (d / "state.json").write_text(json.dumps(st, indent=1) + "\n")
    rows = [a for a in att if a["round"] == rnd_no]
    print(json.dumps({"round": rnd_no, "problems": dict(bad), "bm_fail": Counter(k for a in rows for k in a["bm_fail"]),
                      "status": Counter(s["status"] for s in st.values())}, default=dict))


def dist(v):
    v = sorted(v)
    if not v:
        return None
    q = lambda p: v[min(len(v) - 1, int(p * (len(v) - 1) + 0.5))]  # noqa: E731
    return {"n": len(v), "min": v[0], "q1": q(0.25), "median": q(0.5), "q3": q(0.75), "p95": q(0.95), "max": v[-1]}


def report(pdir):
    d = Path(pdir)
    c = Ctx(d)
    st = json.loads((d / "state.json").read_text())
    cards = {x["cid"]: x for x in jl(d / "cards.jsonl")}
    att = jl(d / "attempts.jsonl")
    out = {"cards": len(cards), "values_used": {"jaccard": c.cfg["jaccard"], "word_cap": c.cfg["word_cap"]},
           "glossary_check": json.loads((d / "glossary_check.json").read_text()),
           "status": Counter(s["status"] for s in st.values())}
    cell = defaultdict(Counter)
    for cid, s in st.items():
        k = f'{cards[cid]["type"]}/{cards[cid]["level"]}/{cards[cid]["lang"]}'
        cell[k]["n"] += 1
        cell[k][s["status"] if s["status"] != "excluded" else "excluded:" + s.get("reason", "?")] += 1
    out["by_type_level_lang"] = {k: dict(v) for k, v in sorted(cell.items())}
    by_tl = defaultdict(Counter)
    for cid, s in st.items():
        by_tl[f'{cards[cid]["type"]}/{cards[cid]["level"]}'][s["status"]] += 1
    out["by_type_level"] = {k: dict(v) for k, v in sorted(by_tl.items())}
    out["rule_failures_by_round"] = {r: dict(Counter(k for a in att if a["round"] == r for k in a["failed"]))
                                     for r in sorted({a["round"] for a in att})}
    out["attempts_by_round"] = dict(Counter(a["round"] for a in att))
    out["banned_list_from_round"] = c.banned_from
    out["by_round_type"] = {f'{r}/{t}': {"attempts": len(v), "clean": sum(not a["failed"] for a in v),
                                         **dict(Counter(k for a in v for k in a["failed"]))}
                            for r in sorted({a["round"] for a in att}) for t in sorted(c.glossary)
                            for v in [[a for a in att if a["round"] == r and cards[a["cid"]]["type"] == t]] if v}
    out["distributions_by_round"] = {f"{r}/{lv}": {"jaccard": dist([a["jaccard"] for a in v]),
                                                   "words": dist([a["words"] for a in v])}
                                     for r in sorted({a["round"] for a in att}) for lv in ("P1", "P2")
                                     for v in [[a for a in att if a["round"] == r and cards[a["cid"]]["level"] == lv]] if v}
    out["backmap_fail_by_round"] = {r: dict(Counter(k for a in att if a["round"] == r for k in (a.get("bm_fail") or [])))
                                    for r in sorted({a["round"] for a in att})}
    out["backmap_mismatch_rate_by_round_level"] = {
        f"{r}/{lv}": {"n": len(v), "mismatch": sum(bool(a.get("bm_fail")) for a in v)}
        for r in sorted({a["round"] for a in att}) for lv in ("P1", "P2")
        for v in [[a for a in att if a["round"] == r and cards[a["cid"]]["level"] == lv]] if v}
    out["other_name_classes_first_pass"] = dict(sum((Counter(a["other_names"]) for a in att if a["round"] == 1), Counter()))
    first = [a for a in att if a["round"] == 1]
    final = {}
    for a in att:
        if st[a["cid"]]["status"] == "accepted":
            final[a["cid"]] = a
    out["distributions"] = {}
    for lv in ("P1", "P2"):
        f1 = [a for a in first if cards[a["cid"]]["level"] == lv]
        fa = [a for a in final.values() if cards[a["cid"]]["level"] == lv]
        out["distributions"][lv] = {"jaccard_first_pass": dist([a["jaccard"] for a in f1]),
                                    "jaccard_accepted": dist([a["jaccard"] for a in fa]),
                                    "words_first_pass": dist([a["words"] for a in f1]),
                                    "words_accepted": dist([a["words"] for a in fa])}
    # §4a calibration rule (stated before the pilot, PREREG_Z13_2P_DRAFT v2)
    cal = {}
    for lv in ("P1", "P2"):
        f1 = [a for a in first if cards[a["cid"]]["level"] == lv]
        base = [a for a in f1 if a["r1"] and a["r2_4gram"]]
        j_alone = [a for a in base if a["failed"] == ["r2_jaccard"]]
        others_ok = [a for a in f1 if not [k for k in a["failed"] if k != "r2_jaccard"] and not a.get("bm_fail")]
        jp95 = dist([a["jaccard"] for a in others_ok])
        over = [a for a in f1 if a["words"] > WORD_CAP]
        wp95 = dist([a["words"] for a in f1])
        cal[lv] = {"jaccard_alone_fail": [len(j_alone), len(base)],
                   "jaccard_alone_share": round(len(j_alone) / len(base), 4) if base else None,
                   "jaccard_p95_of_otherwise_passing": jp95["p95"] if jp95 else None,
                   "over_word_cap": [len(over), len(f1)], "over_share": round(len(over) / len(f1), 4) if f1 else None,
                   "words_p95": wp95["p95"] if wp95 else None}
    jb = JACCARD
    if any(v["jaccard_alone_share"] is not None and v["jaccard_alone_share"] > 0.05 for v in cal.values()):
        p = max(v["jaccard_p95_of_otherwise_passing"] or 0 for v in cal.values())
        jb = min(0.6, -(-round(p * 100) // 5) * 5 / 100)
    wc = WORD_CAP
    if any(v["over_share"] is not None and v["over_share"] > 0.05 for v in cal.values()):
        wc = min(60, -(-max(v["words_p95"] or 0 for v in cal.values()) // 5) * 5)
    out["calibration"] = {"per_level": cal, "jaccard_bound": jb, "word_cap": wc,
                          "rule": "PREREG_Z13_2P_DRAFT v2 §4a (fixed before the pilot)"}
    gl = defaultdict(Counter)
    for a in att:
        t = cards[a["cid"]]["type"]
        gl[t]["attempts"] += 1
        gl[t]["bm_mismatch"] += bool(a.get("bm_fail"))
    tot = sum(v["bm_mismatch"] for v in gl.values())
    out["glossary_backmap"] = {t: {**dict(v), "share_of_all_mismatches": round(v["bm_mismatch"] / tot, 3) if tot else 0}
                               for t, v in sorted(gl.items())}
    (d / "pilot_report.json").write_text(json.dumps(out, indent=1, default=dict) + "\n")
    print(json.dumps(out, indent=1, default=dict))


def export(pdir, level, out):
    """PREREG_Z13_2P §5 (inputs of the arms): an item file equal to the Z13-2 items except for the question, which is the
    accepted paraphrase of LEVEL. Excluded and unaccepted items are left out. Ids, goals and references are unchanged."""
    d = Path(pdir)
    c = Ctx(d)
    st = json.loads((d / "state.json").read_text())
    cards = {x["cid"]: x for x in jl(d / "cards.jsonl")}
    last = {}
    for a in jl(d / "attempts.jsonl"):
        last[a["cid"]] = a
    rows, left_out = [], Counter()
    for cid, card in sorted(cards.items(), key=lambda kv: kv[1]["item"]):
        if card["level"] != level:
            continue
        if st[cid]["status"] != "accepted":
            left_out[st[cid]["status"]] += 1
            continue
        rows.append({**c.items[card["item"]], "question": last[cid]["text"], "z13_2p": {"level": level, "card": cid}})
    wjl(out, rows)
    print(json.dumps({"level": level, "items": len(rows), "left_out": dict(left_out), "out": str(out)}))


if __name__ == "__main__":
    pdir, cmd, *rest = sys.argv[1:]
    {"init": lambda: init(pdir, rest[0], *(rest[1:2] or ["dev_items.jsonl"]), *([int(rest[2])] if len(rest) > 2 else []),
                          *(rest[3:4])),
     "export": lambda: export(pdir, rest[0], rest[1]),
     "writer-prompts": lambda: writer_prompts(pdir, int(rest[0])),
     "writer-ingest": lambda: writer_ingest(pdir, int(rest[0])), "backmap-prompts": lambda: backmap_prompts(pdir, int(rest[0])),
     "backmap-ingest": lambda: backmap_ingest(pdir, int(rest[0])), "report": lambda: report(pdir)}[cmd]()
