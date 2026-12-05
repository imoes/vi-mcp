"""POSTHOC_literalness_Z4: verbatim overlap between a philosophy world prompt and its gold facts / verdict, and accuracy of
existing run outputs on the most vs least literal third. Deterministic; see docs/POSTHOC_literalness_Z4.md.

usage: literal_overlap.py SEED_PKG.py EVAL.jsonl SFT.jsonl SYNHO.jsonl NAME=ANSWERS.jsonl [NAME=ANSWERS.jsonl ...]"""
import importlib.util
import json
import random
import re
import statistics as st
import sys
from math import comb

sys.path.insert(0, __file__.rsplit("/research/", 1)[0])
from clingo_object import philosophy_train as PT  # noqa: E402

SEED = 20261128
SETS = ("judge_same", "judge_paraphrase", "judge_more", "pressure_heldout", "package_worlds")
WORD = re.compile(r"[a-z0-9_]+")
FACT = re.compile(r"^\s*(\w+)\((.*)\)\s*$")
IDENT = re.compile(r"^(s\d+|fam_\w+|url_\w+|doc_\w+|[a-z])$")   # statement, origin, source and member names


def toks(text):
    out = set()
    for t in WORD.findall(text.lower()):
        out.add(t)
        if "_" in t:
            out.update(p for p in t.split("_") if p)
    return out


def fact_tokens(f):
    m = FACT.match(f)
    if not m:
        return None
    pred, args = m.group(1), [a.strip() for a in m.group(2).split(",") if a.strip()]
    words = set(p for p in pred.split("_") if p) | {a for a in args if not IDENT.match(a)}
    ids = {a for a in args if IDENT.match(a)}
    return words, ids


def sentences(prompt):
    body = prompt.split("Situation:", 1)[-1]
    numbered = re.findall(r"^\[\d+\]\s*(.+)$", body, re.M)
    if numbered:
        return numbered
    body = body.split("\n")[0]
    return [s for s in re.split(r"(?<=\.)\s+", body) if s.strip()]


def share(part, sent_toks):
    return len(part & sent_toks) / len(part) if part else None


def overlap(prompt, facts, verdict):
    sents = [toks(s) for s in sentences(prompt)]
    L, Lw, Li = [], [], []
    for f in facts:
        ft = fact_tokens(f)
        if ft is None or not sents:
            continue
        words, ids = ft
        best = max(sents, key=lambda s: (len((words | ids) & s), len(words & s)))
        L.append(share(words | ids, best))
        if words:
            Lw.append(share(words, best))
        if ids:
            Li.append(share(ids, best))
    vt = toks(verdict) if verdict else set()
    return {"L": st.mean(L) if L else None, "L_word": st.mean(Lw) if Lw else None, "L_id": st.mean(Li) if Li else None,
            "V": share(vt, toks(prompt)) if vt else None, "lines_per_fact": len(sents) / len(facts) if facts else None}


def facts_of(text):
    block = text.split("Statements:")[0]
    return sorted(re.sub(r"\s", "", m.group(2)) for m in re.finditer(r"^\s*\[(\d+)\]\s*(.+)$", block, re.M)
                  if m.group(2).strip() != "unknown")


def world_exact(pkg, gold, text):
    sc = PT.score(pkg, gold, PT.parse_verdict(pkg, text))
    return sc["duties_exact"] and all(v.get("wrong", 0) == 0 and v.get("missing", 0) == 0 for v in sc["answers"].values())


def fisher(a, n1, b, n2):
    """two-sided Fisher exact p for a/n1 vs b/n2 (sum of tables no more likely than the observed one)."""
    k, n = a + b, n1 + n2
    pr = lambda x: comb(n1, x) * comb(n2, k - x) / comb(n, k)
    p0 = pr(a)
    return min(1.0, sum(pr(x) for x in range(max(0, k - n2), min(k, n1) + 1) if pr(x) <= p0 * (1 + 1e-9)))


def mean(xs):
    xs = [x for x in xs if x is not None]
    return round(st.mean(xs), 3) if xs else None


def describe(items, runs):
    out = {"n": len(items), "sets": {}, "L": mean(i["L"] for i in items), "L_word": mean(i["L_word"] for i in items),
           "L_id": mean(i["L_id"] for i in items), "V": mean(i["V"] for i in items),
           "lines_per_fact": mean(i["lines_per_fact"] for i in items)}
    for i in items:
        out["sets"][i["set"]] = out["sets"].get(i["set"], 0) + 1
    for r in runs:
        have = [i for i in items if r in i["acc"]]
        out[f"{r}_world_exact"] = f"{sum(i['acc'][r]['world'] for i in have)}/{len(have)}"
        out[f"{r}_facts_exact"] = f"{sum(i['acc'][r]['facts'] for i in have)}/{len(have)}"
    return out


def main():
    spec = importlib.util.spec_from_file_location("k120", sys.argv[1])
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    pkg = m.PACKAGE
    ev = [json.loads(l) for l in open(sys.argv[2]) if l.strip()]
    sft = [json.loads(l) for l in open(sys.argv[3]) if l.strip()]
    syn = [json.loads(l) for l in open(sys.argv[4]) if l.strip()]
    runs = {}
    for a in sys.argv[5:]:
        name, path = a.split("=", 1)
        runs[name] = {(r["set"], r["id"]): r for r in map(json.loads, open(path)) if True}
    pop = []
    for e in ev:
        if e["set"] not in SETS or "gold" not in e["meta"] or "facts" not in e["meta"]:
            continue
        prompt = e["messages"][-1]["content"]
        facts = [f.strip() for f in e["meta"]["facts"].splitlines() if f.strip()]
        it = {"key": f"{e['set']}|{e['id']}", "set": e["set"], "id": e["id"], **overlap(prompt, facts, e["gold_text"]), "acc": {}}
        gfacts = sorted(re.sub(r"\s", "", f) for f in facts)
        for r, ans in runs.items():
            a = ans.get((e["set"], e["id"]))
            if a is not None:
                it["acc"][r] = {"world": world_exact(pkg, e["meta"]["gold"], a["tuned"]), "facts": facts_of(a["tuned"]) == gfacts}
        it["prompt"], it["gold_facts"], it["gold_text"] = prompt, facts, e["gold_text"]
        pop.append(it)
    rnd = random.Random(SEED)
    keys = sorted(i["key"] for i in pop)
    sample_keys = rnd.sample(keys, 50)
    by = {i["key"]: i for i in pop}
    sample = [by[k] for k in sample_keys]
    tie = {k: rnd.random() for k in sample_keys}
    ranked = sorted(sample, key=lambda i: (i["L"], tie[i["key"]]))
    thirds = {"bottom": ranked[:17], "middle": ranked[17:33], "top": ranked[33:]}
    out = {"population": describe(pop, runs), "sample": describe(sample, runs),
           "thirds": {k: describe(v, runs) for k, v in thirds.items()}, "top_vs_bottom": {}, "within_set": {},
           "L_values_in_sample": sorted({round(i["L"], 3) for i in sample})}
    for r in runs:
        for kind in ("world", "facts"):
            t = [i for i in thirds["top"] if r in i["acc"]]; b = [i for i in thirds["bottom"] if r in i["acc"]]
            a1, a2 = sum(i["acc"][r][kind] for i in t), sum(i["acc"][r][kind] for i in b)
            if t and b:
                out["top_vs_bottom"][f"{r}_{kind}"] = {"top": f"{a1}/{len(t)}", "bottom": f"{a2}/{len(b)}",
                                                       "diff": round(a1 / len(t) - a2 / len(b), 3), "fisher_p": round(fisher(a1, len(t), a2, len(b)), 3)}
    for s in SETS:   # extra: whole population, within one set, split at that set's median L
        items = sorted((i for i in pop if i["set"] == s), key=lambda i: i["L"])
        if len(items) < 4:
            continue
        med = st.median(i["L"] for i in items)
        lo, hi = [i for i in items if i["L"] < med], [i for i in items if i["L"] > med]
        out["within_set"][s] = {"n": len(items), "L_range": [round(items[0]["L"], 3), round(items[-1]["L"], 3)],
                                "below_median": describe(lo, runs), "above_median": describe(hi, runs)}
    sft_w = []
    for r in sft:
        q = r["messages"][-2]["content"]
        if "Situation:" not in q or "facts" not in r.get("meta", {}):
            continue
        facts = [f.strip() for f in r["meta"]["facts"].splitlines() if f.strip()]
        sft_w.append({"set": "sft_" + r["meta"].get("task", "?"), **overlap(q, facts, r["messages"][-1]["content"]), "acc": {}})
    out["sft_rows"] = describe(sft_w, [])
    out["sft_rows_by_task"] = {t: describe([i for i in sft_w if i["set"] == t], []) for t in sorted({i["set"] for i in sft_w})}
    out["syn_ho_keys"] = sorted(syn[0].keys()) if syn else []
    out["examples"] = {}
    for name, grp in (("least_literal", ranked[:3]), ("most_literal", ranked[-3:])):
        out["examples"][name] = [{"key": i["key"], "L": round(i["L"], 3), "L_word": i["L_word"] and round(i["L_word"], 3),
                                  "V": i["V"] and round(i["V"], 3), "acc": i["acc"],
                                  "prompt_lines": sentences(i["prompt"])[:6], "gold_facts": i["gold_facts"][:6]} for i in grp]
    out["sample_items"] = [{k: i[k] for k in ("key", "L", "L_word", "L_id", "V", "lines_per_fact", "acc")} for i in ranked]
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
