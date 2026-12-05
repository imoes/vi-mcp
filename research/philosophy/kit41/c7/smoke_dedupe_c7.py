"""G2 smoke tests of dedupe_c7.dedup on synthetic answers written from gold (no model answer is read).

usage: smoke_dedupe_c7.py EVAL_KIT40.jsonl EVAL_C5.jsonl   -> JSON on stdout, exit 1 if any case gives another result

Cases (each over every item it applies to; the expected result is stated before the run):
  a   perfect answer, split items (C5) and unsplit items (kit40 H)      strict True,  dedup True,  dup 0
  b   one gold atom copied onto a second piece line of the SAME sentence strict False, dedup True,  dup 1
  c   one gold atom copied onto the line of a DIFFERENT sentence         strict False, dedup False, dup 0
  d   one gold atom copied inside its sentence AND another atom dropped  strict False, dedup False, dup 1
  e1  unsplit, no duplicate                                              strict True,  dedup True,  dup 0
  e2  unsplit, the same atom twice on its one line                       strict False, dedup True,  dup 1
  g   a gold with one atom twice is refused (GoldDuplicate)"""
import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dedupe_c7 as D  # noqa: E402

load = D.S.load if hasattr(D.S, "load") else (lambda p: [json.loads(l) for l in open(p, encoding="utf-8")])


def render(lines):
    return "Facts:\n" + "\n".join(f"[{j}] " + ("; ".join(a) if a else "unknown") for j, a in lines) + "\n\nStatements: none"


def layout(item):
    """line number -> list of gold atoms: each sentence's facts on its first line (split: its first piece), other lines empty"""
    own, sents = D.owners(item), item["meta"]["sentences"]
    first = {}
    for j in sorted(own):
        first.setdefault(own[j], j)
    return {j: (list(sents[own[j] - 1]["facts"]) if first[own[j]] == j else []) for j in sorted(own)}, own, first


def run(item, mutate):
    lay, own, first = layout(item)
    lay = copy.deepcopy(lay)
    if mutate(lay, own, first) is False:
        return None
    return D.dedup(item, render(sorted(lay.items())))


def b(lay, own, first):
    for j in sorted(own):
        if first[own[j]] != j and lay[first[own[j]]]:
            lay[j].append(lay[first[own[j]]][0])
            return True
    return False


def c(lay, own, first):
    src = next((j for j in sorted(lay) if lay[j]), None)
    dst = next((j for j in sorted(own) if own[j] != own.get(src) and first[own[j]] == j), None)
    if src is None or dst is None:
        return False
    lay[dst].append(lay[src][0])


def d(lay, own, first):
    for j in sorted(lay):
        if len(lay[j]) >= 2:
            lay[j].append(lay[j][0])
            lay[j].pop(1)
            return True
    return False


def e2(lay, own, first):
    j = next((j for j in sorted(lay) if lay[j]), None)
    if j is None:
        return False
    lay[j].append(lay[j][0])


def main():
    base = [x for x in load(sys.argv[1]) if x["meta"]["subset"] == "H"]
    split = list(load(sys.argv[2]))
    want = {"a": (True, True, 0), "b": (False, True, 1), "c": (False, False, 0), "d": (False, False, 1),
            "e1": (True, True, 0), "e2": (False, True, 1)}
    plan = {"a": (split + base, lambda *a: True), "b": (split, b), "c": (split + base, c), "d": (split + base, d),
            "e1": (base, lambda *a: True), "e2": (base, e2)}
    out, ok = {}, True
    for case, (items, fn) in plan.items():
        got = [r for r in (run(x, fn) for x in items) if r is not None]
        bad = sum(r != want[case] for r in got)
        out[case] = {"applied": len(got), "expected": list(want[case]), "other_result": bad}
        ok &= bad == 0 and len(got) > 0
    g = copy.deepcopy(base[0])
    g["meta"]["sentences"][0]["facts"] = g["meta"]["sentences"][0]["facts"] + g["meta"]["sentences"][0]["facts"][:1]
    try:
        D.dedup(g, "Facts:\n[1] unknown\n\nStatements: none")
        out["g"] = "NOT refused"
        ok = False
    except D.GoldDuplicate as e:
        out["g"] = f"refused: {e}"
    out["verdict"] = "PASS" if ok else "FAIL"
    print(json.dumps(out, indent=1, sort_keys=True))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
