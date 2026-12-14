"""kit40 post-hoc analyses C1-C3 (PREREG_kit40_posthoc.md). Reads stored answers only; decides nothing about kit40.

usage: posthoc_k40.py SEED_PKG EVAL_KIT40.jsonl NAME=FULL_ANSWERS.jsonl,READER_ANSWERS.jsonl [...]   -> JSON on stdout

C1  arm agreement: the full answer's spoken verdict (only tuned_finish "stop" and a "Duties:" line after "Statements:", which
    speak always writes) and the seed solver's verdict on the reader block
    (no budget, no solver error) parsed with philosophy_train.parse_verdict; agree = both present and equal.
C2  F2 error anatomy: per sentence of the F2 items (and, secondary, F4 and the literal items of the same worlds), the atoms on the
    block lines "[i] ..." against the sentence's gold facts, by facts per sentence k.
C3  literal error classes per sentence and per gold predicate and sentence template, for every adapter; s45's excess over the
    mean of s44 and s46.
The output has no timings, so two runs on the same inputs give byte-identical JSON."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import score_k40 as K  # noqa: E402  (frozen scorer: exact, facts_from, clopper_pearson; imports score_k37 as S and PT)

S, PT = K.S, K.PT
LINE = re.compile(r"^\s*\[(\d+)\]\s*(.*)$")
PROMPT_LINE = re.compile(r"^\[(\d+)\] (.*)$")
TEMPLATE_SUBS = ((re.compile(r"\bs\d+\b"), "<S>"), (re.compile(r"\bfam_[a-z]+\b"), "<O>"),
                 (re.compile(r"\b(?:url|doc)_[a-z]+\b"), "<U>"), (re.compile(r"\b[v-z]\b"), "<I>"))


def norm(atom):
    return re.sub(r"\s", "", atom)


def block_lines(text):
    """{sentence index: Counter of atoms on the lines with that index} for the Facts block (text before "Statements:")"""
    out = {}
    for raw in text.split("Statements:")[0].splitlines():
        m = LINE.match(raw)
        if m:
            c = out.setdefault(int(m.group(1)), Counter())
            c.update(f"{a.group(1)}({norm(a.group(2))})" for a in S.ATOM.finditer(m.group(2)))
    return out


def template(text):
    for rx, rep in TEMPLATE_SUBS:
        text = rx.sub(rep, text)
    return text


def prompt_sentences(item):
    """the numbered sentences as the prompt shows them, to check against meta['sentences']"""
    user = [m["content"] for m in item["messages"] if m["role"] == "user"][-1]
    return {int(m.group(1)): m.group(2) for m in (PROMPT_LINE.match(x) for x in user.splitlines()) if m}


def sentence_rows(item, text):
    """one row per gold sentence: k, gold Counter, predicted Counter; plus atoms on lines with no gold sentence"""
    sents, pred = item["meta"]["sentences"], block_lines(text)
    rows = [{"i": i, "k": len(s["facts"]), "gold": Counter(norm(f) for f in s["facts"]), "pred": pred.get(i, Counter()),
             "text": s["text"]} for i, s in enumerate(sents, 1)]
    stray = Counter()
    for i, c in pred.items():
        if not 1 <= i <= len(sents):
            stray += c
    return rows, stray


def anatomy(rows, stray):
    """sentence-level omissions/inventions; misplaced = their multiset intersection; block-level = what remains"""
    om = sum((r["gold"] - r["pred"] for r in rows), Counter())
    inv = sum((r["pred"] - r["gold"] for r in rows), Counter()) + stray
    mis = om & inv
    return {"sentence_omitted": sum(om.values()), "sentence_invented": sum(inv.values()), "misplaced": sum(mis.values()),
            "block_omitted": sum((om - mis).values()), "block_invented": sum((inv - mis).values())}


def classify(row):
    """C3 class of one literal sentence (one gold atom)"""
    g, p = row["gold"], row["pred"]
    (ga,) = list(g.elements())
    if p == g:
        return "correct", None
    if not p:
        return "omitted", None
    if p[ga] >= 1:
        return "extra", None
    if sum(p.values()) == 1:
        (pa,) = list(p.elements())
        gp, pp = ga.split("(")[0], pa.split("(")[0]
        if gp != pp:
            return "wrong_predicate", None
        gargs, pargs = ga[len(gp) + 1:-1].split(","), pa[len(pp) + 1:-1].split(",")
        return "substituted", [j for j in range(max(len(gargs), len(pargs)))
                               if j >= len(gargs) or j >= len(pargs) or gargs[j] != pargs[j]]
    return "other", None


def cp(k, n):
    return K.clopper_pearson(k, n) if n else None


def c1(pkg, items, full, reader):
    out = {}
    for r in ("L", "H"):
        rr = [x for x in items if x["meta"]["subset"] == r]
        agree = agree_right = arm1_right = disagree_arm1_right = 0
        for x in rr:
            gold, fa, ra = x["meta"]["gold"], full.get(x["id"], {}), reader.get(x["id"], {})
            a1 = fa.get("tuned_finish") == "stop" and K.exact(pkg, gold, fa.get("tuned", ""))
            arm1_right += a1
            t1 = fa.get("tuned", "")
            has_verdict = fa.get("tuned_finish") == "stop" and "Duties:" in t1.split("Statements:", 1)[-1]
            v1 = PT.parse_verdict(pkg, t1) if has_verdict else None   # an empty parse is a verdict only if one was spoken
            v2 = None
            if ra and ra.get("tuned_finish") != "budget":
                try:
                    v2 = PT.parse_verdict(pkg, PT.speak(pkg, PT.verdict(pkg, list(dict.fromkeys(K.facts_from(ra.get("tuned", "")))))))
                except Exception:  # noqa: BLE001 - a rejected atom list is no verdict
                    v2 = None
            ok = v1 is not None and v2 is not None and v1 == v2
            agree += ok
            agree_right += ok and a1
            disagree_arm1_right += (not ok) and a1
        n = len(rr)
        out[r] = {"n": n, "agree": agree, "coverage": agree / n if n else None,
                  "selective_correct": agree_right, "selective_accuracy": agree_right / agree if agree else None,
                  "selective_ci95": cp(agree_right, agree), "agree_but_wrong": agree - agree_right,
                  "arm1_correct": arm1_right, "arm1_accuracy": arm1_right / n if n else None,
                  "disagree": n - agree, "arm1_correct_on_disagree": disagree_arm1_right}
    return out


def by_k(items, answers, keep):
    acc = {}
    for x in items:
        if not keep(x):
            continue
        rows, _ = sentence_rows(x, answers.get(x["id"], {}).get("tuned", ""))
        for row in rows:
            d = acc.setdefault(str(row["k"]), {"sentences": 0, "gold_facts": 0, "omitted": 0, "invented": 0, "unread": 0})
            d["sentences"] += 1
            d["gold_facts"] += row["k"]
            d["omitted"] += sum((row["gold"] - row["pred"]).values())
            d["invented"] += sum((row["pred"] - row["gold"]).values())
            d["unread"] += not row["pred"]
    for d in acc.values():
        d["omission_rate"] = d["omitted"] / d["gold_facts"]
    return dict(sorted(acc.items()))


def block_totals(items, answers, keep):
    tot = Counter()
    for x in items:
        if keep(x):
            tot.update(anatomy(*sentence_rows(x, answers.get(x["id"], {}).get("tuned", ""))))
    return dict(sorted(tot.items()))


def c2(pkg, items, full, reader):
    f2_worlds = {x["meta"]["world"] for x in items if x["meta"]["family"] == "F2"}
    is_f2 = lambda x: x["meta"]["family"] == "F2"  # noqa: E731
    is_f4 = lambda x: x["meta"]["family"] == "F4"  # noqa: E731
    lit_f2 = lambda x: x["meta"]["subset"] == "L" and x["meta"]["world"] in f2_worlds  # noqa: E731
    by_world = {}
    for x in items:
        if x["meta"]["world"] in f2_worlds:
            by_world.setdefault(x["meta"]["world"], {})[x["meta"]["subset"]] = x
    l_only = l_only_with_omission = 0
    for d in by_world.values():
        lx, hx = d.get("L"), d.get("H")
        if not (lx and hx):
            continue
        fl, fh = full.get(lx["id"], {}), full.get(hx["id"], {})
        a1l = fl.get("tuned_finish") == "stop" and K.exact(pkg, lx["meta"]["gold"], fl.get("tuned", ""))
        a1h = fh.get("tuned_finish") == "stop" and K.exact(pkg, hx["meta"]["gold"], fh.get("tuned", ""))
        if a1l and not a1h:
            l_only += 1
            l_only_with_omission += anatomy(*sentence_rows(hx, fh.get("tuned", "")))["block_omitted"] > 0
    return {"full": {"F2_by_k": by_k(items, full, is_f2), "F2_block": block_totals(items, full, is_f2),
                     "F2_literal_same_worlds_block": block_totals(items, full, lit_f2),
                     "F4_by_k": by_k(items, full, is_f4), "F4_block": block_totals(items, full, is_f4)},
            "reader": {"F2_by_k": by_k(items, reader, is_f2), "F2_block": block_totals(items, reader, is_f2)},
            "F2_L_only_worlds": l_only, "F2_L_only_with_block_omission": l_only_with_omission}


def c3(items, full):
    classes, by_pred, by_tpl, positions = Counter(), {}, {}, Counter()
    for x in items:
        if x["meta"]["subset"] != "L":
            continue
        rows, _ = sentence_rows(x, full.get(x["id"], {}).get("tuned", ""))
        for row in rows:
            cls, pos = classify(row)
            classes[cls] += 1
            pred = next(iter(row["gold"])).split("(")[0]
            tpl = template(row["text"])
            for key, table in ((pred, by_pred), (tpl, by_tpl)):
                d = table.setdefault(key, {"sentences": 0, "errors": 0})
                d["sentences"] += 1
                d["errors"] += cls != "correct"
            if cls == "substituted":
                positions[f"{pred}:{','.join(map(str, pos))}"] += 1
    return {"classes": dict(sorted(classes.items())), "errors": sum(v for k, v in classes.items() if k != "correct"),
            "by_predicate": dict(sorted(by_pred.items())), "by_template": dict(sorted(by_tpl.items())),
            "substituted_positions": dict(sorted(positions.items()))}


def excess(c3s, level):
    """s45's errors minus the mean of s44 and s46, per key of `level`; share of the total excess in the top 2/3 keys"""
    keys = set().union(*(c3s[a][level] for a in ("s44", "s45", "s46")))
    err = lambda a, k: c3s[a][level].get(k, {}).get("errors", 0)  # noqa: E731
    ex = {k: err("s45", k) - (err("s44", k) + err("s46", k)) / 2 for k in keys}
    total = c3s["s45"]["errors"] - (c3s["s44"]["errors"] + c3s["s46"]["errors"]) / 2
    top = sorted(ex.items(), key=lambda kv: (-kv[1], kv[0]))
    return {"total_excess": total, "keys": len(keys), "top": top[:10],
            "top2_share": sum(v for _, v in top[:2]) / total if total > 0 else None,
            "top3_share": sum(v for _, v in top[:3]) / total if total > 0 else None}


def main():
    pkg, items = S.K36.load_pkg(sys.argv[1]), S.load(sys.argv[2])   # the frozen scorer's own loaders
    mismatch = 0
    for x in items:
        shown = prompt_sentences(x)
        mismatch += any(shown.get(i) != s["text"] for i, s in enumerate(x["meta"]["sentences"], 1))
    runs = {}
    for arg in sys.argv[3:]:
        name, paths = arg.split("=", 1)
        fp, rp = paths.split(",")
        full, reader = {r["id"]: r for r in S.load(fp)}, {r["id"]: r for r in S.load(rp)}
        runs[name] = {"C1": c1(pkg, items, full, reader), "C2": c2(pkg, items, full, reader), "C3": c3(items, full)}
    c3s = {a: runs[a]["C3"] for a in runs}
    out = {"items": len(items), "prompt_sentence_mismatch_items": mismatch, "runs": runs}
    if all(a in c3s for a in ("s44", "s45", "s46")):
        out["C3_s45_excess"] = {"by_predicate": excess(c3s, "by_predicate"), "by_template": excess(c3s, "by_template")}
    print(json.dumps(out, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
