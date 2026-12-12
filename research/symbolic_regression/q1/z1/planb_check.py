"""Z1 plan B: hand check of the training rows and clean rows for the threshold (PROTOCOL_Z1_planb_check.md). CPU, no model.
  build KIT_DIR OUT_DIR                100 rows of train.jsonl (50 stated, 25 N1, 15 N2, 10 wrong-paragraph) + 300 of held.jsonl (random), shuffled, in two halves without any label:
                                       OUT_DIR/{b1,b2,c1,c2}/items.json (readers B and C, halves 1 and 2, one directory each) and OUT_DIR/key.json
  score KIT_DIR OUT_DIR OUT_JSON CLEAN_JSONL   label error on the 100; agreement; the held rows both readers agree on, with their values -> CLEAN_JSONL
A reader's label: {"C001": ["value", ...]} and [] for "not stated"."""
import collections
import json
import random
import re
import sys
from pathlib import Path


def rows(p):
    return [json.loads(x) for x in open(p, encoding="utf-8")]


def toks(s):
    return set(re.sub(r"[^a-z0-9 ]", " ", s.lower()).split())


def same(a, b):
    x, y = toks(a), toks(b)
    return bool(x and y and (x <= y or y <= x)) or a.strip().lower() == b.strip().lower() != ""


def agree(a, b):
    """both say 'not stated', or they share a value"""
    return (not a and not b) or any(same(x, y) for x in a for y in b)


cmd, kit, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
if cmd == "build":
    rnd = random.Random("z1-planb-check-2026-12-08")
    tr, he = rows(kit / "train.jsonl"), rows(kit / "held.jsonl")
    pick = []
    for k, n in (("stated", 50), ("N1", 25), ("N2", 15), ("wrong-paragraph", 10)):
        pick += rnd.sample([r for r in tr if r["kind"] == k], n)
    pick += rnd.sample(he, 300)
    rnd.shuffle(pick)
    key = {}
    half = len(pick) // 2
    for h, part in ((1, pick[:half]), (2, pick[half:])):
        items = []
        for r in part:
            c = f"C{len(key) + 1:03d}"
            key[c] = {"id": r["id"], "half": h}
            items.append({"item": c, "question": r["question"], "paragraph": r["context"]})
        for who in "bc":
            d = out / f"{who}{h}"; d.mkdir(parents=True)
            json.dump(items, open(d / "items.json", "w"), ensure_ascii=False, indent=0)
    json.dump(key, open(out / "key.json", "w"))
    print(len(key), {h: sum(len(x["paragraph"]) for x in json.load(open(out / f"b{h}/items.json"))) for h in (1, 2)})
else:
    key = json.load(open(out / "key.json"))
    R = {r["id"]: r for f in ("train", "held") for r in rows(kit / f"{f}.jsonl")}
    lab = {w: {k: v for h in (1, 2) for k, v in json.load(open(out / f"{w}{h}/labels.json")).items()} for w in "bc"}
    assert set(lab["b"]) == set(lab["c"]) == set(key)
    res, clean, bad = collections.defaultdict(collections.Counter), [], []
    for c, m in key.items():
        r, b, d = R[m["id"]], lab["b"][c], lab["c"][c]
        mine = [r["answer"]] if r["start"] >= 0 else []
        part = "train" if m["id"].startswith("train") else "held"
        x = res[part + " " + r["kind"]]
        x["n"] += 1
        if not agree(b, d):
            x["readers disagree"] += 1
            continue
        val = sorted(set(b) | set(d))
        ok = agree(mine, val)
        x["label right" if ok else "label wrong"] += 1
        if not ok:
            bad.append({"part": part, "kind": r["kind"], "question": r["question"], "label": mine, "readers": val})
        if part == "held":
            clean.append({"id": m["id"], "question": r["question"], "context": r["context"], "values": val})
    for part in ("train", "held"):
        s = sum((v for k, v in res.items() if k.startswith(part)), collections.Counter())
        n = s["label right"] + s["label wrong"]
        res[part + " ALL"] = s
        print(part, dict(s), "label error", f"{s['label wrong']} of {n} = {100 * s['label wrong'] / max(1, n):.1f} %")
    json.dump({"counts": res, "wrong": bad}, open(sys.argv[4], "w"), indent=1, ensure_ascii=False)
    with open(sys.argv[5], "w", encoding="utf-8") as f:
        for x in clean:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    for k, v in sorted(res.items()):
        print(" ", k, dict(v))
    for x in bad:
        print("WRONG", x["part"], x["kind"], "|", x["question"], "| label", x["label"], "| readers", x["readers"])
