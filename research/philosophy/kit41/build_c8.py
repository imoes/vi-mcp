"""kit41 C8 builder (PREREG_kit41_c8): items from the independent sampler's worlds_kit41.jsonl (SPEC_kit41_sampler.md). It writes
no sentence. Every program-checkable rule of the spec is checked with kit40's checker (build_kit40.check_world, constants set to
320 worlds and the one family M) plus the M-specific rule (2-3 facts per M sentence, a one-fact sentence only in a one-fact world
or as a single leftover). Gold is the seed solver's verdict; the frame is kit40's (system text taken from eval_kit40.jsonl).

usage: build_c8.py SEED_PKG EVAL_KIT40.jsonl KIT35_TRAIN KIT35_LOGIC WORLDS_KIT41.jsonl OUT_DIR
  writes OUT_DIR/eval_c8_V.jsonl and eval_c8_T.jsonl (the literal items of the validation and test worlds), OUT_DIR/eval_c8_M.jsonl
  (the M items of all 320 worlds, SEALED: not read by the author before PREREG_kit41_c7 is frozen), OUT_DIR/report.json and
  OUT_DIR/blind_sample.jsonl (seed 4104; 10 V/T worlds, literal only). Exit 1 and no item file if any check fails.
V/T split: random.Random(4105).shuffle of the 320 world numbers; the first 160 are V, the rest T."""
import json
import random
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "kit40"))
import build_kit40 as b40  # noqa: E402

b37, pt = b40.b37, b40.pt
b40.N_WORLDS, b40.PER_FAMILY, b40.FAMILIES = 320, 320, ("M",)
SEED_SPLIT, SEED_BLIND = 4105, 4104


def m_rule(w, errors):
    sizes = [len(s["facts"]) for s in w.get("heldout") or []]
    ones = sizes.count(1)
    if len(w["facts"]) > 1 and ones > 1:
        errors.append(f"world {w['world']}: {ones} one-fact M sentences (at most one leftover)")
    return Counter(sizes)


def item(w, rendering, system_text, facts, pkg):
    x = b40.item(w, "L" if rendering == "L" else "H", system_text, facts, pkg)
    x["id"] = f"kit41:{rendering}:{w['world']}"
    x["set"] = f"kit41_{rendering}"
    x["meta"]["family"] = "M" if rendering == "M" else None
    return x


def main():
    pkg = b37.load_pkg(sys.argv[1])
    system_text = json.loads(open(sys.argv[2]).readline())["messages"][0]["content"]
    train = b37.training_worlds(sys.argv[3:5])
    worlds = [json.loads(l) for l in open(sys.argv[5], encoding="utf-8") if l.strip()]
    out = Path(sys.argv[6])
    errors, facts_all = b40.check_all(worlds)
    m_sizes = Counter()
    for w in worlds:
        m_sizes += m_rule(w, errors)
    if errors:
        print(f"SPEC CHECK FAILED ({len(errors)} errors):")
        print("\n".join(errors[:60]))
        sys.exit(1)
    order = list(range(len(worlds)))
    random.Random(SEED_SPLIT).shuffle(order)
    split = {w: ("V" if k < 160 else "T") for k, w in enumerate(order)}
    out.mkdir(parents=True, exist_ok=True)
    files = {name: open(out / f"eval_c8_{name}.jsonl", "w", encoding="utf-8", newline="\n") for name in ("V", "T", "M")}
    overlap, values = [], Counter()
    for w, facts in zip(worlds, facts_all):
        if "\n".join(sorted(pt.facts_text([f]) for f in facts)) in train:
            overlap.append(w["world"])
        lit = item(w, "L", system_text, facts, pkg)
        lit["meta"]["split"] = split[w["world"]]
        for s, a in lit["meta"]["gold"]["answers"].items():
            values[a.get("value", "none")] += 1
        files[split[w["world"]]].write(json.dumps(lit) + "\n")
        m = item(w, "M", system_text, facts, pkg)
        m["meta"]["split"] = split[w["world"]]
        files["M"].write(json.dumps(m) + "\n")
    for f in files.values():
        f.close()
    pick = sorted(random.Random(SEED_BLIND).sample(range(len(worlds)), 10))
    with open(out / "blind_sample.jsonl", "w", encoding="utf-8", newline="\n") as fh:
        rows =[json.loads(l) for name in ("V", "T") for l in open(out / f"eval_c8_{name}.jsonl")]
        for x in sorted((r for r in rows if r["meta"]["world"] in pick), key=lambda r: r["meta"]["world"]):
            fh.write(json.dumps({"id": x["id"], "situation": x["messages"][1]["content"],
                                 "claimed_facts": [f for s in x["meta"]["sentences"] for f in s["facts"]],
                                 "claimed_per_sentence": [s["facts"] for s in x["meta"]["sentences"]]}) + "\n")
    report = {"worlds": len(worlds), "V": sum(v == "V" for v in split.values()), "T": sum(v == "T" for v in split.values()),
              "training_worlds_checked": len(train), "training_overlap": overlap,
              "statements": dict(Counter(len({x[1] if x[0] != "verified" else x[2] for x in f}) for f in facts_all)),
              "gold_values_per_statement": dict(values), "m_sentences_by_facts": dict(sorted(m_sizes.items())),
              "blind_worlds": pick}
    (out / "report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
