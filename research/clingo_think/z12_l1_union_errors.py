"""Z12 L1, exploratory and descriptive: what is left wrong in GR-P on the two family-4 files (RESULT_Z12_L1.md §3)? Counts over the three
seeds, on the stored FIRST-TRY programs of the items whose C1 (after repair) failed; the repaired programs are not stored.
"link" = the union or inverse relation is L1 or L2, which the answer depends on; a union outside the links is a distractor.
usage: z12_l1_union_errors.py RUNS_DIR DATA_DIR"""
import collections
import json
import re
import sys
from pathlib import Path


def norm(p):
    return [re.sub(r"\s+", "", x) for x in p.splitlines() if x.strip() and not x.strip().startswith("#")]


def shape(head, b):
    """class of the generated clauses of a union relation that differ from the gold ones"""
    if not b:
        return "no clause"
    if len(b) > 1:
        return "two or more clauses"
    args = re.findall(r"\w+\(([^()]*)\)", b[0].split(":-")[1]) if ":-" in b[0] else []
    if len(args) == 1:
        return "one plain clause (a branch is lost)" if args[0] == "X,Y" else f"one clause, body ({args[0]})"
    return "one clause, body " + " ".join(f"({a})" for a in args)


def main():
    runs, data = Path(sys.argv[1]), Path(sys.argv[2])
    n, fail, cls, inv = (collections.Counter() for _ in range(4))
    for s in (0, 1, 2):
        sets = json.loads((runs / f"GRP_s{s}" / "eval.json").read_text())["sets"]
        for f in ("testD5F4", "testD7F4"):
            gold = {(j := json.loads(x))["id"]: j for x in open(data / f"{f}.jsonl", encoding="utf-8")}
            for x in sets[f]["items"]:
                it = gold[x["id"]]; R = it["rules"]; bad = not x["info"]
                g, p = norm(it["G"]), norm(x["gen"])
                heads = collections.Counter(y.split("(")[0] for y in g)
                link = {R[k]["name"] for k in ("L1", "L2") if R[k]["form"] == "union"}
                # any relation with two gold clauses that both have the plain shape, distractors included (the target has a recursive one)
                anyu = {h for h, c in heads.items() if c == 2
                        and all(re.fullmatch(rf"{h}\(X,Y\):-\w+\(X,Y\)\.", y) for y in g if y.startswith(h + "("))}
                for k, v in (("all items", True), ("a union link", bool(link)), ("any union in the gold program", bool(anyu | link)),
                             ("an inverse link", any(R[k]["form"] == "inv" for k in ("L1", "L2")))):
                    n[k] += v; fail[k] += v and bad
                if not bad:
                    continue
                cls["failures"] += 1
                wrong = [r for r in link if sorted(y for y in g if y.startswith(r + "(")) != sorted(y for y in p if y.startswith(r + "("))]
                cls["failures with a wrong union link"] += bool(wrong)
                for r in wrong:
                    cls["union: " + shape(r, [y for y in p if y.startswith(r + "(")])] += 1
                for k in ("L1", "L2"):
                    if R[k]["form"] == "inv":
                        r = R[k]["name"]; inv["inverse links in failures"] += 1
                        m = [y for y in g if y.startswith(r + "(")][0]; a = re.search(r":-(\w+)\(", m).group(1)
                        inv["written unswapped"] += f"{r}(X,Y):-{a}(X,Y)." in p
    print(json.dumps({"failure rate": {k: f"{fail[k]}/{n[k]} = {fail[k] / n[k]:.3f}" for k in n},
                      "without a union link": f"{fail['all items'] - fail['a union link']}/{n['all items'] - n['a union link']}",
                      "failed items": dict(cls.most_common()), "inverse": dict(inv)}, indent=1))


if __name__ == "__main__":
    main()
