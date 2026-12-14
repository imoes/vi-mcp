"""kit42's new blind set N (PREREG_kit42_reader, secondary): worlds drawn by code, sentences rendered by code from an
agent-written wording table (SPEC_kit42_wordings.md; the table is data, everything here is code).

usage: make_blind42.py SEED_PKG EVAL_KIT40.jsonl KIT35_TRAIN KIT35_LOGIC WORDINGS.json OUT_DIR [EXCLUDE_EVAL.jsonl ...]
  writes OUT_DIR/eval_kit42_N.jsonl (160 literal items in kit40's frame) and OUT_DIR/report.json; exit 1 and no item file if a
  check fails. EXCLUDE_EVAL files are earlier eval sets whose world fact sets must not recur (T, V, kit40); M shares its worlds
  with T and V, so it is excluded without being opened.

Steps, all from random.Random(SEED) with SEED = 4201:
  1. Table check (B4a): the ten keys of the spec; >= 8 templates per key; every placeholder of its key exactly once and no other
     brace; a full stop at the end; no parenthesis, no "pos"/"neg"/"peer_offers" as a word; no two keys share a template once the
     placeholders are removed. Templates that equal a phrasing kit35 trained on (every numbered situation sentence of kit35's prompts,
     identifiers normalized to placeholders, case and spacing ignored) are dropped and counted; a key that falls below 6 fails the check.
  2. Worlds: philosophy_train.draw_world(SEED_PKG, rnd), kollektiv 1.2.0's own generator (1-3 statements). A world is skipped and
     counted when its fact set equals an earlier accepted world, a kit35 training world (build_kit37.training_worlds) or a world of
     an EXCLUDE_EVAL set. Drawing stops at 160 accepted worlds.
  3. Sentences: one per fact; the template is drawn uniformly from the fact's key (line/source by polarity); the sentence order is
     shuffled. Round trip (B4b): every sentence is parsed back by matching it against EVERY template of EVERY key; it must match
     exactly one (key, names) reading and that reading must be its own fact. A sentence that fails is a check failure.
  4. Checks of kit40's builder (build_kit40.check_world on the literal rendering; the counts of check_all with 160 worlds: >= 20 %
     per statement count and per predicate, both polarities). Items: build_kit40.item (frame, gold = the seed solver's verdict).
The output has no timings; two runs must be byte-identical."""
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "kit40"))
import build_kit40 as b40  # noqa: E402

b37, pt = b40.b37, b40.pt
SEED, N = 4201, 160
KEYS = {"author": ("S", "I"), "line_for": ("S", "O", "I"), "line_against": ("S", "O", "I"), "closed": ("S",),
        "peer_offers": ("S",), "foreign": ("S",), "unreviewed": ("S",), "source_for": ("S", "R", "K"),
        "source_against": ("S", "R", "K"), "verified": ("R", "S")}
NAME_RE = {"S": r"s[1-9]", "I": r"[vwxyz]", "O": r"fam_[a-d]", "R": r"(?:url|doc)_[ab]", "K": r"rag|web"}
BAD = re.compile(r"[()]|\b(?:pos|neg|peer_offers)\b")


def key_of(f):
    if f[0] in ("line", "source"):
        return f"{f[0]}_{'for' if f[2] == 'pos' else 'against'}"
    return f[0]


def names_of(f):
    p = f[0]
    if p == "author":
        return {"S": f[1], "I": f[2]}
    if p == "line":
        return {"S": f[1], "O": f[3], "I": f[4]}
    if p == "source":
        return {"S": f[1], "R": f[3], "K": f[4]}
    if p == "verified":
        return {"R": f[1], "S": f[2]}
    return {"S": f[1]}


def fact_of(key, n):
    if key == "author":
        return ("author", n["S"], n["I"])
    if key.startswith("line_"):
        return ("line", n["S"], "pos" if key.endswith("for") else "neg", n["O"], n["I"])
    if key.startswith("source_"):
        return ("source", n["S"], "pos" if key.endswith("for") else "neg", n["R"], n["K"])
    if key == "verified":
        return ("verified", n["R"], n["S"])
    return (key, n["S"])


def fill(t, n):
    for k, v in n.items():
        t = t.replace("{" + k + "}", v)
    return t


def pattern(t):
    out, i = "", 0
    for m in re.finditer(r"\{([SIORK])\}", t):
        out += re.escape(t[i:m.start()]) + f"(?P<{m.group(1)}>{NAME_RE[m.group(1)]})"
        i = m.end()
    return re.compile("^" + out + re.escape(t[i:]) + "$")


def check_table(table, kit35_sentences):
    errors, dropped = [], Counter()
    if set(table) != set(KEYS):
        errors.append(f"keys {sorted(table)} != {sorted(KEYS)}")
        return errors, {}, dropped
    seen, clean = {}, {}
    for key, phs in KEYS.items():
        temps = table[key]
        if len(temps) < 8:
            errors.append(f"{key}: {len(temps)} templates (< 8)")
        keep = []
        for t in temps:
            braces = re.findall(r"\{[^}]*\}", t)
            if sorted(braces) != sorted("{" + p + "}" for p in phs) or t.count("{") != len(phs) or t.count("}") != len(phs):
                errors.append(f"{key}: placeholders wrong in {t!r}")
                continue
            if not t.strip().endswith("."):
                errors.append(f"{key}: no full stop in {t!r}")
            if BAD.search(re.sub(r"\{[SIORK]\}", "", t)):
                errors.append(f"{key}: code-like text in {t!r}")
            bare = re.sub(r"\s+", " ", re.sub(r"\{[SIORK]\}", "", t)).strip().lower()
            if bare in seen and seen[bare] != key:
                errors.append(f"{key} and {seen[bare]} share the template {t!r}")
            seen[bare] = key
            if norm(t) in kit35_sentences:
                dropped[key] += 1
                continue
            keep.append(t)
        if len(set(keep)) != len(keep):
            errors.append(f"{key}: a template occurs twice")
        if len(keep) < 6:
            errors.append(f"{key}: {len(keep)} templates left after dropping kit35 phrasings (< 6)")
        clean[key] = keep
    return errors, clean, dropped


ID_NORM = [(re.compile(r"(?<![A-Za-z0-9_])s[0-9]+(?![A-Za-z0-9_])"), "{S}"),
           (re.compile(r"(?<![A-Za-z0-9_])fam_[a-d](?![A-Za-z0-9_])"), "{O}"),
           (re.compile(r"(?<![A-Za-z0-9_])(?:url|doc)_[ab](?![A-Za-z0-9_])"), "{R}"),
           (re.compile(r"(?<![A-Za-z0-9_])(?:rag|web)(?![A-Za-z0-9_])"), "{K}"),
           (re.compile(r"(?<![A-Za-z0-9_])[vwxyz](?![A-Za-z0-9_])"), "{I}")]


def norm(s):
    """a sentence or template with every identifier replaced by its placeholder, whitespace collapsed, lower case"""
    for r, t in ID_NORM:
        s = r.sub(t, s)
    return re.sub(r"\s+", " ", s).strip().lower()


def kit35_templates(paths):
    """every numbered situation sentence of kit35's prompts ("[i] text"), normalized: the phrasings the model trained on"""
    out = set()
    for p in paths:
        for line in open(p, encoding="utf-8"):
            for row in json.loads(line)["messages"]:
                if row["role"] != "user":
                    continue
                for ln in row["content"].splitlines():
                    m = re.match(r"^\[\d+\]\s+(.*)$", ln)
                    if m:
                        out.add(norm(m.group(1)))
    return out


def parse_back(sentence, compiled):
    hits = set()
    for key, pats in compiled.items():
        for p in pats:
            m = p.match(sentence)
            if m:
                hits.add(fact_of(key, m.groupdict()))
    return hits


def world_key(facts):
    return "\n".join(sorted(pt.facts_text([f]) for f in facts))


def eval_worlds(paths):
    out = set()
    for p in paths:
        for line in open(p, encoding="utf-8"):
            x = json.loads(line)
            out.add("\n".join(sorted(re.sub(r"\s+", " ", f.strip()) for f in x["meta"]["facts"].splitlines() if f.strip())))
    return out


def main():
    pkg = b37.load_pkg(sys.argv[1])
    system_text = json.loads(open(sys.argv[2]).readline())["messages"][0]["content"]
    train = b37.training_worlds(sys.argv[3:5])
    table = json.loads(open(sys.argv[5], encoding="utf-8").read())
    out = Path(sys.argv[6])
    excluded = eval_worlds(sys.argv[7:])
    k35 = kit35_templates(sys.argv[3:5])
    errors, clean, dropped = check_table(table, k35)
    if errors:
        print("TABLE CHECK FAILED:\n" + "\n".join(errors))
        sys.exit(1)
    compiled = {k: [pattern(t) for t in v] for k, v in clean.items()}
    rnd = random.Random(SEED)
    accepted, keys, skipped, draws = [], set(), Counter(), 0
    while len(accepted) < N:
        draws += 1
        facts = sorted(set(pt.draw_world(pkg, rnd)))
        k = world_key(facts)
        norm = "\n".join(sorted(re.sub(r"\s+", " ", f) for f in k.splitlines()))
        if k in keys:
            skipped["duplicate"] += 1
        elif norm in train:
            skipped["kit35_training_world"] += 1
        elif norm in excluded:
            skipped["earlier_eval_world"] += 1
        else:
            keys.add(k)
            accepted.append(facts)
    worlds, rt_fail = [], []
    for i, facts in enumerate(accepted):
        sents = []
        for f in facts:
            key = key_of(f)
            text = fill(rnd.choice(clean[key]), names_of(f))
            back = parse_back(text, compiled)
            if back != {f}:
                rt_fail.append({"world": i, "fact": pt.facts_text([f]), "text": text, "readings": sorted(map(str, back))})
            sents.append({"text": text, "facts": [pt.facts_text([f]).replace(" ", "")]})
        rnd.shuffle(sents)
        worlds.append({"world": i, "facts": sorted(pt.facts_text([f]).replace(" ", "") for f in facts), "family": "N",
                       "literal": sents, "heldout": sents})
    b40.N_WORLDS, b40.PER_FAMILY, b40.FAMILIES = N, N, ("N",)
    errs, facts_all = b40.check_all(worlds)
    if rt_fail or errs:
        print(json.dumps({"round_trip_failures": rt_fail[:40], "n_round_trip_failures": len(rt_fail), "check_errors": errs[:40]},
                         indent=1))
        sys.exit(1)
    out.mkdir(parents=True, exist_ok=False)
    with open(out / "eval_kit42_N.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        for w, facts in zip(worlds, facts_all):
            x = b40.item(w, "L", system_text, facts, pkg)
            x["id"], x["set"] = f"kit42N:L:{w['world']}", "kit42_N"
            x["meta"]["family"], x["meta"]["split"] = None, "N"
            fh.write(json.dumps(x) + "\n")
    ok = [f for f in facts_all if f is not None]
    report = {"seed": SEED, "kit35_templates": len(k35), "worlds": len(worlds), "draws": draws, "skipped": dict(sorted(skipped.items())),
              "templates_used": {k: len(v) for k, v in clean.items()}, "templates_dropped_as_kit35": dict(sorted(dropped.items())),
              "statements": dict(sorted(Counter(len({x[1] if x[0] != "verified" else x[2] for x in f}) for f in ok).items())),
              "predicates": {p: sum(any(x[0] == p for x in f) for f in ok) for p in sorted(KEYS_PRED)},
              "sentences": sum(len(w["literal"]) for w in worlds), "round_trip": "PASS",
              "keys_used": dict(sorted(Counter(key_of(b40.parse(s["facts"][0]))
                                                for w in worlds for s in w["literal"]).items()))}
    (out / "report.json").write_text(json.dumps(report, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, sort_keys=True))


KEYS_PRED = ("author", "line", "closed", "peer_offers", "foreign", "unreviewed", "source", "verified")

if __name__ == "__main__":
    main()
