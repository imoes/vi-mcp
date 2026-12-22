"""PREREG_CT_EI_A_AMEND1: mutation score of verify_informative, independent of stage A's programs (EvalPlus-style). For every gold
program of the given question files, one mutant per kind (seeded):
  head_swap   - one answer-relevant rule moved under another relation name of the program (stage A's main failure kind);
  filter_swap - in one rule, a unary filter qK replaced by another qJ of the item;
  rule_drop   - one answer-relevant rule deleted;
  rule_extra  - a copy of one rule added under another relation name;
  answer_edit - in the answer rule, one body relation replaced by another relation of the program.
A mutant is SEMANTICALLY DIFFERENT if it differs from gold on the item facts or on some audit2 set (200 informative dense sets plus
per-rule sensitivity sets). The ESCAPE RATE = semantically different mutants that verify_informative(n = 40) accepts, divided by
all semantically different mutants. Equivalent-looking mutants (no difference found) are counted apart.
usage: ei_mutants.py OUT.json QUESTIONS.jsonl [...] [--procs 6]"""
import argparse
import collections
import json
import random
import re
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

KINDS = ("head_swap", "filter_swap", "rule_drop", "rule_extra", "answer_edit")
HEAD = re.compile(r"^\s*([a-z]\w*)")


def mutate(gold, kind, rnd, item_q):
    import ei_verifier as V  # noqa: PLC0415
    lines = [ln for ln in gold.splitlines() if ln.strip()]
    rules = [i for i, ln in enumerate(lines) if ":-" in ln and not ln.startswith("#")]
    rel = [i for i in rules if not lines[i].startswith("answer")]
    ans = [i for i in rules if lines[i].startswith("answer")]
    relevant = {rules[j] for j in V.answer_relevant(gold)}
    heads = sorted({HEAD.match(lines[i]).group(1) for i in rel})
    if kind == "head_swap" or kind == "rule_extra":
        cand = [i for i in rel if i in relevant] if kind == "head_swap" else rel
        if not cand or len(heads) < 2:
            return None
        i = rnd.choice(cand)
        h = HEAD.match(lines[i]).group(1)
        new = rnd.choice([x for x in heads if x != h]) + lines[i][len(h):]
        out = lines[:i] + [new] + lines[i + 1:] if kind == "head_swap" else lines + [new]
    elif kind == "filter_swap":
        cand = [i for i in rules if re.search(r"\bq\d+\(", lines[i])]
        if not cand or len(item_q) < 2:
            return None
        i = rnd.choice(cand)
        qs = re.findall(r"\b(q\d+)\(", lines[i])
        old = rnd.choice(qs)
        newq = rnd.choice([q for q in item_q if q != old])
        out = lines[:i] + [re.sub(rf"\b{old}\(", f"{newq}(", lines[i], count=1)] + lines[i + 1:]
    elif kind == "rule_drop":
        cand = [i for i in rel if i in relevant]
        if not cand:
            return None
        i = rnd.choice(cand)
        out = lines[:i] + lines[i + 1:]
    elif kind == "answer_edit":
        if not ans or len(heads) < 2:
            return None
        i = ans[0]
        used = [h for h in re.findall(r"\b(s\d+)\(", lines[i])]
        if not used:
            return None
        old = rnd.choice(used)
        new = rnd.choice([h for h in heads if h != old])
        out = lines[:i] + [re.sub(rf"\b{old}\(", f"{new}(", lines[i], count=1)] + lines[i + 1:]
    else:
        raise ValueError(kind)
    m = "\n".join(out) + "\n"
    return None if m == gold.strip() + "\n" else m


def work(it):
    import ei_verifier as V  # noqa: PLC0415
    rnd = random.Random(f"ct-ei:mutant:{it['id']}")
    item_q = sorted(set(re.findall(r"\b(q\d+)\(", it["facts_prog"])))
    sets, info = V.audit2_sets(it)
    inf40 = V.informative_sets(it, 40)
    res = []
    for kind in KINDS:
        m = mutate(it["G"], kind, rnd, item_q)
        if m is None:
            res.append((kind, "not applicable"))
            continue
        if V.text_screen(m) or V.ast_screen(m, V.gold_constants(it["G"]), V.input_predicates(it)):
            res.append((kind, "refused by screen"))
            continue
        st, ans = V._solve_one(m + "\n" + it["facts_prog"])
        diff_item = (st, ans) != ("ok", [it["answer"]])
        diff = diff_item or not V._decide(it, m, sets, "x", 60, item_first=False)["accept"]
        acc = V.verify_informative(it, m, sets_cache=inf40)["accept"]
        res.append((kind, ("different" if diff else "no difference found") + (":accepted" if acc else ":refused")))
    return it["id"], res, info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("files", nargs="+"); ap.add_argument("--procs", type=int, default=6)
    a = ap.parse_args()
    items = [json.loads(x) for f in a.files for x in open(f, encoding="utf-8")]
    cnt = collections.Counter()
    sens = collections.Counter()
    examples = collections.defaultdict(list)
    with ProcessPoolExecutor(a.procs, mp_context=get_context("forkserver")) as ex:
        for qid, res, info in ex.map(work, items, chunksize=10):
            for kind, verdict in res:
                cnt[(kind, verdict)] += 1
                if verdict == "different:accepted" and len(examples[kind]) < 3:
                    examples[kind].append(qid)
            sens["rules_without_sensitivity"] += len(info["rules_without_sensitivity"])
            sens["sensitivity_sets"] += info["sensitivity"]
            sens["items_with_200_informative"] += info["informative"] >= 200
    per = {}
    for k in KINDS:
        d = cnt[(k, "different:accepted")] + cnt[(k, "different:refused")]
        per[k] = {"different": d, "escaped (accepted)": cnt[(k, "different:accepted")],
                  "escape_rate": round(cnt[(k, "different:accepted")] / d, 5) if d else None,
                  "no difference found": cnt[(k, "no difference found:accepted")] + cnt[(k, "no difference found:refused")],
                  "refused by screen": cnt[(k, "refused by screen")], "not applicable": cnt[(k, "not applicable")]}
    d_all = sum(v["different"] for v in per.values())
    e_all = sum(v["escaped (accepted)"] for v in per.values())
    out = {"items": len(items), "files": a.files, "by_kind": per, "different_total": d_all, "escaped_total": e_all,
           "escape_rate_total": round(e_all / d_all, 5) if d_all else None, "audit2": dict(sens), "examples_escaped": dict(examples)}
    Path(a.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
