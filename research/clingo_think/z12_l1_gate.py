"""PREREG_CT_Z12_L1 §6: the gate after GR-P seed 0.
Continue to the full run only if (a) C1 (GR "info": first try plus up to 2 repairs with the item's own report) on testD7F4 >= 0.70
(420 / 600) AND (b) the inverse clause is written correctly in >= 50 % of the link-inverse clauses of testD7 (first tries, counted
with z12_failure_anatomy.py's rule). Guards: testT7 first-try share < 0.95 or testI first-try share < 0.5 marks the run damaged and
fails the gate.
usage: z12_l1_gate.py DATA_DIR EVAL_JSON > gate.json"""
import json
import re
import sys
from pathlib import Path

INV = re.compile(r"^(\w+)\(X,Y\):-(\w+)\(Y,X\)\.$")


def norm_lines(prog):
    return [re.sub(r"\s+", "", x) for x in prog.splitlines() if x.strip() and not x.strip().startswith("#")]


def main():
    data, ev = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text())
    sets = ev["sets"]
    share = lambda f, k: sum(1 for r in sets[f]["items"] if r.get(k)) / len(sets[f]["items"])  # noqa: E731
    gold = {json.loads(x)["id"]: json.loads(x) for x in open(data / "testD7.jsonl", encoding="utf-8")}
    clauses = correct = 0
    for r in sets["testD7"]["items"]:
        g = gold[r["id"]]; R = g["rules"]
        names = {R[x]["name"] for x in ("L1", "L2") if R[x]["form"] == "inv"}
        gen = set(norm_lines(r["gen"]))
        for m in (INV.match(x) for x in norm_lines(g["G"])):
            if m and m.group(1) in names:
                clauses += 1
                correct += f"{m.group(1)}(X,Y):-{m.group(2)}(Y,X)." in gen
    c1 = share("testD7F4", "info")
    inv = correct / clauses
    t7, ti = share("testT7", "none"), share("testI", "none")
    damaged = t7 < 0.95 or ti < 0.5
    passed = (not damaged) and c1 >= 0.70 and inv >= 0.50
    print(json.dumps({"C1_testD7F4": c1, "inverse_correct_testD7": [correct, clauses, inv], "testT7_first_try": t7,
                      "testI_first_try": ti, "damaged": damaged, "gate": "PASS" if passed else "FAIL",
                      "rule": "PREREG_CT_Z12_L1 §6"}, indent=1))


if __name__ == "__main__":
    main()
