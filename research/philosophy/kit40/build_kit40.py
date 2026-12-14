"""Kit 40 (PREREG_kit40): items from the independent sampler's worlds_kit40.jsonl (SPEC_kit40_sampler.md). This script writes no
sentence. It checks every rule of the spec that a program can check, computes the gold verdict with the seed solver, and frames
each rendering in the kit 37 prompt (system text of kit 34's judge_same:0, "Situation:" with numbered sentences, kit 37's question).

usage: build_kit40.py SEED_PKG EVAL34 KIT35_TRAIN KIT35_LOGIC WORLDS_KIT40.jsonl OUT_DIR
  writes OUT_DIR/eval_kit40.jsonl, OUT_DIR/report.json, OUT_DIR/blind_sample.jsonl (seed 4004) and OUT_DIR/blind_sample2.jsonl
  (seed 4007, used only if the first blind check fails). Exit 1 and no item file if any spec check fails.

Items: two per world, adjacent, the order of L and H drawn with random.Random(4005):
  kit40:L:<w>  set kit40_L  the literal rendering
  kit40:H:<w>  set kit40_H  the construction-family rendering (meta.family F1-F4)
The sentence order inside a rendering is the sampler's. Worlds that equal a training world (kit35 stage A or B) are kept and
counted (report.training_overlap); the prereg reports the primary measures also without them."""
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
sys.path.insert(0, str(HERE.parent / "kit37"))
import build_kit37 as b37  # noqa: E402
from clingo_object import philosophy_train as pt  # noqa: E402

SEED_ORDER, SEED_BLIND, SEED_BLIND2 = 4005, 4004, 4007
N_WORLDS, PER_FAMILY, FAMILIES = 160, 40, ("F1", "F2", "F3", "F4")
DOM = {"statement": ["s1", "s2", "s3"], "instance": ["v", "w", "x", "y", "z"], "origin": ["fam_a", "fam_b", "fam_c", "fam_d"],
       "reference": ["url_a", "url_b", "doc_a", "doc_b"], "kind": ["web", "rag"], "polarity": ["pos", "neg"]}
SIG = {"author": ("statement", "instance"), "line": ("statement", "polarity", "origin", "instance"), "closed": ("statement",),
       "peer_offers": ("statement",), "foreign": ("statement",), "unreviewed": ("statement",),
       "source": ("statement", "polarity", "reference", "kind"), "verified": ("reference", "statement")}
FACT = re.compile(r"^([a-z_]+)\(([a-z0-9_,]+)\)$")
CODE = re.compile(r"\b(?:" + "|".join(SIG) + r")\(|\bpeer_offers\b|\bpos\b|\bneg\b")


def parse(f):
    m = FACT.match(f)
    if not m:
        raise ValueError(f"not a fact: {f!r}")
    pred, args = m.group(1), tuple(m.group(2).split(","))
    if pred not in SIG or len(args) != len(SIG[pred]):
        raise ValueError(f"unknown predicate or arity: {f!r}")
    for a, t in zip(args, SIG[pred]):
        if a not in DOM[t]:
            raise ValueError(f"{a!r} is not a {t} name in {f!r}")
    return (pred, *args)


def identifiers(fact):
    """the names a sentence stating this fact must contain verbatim (polarity is said in words, so it is not one)"""
    return [a for a, t in zip(fact[1:], SIG[fact[0]]) if t != "polarity"]


def check_world(w, i, errors):
    """every program-checkable rule of SPEC §3 and §4 for one world; appends readable errors"""
    e = lambda msg: errors.append(f"world {i}: {msg}")  # noqa: E731
    if w.get("world") != i:
        e(f"world number {w.get('world')!r}, expected {i}")
    try:
        facts = [parse(f) for f in w["facts"]]
    except (ValueError, KeyError, TypeError) as x:
        e(str(x))
        return None
    if w["facts"] != sorted(w["facts"]):
        e("facts not sorted")
    if len(set(facts)) != len(facts):
        e("a fact occurs twice")
    stm = sorted({f[1] if f[0] != "verified" else f[2] for f in facts})
    n = len(stm)
    if not 1 <= n <= 3 or stm != DOM["statement"][:n]:
        e(f"statements {stm} are not s1..sN with N in 1..3")
    by = Counter((f[0], f[1] if f[0] != "verified" else f[2]) for f in facts)
    for s in stm:
        if by[("author", s)] != 1:
            e(f"{s} has {by[('author', s)]} author facts")
        if by[("line", s)] > 4 or by[("source", s)] > 2:
            e(f"{s} has {by[('line', s)]} line and {by[('source', s)]} source facts")
    fs = set(facts)
    for f in facts:
        if f[0] == "unreviewed" and ("foreign", f[1]) not in fs:
            e(f"unreviewed({f[1]}) without foreign({f[1]})")
        if f[0] == "verified" and not any(g[0] == "source" and g[1] == f[2] and g[3] == f[1] for g in facts):
            e(f"verified({f[1]},{f[2]}) without a source({f[2]},_,{f[1]},_)")
    if w.get("family") not in FAMILIES:
        e(f"family {w.get('family')!r}")
    for rendering, lo, hi in (("literal", 1, 1), ("heldout", 1, 3)):
        stated = []
        for k, sent in enumerate(w.get(rendering) or []):
            text, sf = sent.get("text", ""), sent.get("facts", [])
            if not lo <= len(sf) <= hi:
                e(f"{rendering}[{k}] states {len(sf)} facts")
            if not text.strip().endswith("."):
                e(f"{rendering}[{k}] does not end with a full stop")
            if CODE.search(text):
                e(f"{rendering}[{k}] writes a predicate or pos/neg as code: {text!r}")
            for f in sf:
                try:
                    t = parse(f)
                except ValueError as x:
                    e(f"{rendering}[{k}]: {x}")
                    continue
                stated.append(t)
                for a in identifiers(t):
                    if not re.search(rf"(?<![A-Za-z0-9_]){re.escape(a)}(?![A-Za-z0-9_])", text):
                        e(f"{rendering}[{k}] states {f} but does not contain {a!r} verbatim")
        if Counter(stated) != Counter(facts):
            e(f"{rendering} states {sorted(map(pt.facts_text, [[x] for x in stated]))} instead of the world's facts once each")
    return facts


def check_all(worlds):
    errors, facts_all = [], []
    if len(worlds) != N_WORLDS:
        errors.append(f"{len(worlds)} worlds, expected {N_WORLDS}")
    for i, w in enumerate(worlds):
        facts_all.append(check_world(w, i, errors))
    keys = [tuple(sorted(f)) for f in facts_all if f is not None]
    if len(set(keys)) != len(keys):
        errors.append("two worlds have the same fact set")
    fam = Counter(w.get("family") for w in worlds)
    if any(fam[f] != PER_FAMILY for f in FAMILIES):
        errors.append(f"family counts {dict(fam)}, expected {PER_FAMILY} each")
    ok = [f for f in facts_all if f is not None]
    nst = Counter(len({x[1] if x[0] != "verified" else x[2] for x in f}) for f in ok)
    for k in (1, 2, 3):
        if nst[k] < 0.2 * N_WORLDS:
            errors.append(f"{nst[k]} worlds with {k} statements (< 20 %)")
    for p in SIG:
        c = sum(any(x[0] == p for x in f) for f in ok)
        if c < 0.2 * N_WORLDS:
            errors.append(f"predicate {p} in {c} worlds (< 20 %)")
    for p in ("line", "source"):
        pols = {x[2] for f in ok for x in f if x[0] == p}
        if pols != {"pos", "neg"}:
            errors.append(f"{p} polarities {sorted(pols)}")
    return errors, facts_all


def item(w, rendering, system_text, facts, pkg):
    sents = [(s["text"].strip(), [parse(f) for f in s["facts"]]) for s in w["literal" if rendering == "L" else "heldout"]]
    gold = pt.verdict(pkg, facts)
    meta = {"subset": rendering, "world": w["world"], "family": w["family"] if rendering == "H" else None,
            "facts": pt.facts_text(facts), "gold": gold,
            "sentences": [{"text": t, "facts": [b37.ftxt(f) for f in ff]} for t, ff in sents], "task": "judge"}
    return {"id": f"kit40:{rendering}:{w['world']}", "set": f"kit40_{rendering}",
            "messages": [{"role": "system", "content": system_text},
                         {"role": "user", "content": f"Situation:\n{b37.situation(sents)}\n{b37.QUESTION}"}],
            "gold_text": pt.speak(pkg, gold), "meta": meta}


def blind_sample(items, seed, n_worlds=10):
    worlds = sorted({x["meta"]["world"] for x in items})
    pick = sorted(random.Random(seed).sample(worlds, n_worlds))
    return [{"id": x["id"], "situation": x["messages"][1]["content"],
             "claimed_facts": [f for s in x["meta"]["sentences"] for f in s["facts"]],
             "claimed_per_sentence": [s["facts"] for s in x["meta"]["sentences"]]}
            for w in pick for x in items if x["meta"]["world"] == w]


def main():
    pkg = b37.load_pkg(sys.argv[1])
    system_text = next(json.loads(l) for l in open(sys.argv[2]) if '"judge_same:0"' in l)["messages"][0]["content"]
    train = b37.training_worlds(sys.argv[3:5])
    worlds = [json.loads(l) for l in open(sys.argv[5], encoding="utf-8") if l.strip()]
    out_dir = Path(sys.argv[6])
    errors, facts_all = check_all(worlds)
    if errors:
        print(f"SPEC CHECK FAILED ({len(errors)} errors):")
        print("\n".join(errors[:60]))
        sys.exit(1)
    out_dir.mkdir(parents=True, exist_ok=True)
    ornd = random.Random(SEED_ORDER)
    items, overlap, values = [], [], Counter()
    for w, facts in zip(worlds, facts_all):
        if "\n".join(sorted(pt.facts_text([f]) for f in facts)) in train:
            overlap.append(w["world"])
        pair = [item(w, "L", system_text, facts, pkg), item(w, "H", system_text, facts, pkg)]
        for s, a in pair[0]["meta"]["gold"]["answers"].items():
            values[a.get("value", "none")] += 1
        items += pair if ornd.random() < 0.5 else pair[::-1]
    with open(out_dir / "eval_kit40.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        for x in items:
            fh.write(json.dumps(x) + "\n")
    report = {"worlds": len(worlds), "items": len(items), "training_worlds_checked": len(train), "training_overlap": overlap,
              "statements": dict(Counter(len(x["meta"]["gold"]["subjects"]) for x in items if x["meta"]["subset"] == "L")),
              "gold_values_per_statement": dict(values), "families": dict(Counter(w["family"] for w in worlds)),
              "order_L_first": sum(1 for a, b in zip(items[::2], items[1::2]) if a["meta"]["subset"] == "L")}
    (out_dir / "report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    for name, seed in (("blind_sample.jsonl", SEED_BLIND), ("blind_sample2.jsonl", SEED_BLIND2)):
        with open(out_dir / name, "w", encoding="utf-8", newline="\n") as fh:
            for x in blind_sample(items, seed):
                fh.write(json.dumps(x) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
