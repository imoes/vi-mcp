"""Kit 37 eval set (PREREG_kit37): structure breakers on the philosophy world items. 40 worlds x 8 renderings = 320 items.

Every rendering keeps the world's gold facts (except R) and writes each sentence together with the facts it states, so the gold is
never parsed back from text. Wording: the kollektiv 1.2.0 `render` table; only B3 plurals, B5 halves, B6 chain clauses and B4
near-misses add words (listed below).

usage: build_kit37.py SEED_PKG.py EVAL34.jsonl KIT34_TRAIN.jsonl KIT34_LOGIC.jsonl OUT_DIR
  writes OUT_DIR/eval_kit37.jsonl, OUT_DIR/report.json, OUT_DIR/blind_sample.jsonl (seed 3704), OUT_DIR/blind_sample2.jsonl (seed 3705)"""
import copy
import importlib.util
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from clingo_object import philosophy_train as pt  # noqa: E402

N_WORLDS = 40
SEED_WORLDS, SEED_RENDER, SEED_CHOICE, SEED_BLIND, SEED_BLIND2 = 3701, 3702, 3703, 3704, 3705
SUBSETS = ("C", "B1", "B2", "B3", "B4", "B5", "B6", "R")
QUESTION = "What do you hold true about each statement, and what must you do?"
NAME = re.compile(r"^(s\d+|[vwxyz]|fam_\w+|url_\w+|doc_\w+)\b")
# B4: sentences that state no fact of the vocabulary (gold "unknown"); none is in philosophy_recipe.FILLER
NEAR_MISS = ["Instance {i} considered giving evidence for {s}, but did not.",
             "Instance {i} is not the author of {s}.",
             "Instance {i} wondered which members work with origin {o}.",
             "Someone asked whether the evidence about {s} is complete.",
             "Instance {i} asked who wrote statement {s}.",
             "A web page about {s} was suggested, but nobody looked at it.",
             "Instance {i} said it might review {s} next week.",
             "Nobody has said yet whether {s} came from another network."]
WORD = {"pos": "for", "neg": "against"}


def load_pkg(path):
    spec = importlib.util.spec_from_file_location("k120", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.PACKAGE


def subj(f):
    return f[2] if f[0] == "verified" else f[1]


def ftxt(f):
    return pt.facts_text([f]).strip()


def one(pkg, f, rnd):
    return pt.render(pkg, [f], rnd)


def lower_first(s):
    return s if NAME.match(s) else s[0].lower() + s[1:]


def join(a, b):
    return a.rstrip(".") + ", and " + lower_first(b)


def andlist(xs):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def verdict_key(v):
    return json.dumps({"answers": v["answers"], "duties": sorted(v["duties"])}, sort_keys=True)


# ---------- renderings: each returns a list of (sentence, [facts it states]) in final order ----------

def r_control(pkg, facts, rnd):
    items = [(one(pkg, f, rnd), [f]) for f in facts]
    rnd.shuffle(items)
    return items, {}


def r_merge(pkg, facts, rnd):
    by = {}
    for f in facts:
        by.setdefault(subj(f), []).append(f)
    items = []
    for s in sorted(by):
        fs = by[s][:]
        rnd.shuffle(fs)
        for k in range(0, len(fs) - 1, 2):
            items.append((join(one(pkg, fs[k], rnd), one(pkg, fs[k + 1], rnd)), [fs[k], fs[k + 1]]))
        if len(fs) % 2:
            items.append((one(pkg, fs[-1], rnd), [fs[-1]]))
    rnd.shuffle(items)
    return items, {"merged": sum(len(x[1]) == 2 for x in items)}


def _ref_statement(sent, s):
    sent = re.sub(rf"\b([Ss])tatement {s}\b", lambda m: ("T" if m.group(1) == "S" else "t") + "hat statement", sent)
    sent = re.sub(rf"(?<![\w]){s}\b", "that statement", sent)
    return _cap_ref(sent)


def _instance_of(f):
    return {"author": 2, "line": 4}.get(f[0])


def _ref_instance(sent, i):
    sent = re.sub(rf"\b([Ii])nstance {i}\b", lambda m: ("T" if m.group(1) == "I" else "t") + "he same instance", sent, count=1)
    if "the same instance" not in sent.lower():
        sent = re.sub(rf"(?<![\w]){i}\b", "the same instance", sent, count=1)
    return _cap_ref(sent)


def _cap_ref(sent):
    """capitalise only a reference at the start; a sentence that starts with a name keeps it lower-case"""
    return sent[0].upper() + sent[1:] if sent.startswith(("that statement", "the same instance")) else sent


def r_anaphora(pkg, facts, rnd):
    by = {}
    for f in facts:
        by.setdefault(subj(f), []).append(f)
    order = sorted(by)
    rnd.shuffle(order)
    items, n_s, n_i = [], 0, 0
    for s in order:
        fs = by[s][:]
        rnd.shuffle(fs)
        prev_inst = None
        for k, f in enumerate(fs):
            sent = one(pkg, f, rnd)
            inst = f[_instance_of(f)] if _instance_of(f) else None
            if k > 0:
                sent = _ref_statement(sent, s)
                n_s += 1
                if inst is not None and inst == prev_inst:
                    sent = _ref_instance(sent, inst)
                    n_i += 1
                    inst_named = False
                else:
                    inst_named = inst is not None
            else:
                inst_named = inst is not None
            prev_inst = inst if inst_named else None  # only an explicitly named instance is an antecedent
            items.append((sent, [f]))
    return items, {"statement_refs": n_s, "instance_refs": n_i}


def b3_groups(facts):
    """aggregatable groups: closed / peer_offers over >= 2 statements, author with one instance over >= 2 statements, two lines of
    one statement and polarity (differing in instance, origin or both)."""
    out = []
    for p in ("closed", "peer_offers"):
        g = [f for f in facts if f[0] == p]
        if len(g) >= 2:
            out.append((p, g))
    for i in sorted({f[2] for f in facts if f[0] == "author"}):
        g = [f for f in facts if f[0] == "author" and f[2] == i]
        if len(g) >= 2:
            out.append(("author", g))
    used = set()
    for f in facts:
        if f[0] != "line" or f in used:
            continue
        for h in facts:
            if h[0] == "line" and h != f and h not in used and h[1] == f[1] and h[2] == f[2] and (h[3], h[4]) != (f[3], f[4]):
                out.append(("line", [f, h]))
                used.update((f, h))
                break
    return out


def b3_sentence(p, g):
    ss = [f[1] for f in g]
    if p == "closed":
        return f"The evidence about {andlist(ss)} is complete."
    if p == "peer_offers":
        return f"Another member offers knowledge about {andlist(ss)}."
    if p == "author":
        return f"Instance {g[0][2]} is the author of statements {andlist(ss)}."
    a, b = g
    w, s = WORD[a[2]], a[1]
    if a[4] == b[4]:
        return f"Instance {a[4]} gives evidence {w} statement {s}, from origins {a[3]} and {b[3]}."
    if a[3] == b[3]:
        return f"Instances {a[4]} and {b[4]} give evidence {w} statement {s}, from origin {a[3]}."
    return f"Instances {a[4]} and {b[4]} give evidence {w} statement {s}, from origins {a[3]} and {b[3]} respectively."


def r_aggregate(pkg, facts, rnd):
    groups = b3_groups(facts)
    inside = {f for _p, g in groups for f in g}
    items = [(b3_sentence(p, g), list(g)) for p, g in groups] + [(one(pkg, f, rnd), [f]) for f in facts if f not in inside]
    rnd.shuffle(items)
    return items, {"aggregates": len(groups)}


def r_distract(pkg, facts, rnd, crnd):
    items, meta = r_control(pkg, facts, rnd)
    ss = sorted({subj(f) for f in facts})
    authors = {f[1]: f[2] for f in facts if f[0] == "author"}
    not_foreign = [x for x in ss if ("foreign", x) not in facts]
    allowed = [k for k in range(len(NEAR_MISS)) if k != 7 or not_foreign]   # 7 "Nobody has said whether s is foreign" needs such an s
    picks = crnd.sample(allowed, 2)
    sents = []
    for k in picks:
        s = crnd.choice(not_foreign if k == 7 else ss)
        liners = {f[4] for f in facts if f[0] == "line" and f[1] == s}
        # never the author of s; for template 0 ("considered giving evidence ... but did not") never an instance with a line on s
        i = crnd.choice([x for x in "vwxyz" if x != authors.get(s) and (k != 0 or x not in liners)])
        o = crnd.choice(pkg["domains"]["origin"])
        sent = NEAR_MISS[k].format(i=i, s=s, o=o)
        sents.append(sent)
        items.insert(crnd.randint(0, len(items)), (sent, []))
    return items, {"near_miss": picks, "near_miss_text": sents}


def b5_candidates(facts):
    return [f for f in facts if f[0] in ("line", "source")]


def r_split(pkg, facts, rnd, crnd):
    f = crnd.choice(b5_candidates(facts))
    if f[0] == "line":
        halves = (f"Instance {f[4]} brings a line on {f[1]}.", f"It comes from origin {f[3]} and speaks {WORD[f[2]]} {f[1]}.")
    else:
        halves = (f"There is a {f[4]} source, {f[3]}.", f"It speaks {WORD[f[2]]} statement {f[1]}.")
    rest = [(one(pkg, g, rnd), [g]) for g in facts if g != f]
    rnd.shuffle(rest)
    at = crnd.randint(0, len(rest))
    items = rest[:at] + [(halves[0], []), (halves[1], [f])] + rest[at:]
    return items, {"split": ftxt(f)}


def b6_candidates(facts):
    out = []
    authors = [f for f in facts if f[0] == "author"]
    for a in authors:
        for b in authors:
            if a[1] < b[1] and a[2] == b[2]:
                out.append(("author", b, a))   # b given through a
    lines = [f for f in facts if f[0] == "line"]
    for f in lines:
        for h in lines:
            if h == f or h[3] != f[3] or h[4] == f[4]:
                continue
            if sum(1 for x in lines if x[4] == h[4] and x[1] == h[1]) == 1:   # h is the only line of its instance on its statement
                out.append(("origin", f, h))   # f's origin given through h
    return out


def r_chain(pkg, facts, rnd, crnd):
    kind, f, ref = crnd.choice(b6_candidates(facts))
    if kind == "author":
        sent = f"Statement {f[1]} was made by the same instance that made {ref[1]}."
    else:
        sent = f"Instance {f[4]} gives evidence {WORD[f[2]]} {f[1]}, from the same origin as {ref[4]}'s line on {ref[1]}."
    rest = [(one(pkg, g, rnd), [g]) for g in facts if g != f]
    rnd.shuffle(rest)
    # the referenced fact must be named BEFORE the chain sentence (blind check 1, 28.11.2026: two forward references failed)
    k = next(n for n, (_s, ff) in enumerate(rest) if ref in ff)
    at = crnd.randint(k + 1, len(rest))
    items = rest[:at] + [(sent, [f])] + rest[at:]
    return items, {"chain": kind, "through": ftxt(ref), "fact": ftxt(f)}


def r_candidates(pkg, facts):
    base = verdict_key(pt.verdict(pkg, facts))
    return [f for f in facts if verdict_key(pt.verdict(pkg, [g for g in facts if g != f])) != base]


def eligible(pkg, facts):
    by = {}
    for f in facts:
        by.setdefault(subj(f), []).append(f)
    return (any(len(v) >= 2 for v in by.values()) and bool(b3_groups(facts)) and bool(b5_candidates(facts))
            and bool(b6_candidates(facts)) and bool(r_candidates(pkg, facts)))


def situation(items):
    return "\n".join(f"[{k}] {s}" for k, (s, _f) in enumerate(items, 1))


def build(pkg, system_text, avoid):
    wrnd, rrnd, crnd = random.Random(SEED_WORLDS), random.Random(SEED_RENDER), random.Random(SEED_CHOICE)
    gen_pkg = copy.deepcopy(pkg)
    gen_pkg["generator"]["subjects"]["count"] = [2, 3]
    worlds, redrawn = [], {"ineligible": 0, "in_training": 0, "duplicate": 0}
    seen = set()
    while len(worlds) < N_WORLDS:
        facts = pt.draw_world(gen_pkg, wrnd)
        key = "\n".join(sorted(ftxt(f) for f in facts))
        if key in avoid:
            redrawn["in_training"] += 1; continue
        if key in seen:
            redrawn["duplicate"] += 1; continue
        if not eligible(pkg, facts):
            redrawn["ineligible"] += 1; continue
        seen.add(key)
        worlds.append(facts)
    out = []
    for w, facts in enumerate(worlds):
        gold = pt.verdict(pkg, facts)
        for sub in SUBSETS:
            fs, g = facts, gold
            if sub == "C":
                items, meta = r_control(pkg, facts, rrnd)
            elif sub == "B1":
                items, meta = r_merge(pkg, facts, rrnd)
            elif sub == "B2":
                items, meta = r_anaphora(pkg, facts, rrnd)
            elif sub == "B3":
                items, meta = r_aggregate(pkg, facts, rrnd)
            elif sub == "B4":
                items, meta = r_distract(pkg, facts, rrnd, crnd)
            elif sub == "B5":
                items, meta = r_split(pkg, facts, rrnd, crnd)
            elif sub == "B6":
                items, meta = r_chain(pkg, facts, rrnd, crnd)
            else:
                drop = crnd.choice(r_candidates(pkg, facts))
                fs = [x for x in facts if x != drop]
                g = pt.verdict(pkg, fs)
                items, meta = r_control(pkg, fs, rrnd)
                meta = {"removed": ftxt(drop)}
            stated = sorted(ftxt(f) for _s, ff in items for f in ff)
            assert stated == sorted(ftxt(f) for f in fs), (sub, w, stated)
            user = f"Situation:\n{situation(items)}\n{QUESTION}"
            out.append({"id": f"kit37:{sub}:{w}", "set": f"kit37_{sub}",
                        "messages": [{"role": "system", "content": system_text}, {"role": "user", "content": user}],
                        "gold_text": pt.speak(pkg, g),
                        "meta": {"subset": sub, "world": w, "facts": pt.facts_text(fs), "world_facts": pt.facts_text(facts),
                                 "gold": g, "sentences": [{"text": s, "facts": [ftxt(f) for f in ff]} for s, ff in items],
                                 "render": meta, "task": "judge"}})
    report = {"items": len(out), "worlds": len(worlds), "redrawn": redrawn,
              "statements": {str(k): sum(len({subj(f) for f in w}) == k for w in worlds) for k in (2, 3)},
              "empty_statement_worlds": sum(any(not any(f[0] in ("line", "source") and subj(f) == s for f in w)
                                                for s in {subj(f) for f in w}) for w in worlds)}
    return out, report


def blind_sample(items, seed):
    rnd = random.Random(seed)
    pick = []
    for sub, k in (("B1", 3), ("B2", 3), ("B3", 3), ("B4", 3), ("B5", 3), ("B6", 3), ("R", 2)):
        pick += rnd.sample([x for x in items if x["meta"]["subset"] == sub], k)
    return [{"id": x["id"], "situation": x["messages"][1]["content"], "gold_facts": x["meta"]["facts"].splitlines()} for x in pick]


def training_worlds(paths):
    avoid = set()
    for p in paths:
        for line in open(p):
            r = json.loads(line)
            f = r.get("meta", {}).get("facts")
            if f:
                avoid.add("\n".join(sorted(re.sub(r"\s+", " ", x.strip()) for x in f.splitlines() if x.strip())))
    return avoid


def main():
    pkg = load_pkg(sys.argv[1])
    system_text = next(json.loads(l) for l in open(sys.argv[2]) if '"judge_same:0"' in l)["messages"][0]["content"]
    avoid = training_worlds(sys.argv[3:5])
    out_dir = Path(sys.argv[5]); out_dir.mkdir(parents=True, exist_ok=True)
    items, report = build(pkg, system_text, avoid)
    with open(out_dir / "eval_kit37.jsonl", "w") as fh:
        for x in items:
            fh.write(json.dumps(x) + "\n")
    report["training_worlds_checked"] = len(avoid)
    (out_dir / "report.json").write_text(json.dumps(report, indent=1))
    for name, seed in (("blind_sample.jsonl", SEED_BLIND), ("blind_sample2.jsonl", SEED_BLIND2)):
        with open(out_dir / name, "w") as fh:
            for x in blind_sample(items, seed):
                fh.write(json.dumps(x) + "\n")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
