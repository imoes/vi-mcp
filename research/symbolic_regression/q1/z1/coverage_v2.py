"""Z1 coverage v2 (COVERAGE_Z1_v2.md): coverage of the facts that two annotators call stated or inferable.

  base(key, labels_a, labels_b)  -> items both label Y or I (the v2 base set), plus the excluded disagreements
  coverage(key, base, cell)      -> (covered, n, share) for one teacher cell, from key[item]["covered_by"]
  CLI: coverage_v2.py KEY LABELS_A LABELS_B   prints v2 coverage per set and cell, and the excluded items
The key format is blind_items.py build's: item -> {set, id, s, p, o, covered_by}. Labels: [{item, label}] with label in Y/I/N."""
import json
import sys

CELLS = {"step1": ["8-P0", "8-P1", "L-P0", "L-P1"], "step0b": ["8B-0b"]}


def labels(p):
    return {x["item"]: x["label"] for x in json.load(open(p))}


def base(key, la, lb):
    keep = sorted(i for i in key if la[i] in "YI" and lb[i] in "YI")
    split = sorted(i for i in key if (la[i] in "YI") != (lb[i] in "YI"))
    return keep, split


def coverage(key, items, cell):
    n = len(items)
    hit = sum(cell in key[i]["covered_by"] for i in items)
    return hit, n, round(hit / n, 4) if n else None


def main(key_p, la_p, lb_p):
    key, la, lb = json.load(open(key_p)), labels(la_p), labels(lb_p)
    keep, split = base(key, la, lb)
    out = {"excluded_disagreements": split}
    for s, cells in CELLS.items():
        items = [i for i in keep if key[i]["set"] == s]
        out[s] = {"base": len(items), "of": sum(1 for v in key.values() if v["set"] == s),
                  "cells": {c: coverage(key, items, c) for c in cells}}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])
