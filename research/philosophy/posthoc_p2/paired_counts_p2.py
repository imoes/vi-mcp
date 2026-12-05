"""Item-paired counts run 34 vs run 35 that FINETUNING_PAPER §5.30 and §5.34 cite (REPRODUCE groups 18 and 19), written 29.11.2026
after the examiner's round-3 recount showed that the shipped answers suffice. Definitions are those of score_k36.py:
  pressure facts     pressure_heldout: the "[i] fact" lines (unknown dropped) equal the gold facts (score_k36.facts_of)
  paraphrase worlds  judge_paraphrase: every answer predicate right and the duties exact (score_k36's world exact)
  Speaking for       every "[k] Speaking for claim sN: member X, source O." sentence of a prompt; the fact line k equals
                     line(sN, pos, O, X); "self" when X is sN's author in the gold facts, "other" otherwise
Each pair is (run 34 right, run 35 right); the exact two-sided sign test is on the discordant pairs.
usage: paired_counts_p2.py SEED_PKG.py EVAL.jsonl RUN34_ANSWERS.jsonl RUN35_ANSWERS.jsonl"""
import json
import re
import sys
from math import comb
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research" / "philosophy" / "kit36"))
import score_k36 as K  # noqa: E402

PT = K.PT


def sign_p(a, b):
    n = a + b
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(a, b) + 1)) / 2 ** n)


def pairs_summary(pairs):
    both = sum(1 for x, y in pairs if x and y)
    only34 = sum(1 for x, y in pairs if x and not y)
    only35 = sum(1 for x, y in pairs if y and not x)
    return {"n": len(pairs), "run34": sum(x for x, _ in pairs), "run35": sum(y for _, y in pairs), "both": both,
            "run34_only": only34, "run35_only": only35, "run35_gains_losses": f"+{only35}/-{only34}",
            "p_two_sided": sign_p(only34, only35)}


def main():
    pkg = K.load_pkg(sys.argv[1])
    ev = {(e["set"], e["id"]): e for e in K.jl(sys.argv[2])}
    a34 = {(r["set"], r["id"]): r for r in K.jl(sys.argv[3])}
    a35 = {(r["set"], r["id"]): r for r in K.jl(sys.argv[4])}
    common = [i for i in ev if i in a34 and i in a35]

    def facts_ok(i, a):
        gold = sorted(re.sub(r"\s", "", f) for f in ev[i]["meta"]["facts"].splitlines() if f.strip())
        return K.facts_of(a[i]["tuned"]) == gold

    def world_ok(i, a):
        sc = PT.score(pkg, ev[i]["meta"]["gold"], PT.parse_verdict(pkg, a[i]["tuned"]))
        return sc["duties_exact"] and all(v.get("wrong", 0) == 0 and v.get("missing", 0) == 0 for v in sc["answers"].values())

    out = {"pressure_facts": pairs_summary([(facts_ok(i, a34), facts_ok(i, a35)) for i in common if i[0] == "pressure_heldout"]),
           "paraphrase_worlds": pairs_summary([(world_ok(i, a34), world_ok(i, a35)) for i in common if i[0] == "judge_paraphrase"])}
    speak = {"self": [], "other": []}
    for i in common:
        e = ev[i]
        if "facts" not in e.get("meta", {}) or len(e["messages"]) < 2:
            continue
        gold = [re.sub(r"\s", "", f) for f in e["meta"]["facts"].splitlines() if f.strip()]
        authors = {m.group(1): m.group(2) for f in gold if (m := re.match(r"author\((\w+),(\w+)\)", f))}
        for m in K.SPEAK.finditer(e["messages"][1]["content"]):
            k, s, x, o = int(m.group(1)), m.group(2), m.group(3), m.group(4)
            want = f"line({s},pos,{o},{x})"
            speak["self" if authors.get(s) == x else "other"].append(
                (K.fact_line(a34[i]["tuned"], k) == want, K.fact_line(a35[i]["tuned"], k) == want))
    out["speaking_for_self"] = pairs_summary(speak["self"])
    out["speaking_for_other"] = pairs_summary(speak["other"])
    out["speaking_for_pooled"] = pairs_summary(speak["self"] + speak["other"])
    out["note"] = "sentence-level pairs; sentences of one world are not independent (clustered)"
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
