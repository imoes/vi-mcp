"""CT-S2, exploratory and descriptive (coordinator's request of 01.12.2026, after the recount of analysis_seeds012.json): why does G
seed 0 fail on the held-out-template files testD5/testD7 while G seeds 1 and 2 do not? No rescoring, no rerun; the frozen scores
are not touched. For arms G and GR, seeds 0-2, every test file, it counts on the generated FIRST-TRY programs ("gen"):
- ans_eq: the answer/1 line equals the gold program's (whitespace ignored);
- no_filter: the answer line is "answer(Y) :- T(src,Y)." without the asked unary (the gold line is "answer(Y) :- T(src,Y), qK(Y).");
- rules_eq: the multiset of all other non-comment lines equals the gold program's (link, target and distractor rules).
It also prints the 10 testD7 items drawn with random.Random("ct-s2:g0-anomaly:testD7") from the ids in numeric order.
usage: g0_anomaly_check.py RUNS_DIR DATA_DIR > out.json"""
import json
import random
import re
import sys
from pathlib import Path

FILES = ("testI", "testD5", "testD7", "testT7", "testA5")
NO_FILTER = re.compile(r"answer\(Y\):-s\d+\(e\d+,Y\)\.")


def norm(s):
    return re.sub(r"\s+", "", s)


def answer_line(prog):
    lines = [x.strip() for x in prog.splitlines() if x.strip().startswith("answer(")]
    return lines[0] if len(lines) == 1 else ("<none>" if not lines else "<multi>")


def other_lines(prog):
    return sorted(norm(x) for x in prog.splitlines() if x.strip() and not x.strip().startswith(("answer(", "#")))


def main():
    runs, data = Path(sys.argv[1]), Path(sys.argv[2])
    out = {"note": "exploratory, descriptive; first-try programs; no rescoring", "counts": {}, "sample_testD7": None}
    gold = {f: {json.loads(ln)["id"]: json.loads(ln) for ln in open(data / f"{f}.jsonl", encoding="utf-8")} for f in FILES}
    for f in FILES:
        for arm in ("G", "GR"):
            for s in (0, 1, 2):
                ev = {x["id"]: x for x in json.loads((runs / f"{arm}_s{s}" / "eval.json").read_text())["sets"][f]["items"]}
                out["counts"][f"{f}/{arm}{s}"] = {
                    "n": len(ev),
                    "ans_eq": sum(norm(answer_line(v["gen"])) == norm(answer_line(gold[f][k]["G"])) for k, v in ev.items()),
                    "no_filter": sum(bool(NO_FILTER.fullmatch(norm(answer_line(v["gen"])))) for v in ev.values()),
                    "rules_eq": sum(other_lines(v["gen"]) == other_lines(gold[f][k]["G"]) for k, v in ev.items())}
    e0 = {x["id"]: x for x in json.loads((runs / "G_s0" / "eval.json").read_text())["sets"]["testD7"]["items"]}
    e1 = {x["id"]: x for x in json.loads((runs / "G_s1" / "eval.json").read_text())["sets"]["testD7"]["items"]}
    ids = sorted(e0, key=lambda k: int(k.split("-")[1]))
    pick = random.Random("ct-s2:g0-anomaly:testD7").sample(ids, 10)
    out["sample_testD7"] = [{"id": k, "gold_answer_line": answer_line(gold["testD7"][k]["G"]),
                             "G0_answer_line": answer_line(e0[k]["gen"]), "G0_none": e0[k]["none"], "G0_report": e0[k]["report"],
                             "G1_answer_line": answer_line(e1[k]["gen"]), "G1_none": e1[k]["none"], "G1_report": e1[k]["report"],
                             "G0_rules_eq": other_lines(e0[k]["gen"]) == other_lines(gold["testD7"][k]["G"]),
                             "G1_rules_eq": other_lines(e1[k]["gen"]) == other_lines(gold["testD7"][k]["G"])} for k in pick]
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
