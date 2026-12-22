"""Z12 research note (04.12.2026), exploratory and descriptive: where do the program arms G and GR fail on the held-out-template
files testD5/testD7 of CT-S2? No rescoring, no rerun; frozen scores ("none" = semantic first try) are read as stored.
Per arm, seed and file it counts, on the FIRST-TRY programs:
- fail: items with semantic first try False;
- link_inv: the item's link relation L1 or L2 has form inv (the gold clause "R(X,Y) :- A(Y,X)."; inv distractors do not count,
  they cannot change answer/1);
- fail_with_link_inv: failures among them;
- the link inv clauses, classed: inv_correct, inv_written_as_plain ("R(X,Y) :- A(X,Y)."), inv_clause_missing, inv_other;
- fail_silent: failures whose gold-free report is NOT flagged (s2.flagged: exactly one answer, no remark), i.e. failures the
  repair loop never sees;
- fail_names_ok: failures whose set of predicate names equals the gold program's set (a fixed predicate vocabulary or
  grammar-constrained decoding over names could not change them);
- ok_without_link_inv / n_without_link_inv: the first-try score on the items whose L1 and L2 are not inv.
usage: z12_failure_anatomy.py RUNS_DIR DATA_DIR > out.json"""
import collections
import json
import re
import sys
from pathlib import Path

INV = re.compile(r"^(\w+)\(X,Y\):-(\w+)\(Y,X\)\.$")
NAME = re.compile(r"\b([a-z]\w*)\(")


def norm_lines(prog):
    return [re.sub(r"\s+", "", x) for x in prog.splitlines() if x.strip() and not x.strip().startswith("#")]


def names(prog):
    return set(NAME.findall(re.sub(r"\bnot\b", " ", prog)))


def unflagged(report):
    return bool(re.fullmatch(r"answer/1 holds for e\d+\.", report))


def main():
    runs, data = Path(sys.argv[1]), Path(sys.argv[2])
    out = {"note": "exploratory, descriptive; first-try programs; no rescoring", "counts": {}}
    for f in ("testD5", "testD7"):
        gold = {json.loads(ln)["id"]: json.loads(ln) for ln in open(data / f"{f}.jsonl", encoding="utf-8")}
        for arm in ("G", "GR"):
            for s in (0, 1, 2):
                ev = {x["id"]: x for x in json.loads((runs / f"{arm}_s{s}" / "eval.json").read_text())["sets"][f]["items"]}
                c = collections.Counter()
                for k, g in gold.items():
                    e = ev[k]
                    rules = g["rules"] if isinstance(g["rules"], dict) else json.loads(g["rules"])
                    link_inv = {rules[x]["name"] for x in ("L1", "L2") if rules[x]["form"] == "inv"}
                    inv = [m for m in (INV.match(x) for x in norm_lines(g["G"])) if m and m.group(1) in link_inv]
                    assert len(inv) == len(link_inv), k
                    gen = norm_lines(e["gen"])
                    for m in inv:
                        r, a = m.group(1), m.group(2)
                        heads = [x for x in gen if x.startswith(r + "(")]
                        if f"{r}(X,Y):-{a}(Y,X)." in heads:
                            c["inv_correct"] += 1
                        elif f"{r}(X,Y):-{a}(X,Y)." in heads:
                            c["inv_written_as_plain"] += 1
                        elif not heads:
                            c["inv_clause_missing"] += 1
                        else:
                            c["inv_other"] += 1
                    c["link_inv_clauses"] += len(inv)
                    c["link_inv"] += bool(inv)
                    ok = e["none"] is True
                    if not inv:
                        c["n_without_link_inv"] += 1
                        c["ok_without_link_inv"] += ok
                    if ok:
                        continue
                    c["fail"] += 1
                    c["fail_with_link_inv"] += bool(inv)
                    c["fail_silent"] += unflagged(e["report"])
                    c["fail_names_ok"] += names(e["gen"]) == names(g["G"])
                c["n"] = len(gold)
                out["counts"][f"{f}/{arm}{s}"] = dict(sorted(c.items()))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
