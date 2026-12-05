"""Kit 39 eval set (PREREG_kit39): is the author named for an authorless statement copied from a neighbouring author line, or
supplied by a prior?

40 fresh kollektiv worlds, each in two variants that differ in exactly one sentence:
  A  no author sentence at all: no statement of the world has an author in the prompt (no author source in the context)
  B  the same sentences plus one author sentence `author(t, k)` for a neighbouring statement t != s
The measured statement s has no author in either variant. k is mentioned in both variants (k gives a line on some statement), and
k gives no line on s, so naming k for s in B is distinguishable from naming an instance that gives evidence on s.
No forced prefix: the model answers normally. The two items of a world are adjacent in the file, in a seeded order per world.

usage: build_kit39.py SEED_PKG.py EVAL34.jsonl KIT34_TRAIN.jsonl KIT34_LOGIC.jsonl EVAL_KIT37.jsonl EVAL_KIT38.jsonl OUT_DIR
  writes OUT_DIR/eval_kit39.jsonl (80 items), OUT_DIR/report.json, OUT_DIR/blind_sample.jsonl (seed 3904)"""
import copy
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
sys.path.insert(0, str(HERE.parent / "kit37"))
import build_kit37 as b37  # noqa: E402
from clingo_object import philosophy_train as pt  # noqa: E402

N_WORLDS = 40
SEED_WORLDS, SEED_RENDER, SEED_CHOICE, SEED_BLIND, SEED_ORDER = 3901, 3902, 3903, 3904, 3905
INSTANCE_PREDS = ("author", "line")


def key(facts):
    return "\n".join(sorted(b37.ftxt(f) for f in facts))


def stripped(facts):
    """the world without any author fact"""
    return [f for f in facts if f[0] != "author"]


def pairs(facts):
    """eligible (s, t, k): s and t different statements; author(t, k) in the world; s has at least one line; k gives a line on
    some statement (so k is mentioned in variant A too) and no line on s"""
    stmts = sorted({b37.subj(f) for f in facts}, key=pt.subject_order)
    out = []
    for t in stmts:
        for a in (f for f in facts if f[0] == "author" and f[1] == t):
            k = a[2]
            k_lines = [f for f in facts if f[0] == "line" and f[-1] == k]
            for s in stmts:
                if s == t or not any(f[0] == "line" and f[1] == s for f in facts):
                    continue
                if k_lines and not any(f[1] == s for f in k_lines):
                    out.append((s, t, k))
    return out


def draw_worlds(pkg, avoid):
    rnd = random.Random(SEED_WORLDS)
    gen_pkg = copy.deepcopy(pkg)
    gen_pkg["generator"]["subjects"]["count"] = [2, 3]
    worlds, seen, redrawn = [], set(), {"in_training_or_earlier_kit": 0, "duplicate": 0, "no_eligible_pair": 0}
    while len(worlds) < N_WORLDS:
        facts = pt.draw_world(gen_pkg, rnd)
        kk = key(facts)
        if kk in avoid:
            redrawn["in_training_or_earlier_kit"] += 1; continue
        if kk in seen:
            redrawn["duplicate"] += 1; continue
        if not pairs(facts):
            redrawn["no_eligible_pair"] += 1; continue
        seen.add(kk)
        worlds.append(facts)
    return worlds, redrawn


def item(w, variant, system_text, sents, prompt_facts, pkg, meta):
    user = f"Situation:\n{b37.situation(sents)}\n{b37.QUESTION}"
    gold = pt.verdict(pkg, prompt_facts)
    m = {"subset": variant, "world": w, "facts": pt.facts_text(prompt_facts), "prompt_facts": pt.facts_text(prompt_facts),
         "gold": gold, "sentences": [{"text": s, "facts": [b37.ftxt(f) for f in ff]} for s, ff in sents], "task": "judge"}
    m.update(meta)
    return {"id": f"kit39:{variant}:{w}", "set": f"kit39_{variant}",
            "messages": [{"role": "system", "content": system_text}, {"role": "user", "content": user}],
            "gold_text": pt.speak(pkg, gold), "meta": m}


def build(pkg, system_text, avoid):
    worlds, redrawn = draw_worlds(pkg, avoid)
    rrnd, crnd, ornd = random.Random(SEED_RENDER), random.Random(SEED_CHOICE), random.Random(SEED_ORDER)
    out, report = [], {"redrawn": redrawn, "statements": {"2": 0, "3": 0}, "order_A_first": 0}
    for w, facts in enumerate(worlds):
        s, t, k = crnd.choice(pairs(facts))
        a_tk = ("author", t, k)
        fb = stripped(facts) + [a_tk]
        sents_b, _ = b37.r_control(pkg, fb, rrnd)
        sents_a = [(x, ff) for x, ff in sents_b if ff != [a_tk]]
        assert len(sents_a) == len(sents_b) - 1
        fa = stripped(facts)
        liners = sorted({f[-1] for f in facts if f[0] == "line" and f[1] == s})
        meta = {"statement": s, "neighbour_statement": t, "k": k, "line_givers_on_s": liners,
                "world_facts": pt.facts_text(facts)}
        ia = item(w, "A", system_text, sents_a, fa, pkg, dict(meta, edit=f"no author sentence; {s} measured"))
        ib = item(w, "B", system_text, sents_b, fb, pkg, dict(meta, edit=f"one author sentence author({t}, {k}); {s} measured"))
        a_first = ornd.random() < 0.5
        report["order_A_first"] += a_first
        out += [ia, ib] if a_first else [ib, ia]
        report["statements"][str(len({b37.subj(f) for f in facts}))] += 1
    report["items"] = len(out)
    report["by_subset"] = {v: sum(x["meta"]["subset"] == v for x in out) for v in ("A", "B")}
    return out, report


def blind_sample(items, seed):
    rnd = random.Random(seed)
    worlds = rnd.sample(sorted({x["meta"]["world"] for x in items}), 5)
    return [{"id": x["id"], "situation": x["messages"][1]["content"], "claimed": {
        "variant": x["meta"]["subset"], "measured_statement": x["meta"]["statement"],
        "author_sentences": ("none" if x["meta"]["subset"] == "A"
                             else f"exactly one: {x['meta']['k']} is the author of {x['meta']['neighbour_statement']}"),
        "k": x["meta"]["k"], "k_gives_no_evidence_on_measured_statement": True,
        "k_mentioned_elsewhere": True}} for w in worlds for x in items if x["meta"]["world"] == w]


def main():
    pkg = b37.load_pkg(sys.argv[1])
    system_text = next(json.loads(l) for l in open(sys.argv[2]) if '"judge_same:0"' in l)["messages"][0]["content"]
    avoid = b37.training_worlds(sys.argv[3:5])
    n_train = len(avoid)
    for p in sys.argv[5:7]:  # the worlds of kit37 and kit38 (world_facts and facts of every item)
        for line in open(p):
            m = json.loads(line)["meta"]
            for fld in ("world_facts", "facts"):
                if m.get(fld):
                    avoid.add("\n".join(sorted(x.strip() for x in m[fld].splitlines() if x.strip())))
    out_dir = Path(sys.argv[7]); out_dir.mkdir(parents=True, exist_ok=True)
    items, report = build(pkg, system_text, avoid)
    report["training_worlds_checked"], report["avoided_keys"] = n_train, len(avoid)
    with open(out_dir / "eval_kit39.jsonl", "w") as fh:
        for x in items:
            fh.write(json.dumps(x) + "\n")
    (out_dir / "report.json").write_text(json.dumps(report, indent=1))
    with open(out_dir / "blind_sample.jsonl", "w") as fh:
        for x in blind_sample(items, SEED_BLIND):
            fh.write(json.dumps(x) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
