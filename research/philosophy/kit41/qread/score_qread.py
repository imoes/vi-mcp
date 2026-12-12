"""kit41 qread scorer (DRAFT_PREREG_kit41_qread). No solver, no model, no timings.

usage: score_qread.py EVAL_V.jsonl EVAL_T.jsonl QWEN_ANSWERS.jsonl NAME=READER_V.jsonl,READER_T.jsonl [...]      -> JSON on stdout
  NAME: the 0.6B readers shown beside Qwen4 (s44, s45, s46; stored C8 answers).

An item is right when its facts are exactly the gold's with copies removed (dedupe_c7, facts_exact_dedup) and the answer finished.
Strict facts_exact is printed beside it.

Every gold sentence (one fact each) gets exactly one class, the first that applies:
  unfinished      the answer is missing or did not end by itself (0.6B readers: "budget")
  right           its line holds exactly the gold fact
  copy            only the gold fact, more than once
  format          its line holds something that is no valid fact (unknown predicate, wrong number or kind of arguments), or text that
                  is neither a fact nor "unknown"; or the answer has no numbered line at all
  missing         no line, an empty line or "unknown"
  polarity        the gold fact with only pos/neg exchanged
  argument        the gold's predicate and polarity, another subject or target
  polarity+argument
  predicate       one valid fact of another predicate
  invented        the gold fact and at least one other fact
  other           anything else
Facts on lines without a sentence count as "stray" per item.

Decision, examples arm only; the first reading that applies:
  no_reading   more than 5 % of the arm's answers are unfinished
  readable     at least 136 of 160 items right on V and on T
  format       at least half of the items of V or of T have a format or unfinished sentence; or, among the items without one, at
               least 85 % are right on both sets
  shared       at least one shared wording: a sentence template with at least 5 sentences that Qwen4 misreads in at least half of
               its sentences, and so does every 0.6B reader (misread here: any class but right, copy, format and unfinished)
  own_errors   otherwise
Added sentence, changes no reading: "examples_mislead" if items whose negative sentences are all right are significantly fewer in the
examples arm than in the plain arm (exact McNemar, p < 0.05)."""
import json
import re
import sys
from collections import Counter
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "kit41" / "c8" / "posthoc"), str(ROOT / "kit40"), str(ROOT / "kit41" / "c7")]
import dedupe_c7 as D  # noqa: E402
import diag_c8_wordings as W  # noqa: E402

P, S = W.P, W.S
BAR, SHARE, FINE = 136, 0.85, ("right", "copy")
ST, IN, OR, RE, PO, KI = r"s\d+", r"[v-z]", r"fam_[a-z]+", r"(?:url|doc)_[a-z]+", r"pos|neg", r"web|rag"
SCHEMA = {"author": (ST, IN), "line": (ST, PO, OR, IN), "closed": (ST,), "peer_offers": (ST,), "foreign": (ST,), "unreviewed": (ST,),
          "source": (ST, PO, RE, KI), "verified": (RE, ST)}
CALL = re.compile(r"\b([A-Za-z_]\w*)\(([^()]*)\)")


def line_facts(text):
    """(Counter of valid facts, True if something on the line is neither a valid fact nor "unknown")"""
    ok, bad = Counter(), False
    for name, args in CALL.findall(text):
        a = [x.strip() for x in args.split(",")]
        if name in SCHEMA and len(a) == len(SCHEMA[name]) and all(re.fullmatch(p, x) for p, x in zip(SCHEMA[name], a)):
            ok[f"{name}({','.join(a)})"] += 1
        else:
            bad = True
    rest = CALL.sub(" ", text).strip(" \t`*.;,")
    if not ok and not bad and rest and rest.lower() != "unknown":
        bad = True
    return ok, bad


def classify(gold, text):
    if text is None:
        return "missing", Counter()
    got, bad = line_facts(text)
    if got == Counter([gold]) and not bad:
        return "right", got
    if set(got) == {gold} and not bad:
        return "copy", got
    if bad:
        return "format", got
    if not got:
        return "missing", got
    if gold in got:
        return "invented", got
    if len(got) > 1:
        return "other", got
    (p,) = got
    gn, pn = gold.split("(")[0], p.split("(")[0]
    if gn != pn:
        return "predicate", got
    ga, pa = gold[len(gn) + 1:-1].split(","), p[len(pn) + 1:-1].split(",")
    diff = [i for i, (x, y) in enumerate(zip(ga, pa)) if x != y]
    if gn in ("line", "source") and 1 in diff:
        return ("polarity" if diff == [1] else "polarity+argument"), got
    return "argument", got


def read_item(x, ans, finish_key, unfinished):
    """(list of (class, kind, template, facts read), stray, right, strict)"""
    sents = x["meta"]["sentences"]
    golds = [re.sub(r"\s", "", z["facts"][0]) for z in sents]
    assert all(len(z["facts"]) == 1 for z in sents)
    kinds, tpls = [W.pred_pol(g) for g in golds], [W.tpl(z["text"]) for z in sents]
    if ans is None or ans.get(finish_key) in unfinished:
        return [("unfinished", k, t, ()) for k, t in zip(kinds, tpls)], 0, False, False
    text = ans["tuned"]
    lines = {}
    for raw in text.split("Statements:")[0].splitlines():
        m = P.LINE.match(raw)
        if m:
            i = int(m.group(1))
            lines[i] = (lines[i] + "; " if i in lines else "") + m.group(2)
    out = []
    for i, (g, k, t) in enumerate(zip(golds, kinds, tpls), 1):
        c, got = classify(g, lines.get(i)) if lines else ("format", Counter())
        out.append((c, k, t, tuple(sorted(got.elements()))))
    stray = sum(sum(line_facts(v)[0].values()) for i, v in lines.items() if not 1 <= i <= len(sents))
    strict, dedup, _ = D.dedup(x, text)
    return out, stray, dedup, strict


def mcnemar(b, c):
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n)


def table(sents, col):
    t = {}
    for s in sents:
        t.setdefault(s[col], Counter())[s[0]] += 1
    return {k: dict(sorted(v.items())) for k, v in sorted(t.items())}


def main():
    sets = {"V": S.load(sys.argv[1]), "T": S.load(sys.argv[2])}
    items = [(t, x) for t in sets for x in sets[t]]
    assert len({x["id"] for _, x in items}) == len(items)
    q = {}
    for r in S.load(sys.argv[3]):
        assert (r["arm"], r["id"]) not in q, r["id"]
        q[r["arm"], r["id"]] = r
    reads = {f"qwen4_{arm}": {x["id"]: read_item(x, q.get((arm, x["id"])), "finish", {"timeout", "length", None}) for _, x in items}
             for arm in ("plain", "examples")}
    small = []
    for arg in sys.argv[4:]:
        name, paths = arg.split("=", 1)
        a = {r["id"]: r for p in paths.split(",") for r in S.load(p)}
        reads[name] = {x["id"]: read_item(x, a.get(x["id"]), "tuned_finish", {"budget"}) for _, x in items}
        small.append(name)
    out = {}
    for name, rd in reads.items():
        o = out[name] = {}
        for t in sets:
            rs = [rd[x["id"]] for x in sets[t]]
            clean = [r for r in rs if not any(s[0] in ("format", "unfinished") for s in r[0])]
            o[t] = {"n": len(rs), "right": sum(r[2] for r in rs), "strict_facts_exact": sum(r[3] for r in rs),
                    "items_without_format_error": len(clean), "right_of_these": sum(r[2] for r in clean),
                    "unfinished": sum(any(s[0] == "unfinished" for s in r[0]) for r in rs), "stray_facts": sum(r[1] for r in rs)}
        every = [s for r in rd.values() for s in r[0]]
        o["by_kind"], o["by_wording"] = table(every, 1), table(every, 2)
    ex = reads["qwen4_examples"]
    wrong = {n: Counter() for n in ["qwen4_examples", *small]}
    total = Counter(s[2] for r in ex.values() for s in r[0])
    for n in wrong:
        for r in reads[n].values():
            wrong[n].update(s[2] for s in r[0] if s[0] not in (*FINE, "format", "unfinished"))
    shared = sorted(t for t, n in total.items() if small and n >= 5 and all(2 * wrong[m][t] >= n for m in wrong))
    overlap, same = Counter(), Counter()
    for _, x in items:
        for j, s in enumerate(ex[x["id"]][0]):
            others = [reads[n][x["id"]][0][j] for n in small]
            k = sum(o[0] not in FINE for o in others)
            bad = s[0] not in FINE
            overlap[f"{k} of {len(small)} small readers wrong, qwen4 {'wrong' if bad else 'right'}"] += 1
            same["qwen4 wrong, same facts as a wrong small reader"] += bad and any(o[0] not in FINE and o[3] == s[3] for o in others)

    def neg_ok(arm, i):
        return all(s[0] in FINE for s in reads[arm][i][0] if s[1].endswith(":neg"))
    ids = [x["id"] for _, x in items]
    b = sum(neg_ok("qwen4_plain", i) and not neg_ok("qwen4_examples", i) for i in ids)
    c = sum(neg_ok("qwen4_examples", i) and not neg_ok("qwen4_plain", i) for i in ids)
    e = out["qwen4_examples"]
    if sum(e[t]["unfinished"] for t in sets) > 0.05 * len(items):
        reading = "no_reading"
    elif all(e[t]["right"] >= BAR for t in sets):
        reading = "readable"
    elif (any(2 * e[t]["items_without_format_error"] <= e[t]["n"] for t in sets)
          or all(e[t]["right_of_these"] >= SHARE * e[t]["items_without_format_error"] for t in sets)):
        reading = "format"
    else:
        reading = "shared" if shared else "own_errors"
    print(json.dumps({"decision": {"reading": reading, "examples_mislead": b > c and mcnemar(b, c) < 0.05,
                                   "negatives_all_right": {"plain_only": b, "examples_only": c, "p": mcnemar(b, c)}},
                      "shared_wordings": [[t, total[t], {m: wrong[m][t] for m in wrong}] for t in shared],
                      "overlap": dict(sorted(overlap.items())), "same_wrong_facts": dict(same), "readers": out}, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
