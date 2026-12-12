"""kit41 C11, for the prereg draft only (post hoc, descriptive, decides nothing): the error budget of the stored C8 reader answers.
V and T only; N is never read here.

usage: error_budget_c11.py EVAL_V.jsonl EVAL_T.jsonl NAME=READER_V.jsonl,READER_T.jsonl [...]      -> JSON on stdout, no timings

An item is right when every sentence's line equals its gold and no atom stands on a line without a sentence (posthoc_k40). This is
checked against facts_exact (score_k37) and both counts are printed. Each wrong sentence belongs to exactly one class, its gold fact:
neg (line/source neg), pos (line/source pos), or the predicate's name; "stray" = atoms on no sentence's line; "duplicate" = the right atom and nothing
else, but written more than once (the solver reads a set, so it changes no verdict, and code can remove the copies).
Per adapter and set:
  wrong_sentences      per class;
  items_with           items with at least one error of the class;
  blocked_only_by      wrong items whose errors all lie in that one class;
  repaired             right items if every error of the named classes were right and nothing else changed: each class alone, and
                       cumulatively in one fixed order for all adapters and sets (the pooled greedy order, largest gain first);
  all_but              right items if every class except the named one were repaired;
  pos_neg_at_q         expected right items if each line/source sentence of either polarity were read right with probability q,
                       independently, and the other classes were (a) as observed, (b) as observed with duplicates removed,
                       (c) all right.
Pooled: the greedy order, wrong sentences per class and kind of error (posthoc_k40.classify), the atoms written there, and per template for every class
except neg."""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "c8" / "posthoc"))
import diag_c8_wordings as W  # noqa: E402

P, S = W.P, W.S
QS = (0.94, 0.96, 0.97, 0.98, 0.99, 1.0)


def cls(atom):
    pp = W.pred_pol(atom)
    return pp.split(":")[1] if ":" in pp else pp


def main():
    sets = {"V": S.load(sys.argv[1]), "T": S.load(sys.argv[2])}
    recs, kinds, per_tpl, n_tpl, extra, dup_of = {}, Counter(), Counter(), Counter(), Counter(), Counter()
    for arg in sys.argv[3:]:
        name, paths = arg.split("=", 1)
        for tag, path in zip("VT", paths.split(",")):
            ans, rows_out, exact = {r["id"]: r for r in S.load(path)}, [], 0
            for x in sets[tag]:
                text = (ans.get(x["id"]) or {}).get("tuned", "")
                exact += S.atoms_of(text) == S.gold_atoms(x["meta"]["facts"])
                rows, stray = P.sentence_rows(x, text)
                wrong, n = Counter(), Counter()
                for r in rows:
                    (g,) = r["gold"].elements()
                    c, kind = cls(g), P.classify(r)[0]
                    n[c] += 1
                    if c != "neg":
                        n_tpl[c + " | " + W.tpl(r["text"])] += 1
                    if kind != "correct":
                        if set(r["pred"]) == set(r["gold"]):  # the right atom, written more than once: code can remove the copies
                            dup_of[c] += 1
                            c = "duplicate"
                        wrong[c] += 1
                        kinds[f"{c}:{kind}"] += 1
                        for atom, k in (r["pred"] - r["gold"]).items():
                            extra[f"{c}:{kind} wrote {W.pred_pol(atom)}"] += k
                        if cls(g) != "neg":
                            per_tpl[cls(g) + " | " + W.tpl(r["text"])] += 1
                if stray:
                    wrong["stray"] += sum(stray.values())
                rows_out.append((wrong, n))
            recs[name, tag] = (rows_out, exact)
    classes = sorted({c for rs, _ in recs.values() for w, _ in rs for c in w})

    def right(rs, fixed):
        return sum(all(c in fixed for c in w) for w, _ in rs)

    order, fixed = [], set()
    while len(order) < len(classes):
        gain = {c: sum(right(rs, fixed | {c}) for rs, _ in recs.values()) for c in classes if c not in fixed}
        best = max(sorted(gain), key=gain.get)
        order.append(best)
        fixed.add(best)
    out = {}
    for (name, tag), (rs, exact) in recs.items():
        cum, seq = [], set()
        for c in order:
            seq = seq | {c}
            cum.append(["+" + c, right(rs, seq)])
        at_q = {}
        for q in QS:
            a = b = d = 0.0
            for w, n in rs:
                p = q ** (n["neg"] + n["pos"])
                a += p * all(c in ("neg", "pos") for c in w)
                b += p
                d += p * all(c in ("neg", "pos", "duplicate") for c in w)
            at_q[str(q)] = {"others_as_observed": round(a, 1), "as_observed_without_duplicates": round(d, 1),
                            "others_all_right": round(b, 1)}
        out.setdefault(name, {})[tag] = {
            "n": len(rs), "facts_exact": exact, "right_by_sentence": right(rs, set()),
            "wrong_sentences": {c: sum(w[c] for w, _ in rs) for c in classes},
            "items_with": {c: sum(w[c] > 0 for w, _ in rs) for c in classes},
            "blocked_only_by": {c: sum(set(w) == {c} for w, _ in rs) for c in classes},
            "repaired_alone": {c: right(rs, {c}) for c in classes},
            "repaired_neg_plus": {c: right(rs, {"neg", c}) for c in classes if c != "neg"},
            "repaired_cumulative": cum, "all_but": {c: right(rs, set(classes) - {c}) for c in classes}, "pos_neg_at_q": at_q}
    print(json.dumps({"order": order, "runs": out, "pooled_kinds": dict(sorted(kinds.items())), "duplicates_by_fact": dict(sorted(dup_of.items())), "pooled_wrong_atoms": dict(sorted(extra.items())),
                      "pooled_templates_not_neg": [[t, k, n_tpl[t]] for t, k in sorted(per_tpl.items(), key=lambda z: (-z[1], z[0]))]},
                     indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
