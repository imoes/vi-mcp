"""Z1 span chooser, POST HOC (after the frozen count, decides nothing): F (the free span reader) against the system, and how
often T and the controls keep a.
  - per seed: F right, system right, both, F only, system only; F right among the system's misses
  - F on truncated inputs (input at the 512-token cap) vs the others
  - T per seed: questions with candidates where the chosen text equals a after normalisation (kept); same for R, U, L
  - the inputs F read: gate_rows ids equal the items' ids, and each row's context is the items' two paragraphs (by gate_cands)
usage: span_post.py GATE_CANDS.json LOGITS_DIR ANSWERS.json DEV.json IDS_DEV.json ALIASES.json ITEMS_GATE.json GATE_ROWS.jsonl OUT.json"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from audit_draw import em, golds_for, normalize_answer  # noqa: E402
from span_data import MAX_LEN, context  # noqa: E402
import span_score as S  # noqa: E402


def main(cands_p, logits_dir, answers_p, dev_p, ids_dev_p, aliases_p, items_p, rows_p, out_p):
    C = json.load(open(cands_p))
    ids = sorted(C)
    dev = {x["_id"]: x for x in json.load(open(dev_p))}
    ids_dev = {x["_id"]: x for x in json.load(open(ids_dev_p))}
    al = {}
    for line in open(aliases_p):
        r = json.loads(line); al[r["Q_id"]] = set(r["aliases"] + r["demonyms"])
    golds = golds_for(ids, dev, ids_dev, al)
    sys_right = {i: em(C[i]["a"], golds[i]) for i in ids}
    items = {x["id"]: x for x in json.load(open(items_p))}
    rows = {x["id"]: x for x in map(json.loads, open(rows_p))}
    trunc = {i for i in ids if len(rows[i]["input_ids"]) >= MAX_LEN}
    rep = {"inputs": {"ids_equal": set(items) == set(C) == set(rows),
                      "context_is_the_two_item_paragraphs": all(C[i]["context"] == context(items[i]["paras"]) for i in ids),
                      "paragraphs_per_item": sorted({len(items[i]["paras"]) for i in ids}), "truncated_inputs": len(trunc)},
           "system_right": sum(sys_right.values())}
    for s in ("T1", "T2", "T3"):
        L = {x["id"]: x for x in map(json.loads, open(Path(logits_dir) / s / "gate_logits.jsonl"))}
        fa = {i: S.free_span(C[i], L[i]["start"], L[i]["end"]) for i in ids}
        fr = {i: em(fa[i], golds[i]) for i in ids}
        t = {i: S.pick_scored(C[i]["cands"], L[i]["start"], L[i]["end"]) for i in ids if C[i]["a"] and C[i]["cands"]}
        rep[s] = {"F_right": sum(fr.values()), "both": sum(fr[i] and sys_right[i] for i in ids),
                  "F_only": sum(fr[i] and not sys_right[i] for i in ids), "system_only": sum(sys_right[i] and not fr[i] for i in ids),
                  "F_right_on_system_misses": sum(fr[i] for i in ids if not sys_right[i]), "system_misses": sum(not sys_right[i] for i in ids),
                  "F_right_truncated": sum(fr[i] for i in trunc), "F_right_not_truncated": sum(fr[i] for i in ids if i not in trunc),
                  "F_empty": sum(not fa[i] for i in ids),
                  "T_kept_a": sum(normalize_answer(t[i]) == normalize_answer(C[i]["a"]) for i in t), "T_with_candidates": len(t),
                  "by_type": {ty: {"n": sum(dev[i]["type"] == ty for i in ids),
                                   "system": sum(sys_right[i] for i in ids if dev[i]["type"] == ty),
                                   "F": sum(fr[i] for i in ids if dev[i]["type"] == ty)}
                              for ty in sorted({dev[i]["type"] for i in ids})},
                  "gold_yes_no": {"n": sum(dev[i]["answer"].lower() in ("yes", "no") for i in ids),
                                  "system": sum(sys_right[i] for i in ids if dev[i]["answer"].lower() in ("yes", "no")),
                                  "F": sum(fr[i] for i in ids if dev[i]["answer"].lower() in ("yes", "no"))}}
    for arm, pick in (("R", lambda i: S.pick_random(i, C[i]["cands"])), ("L", lambda i: S.pick_longest(C[i]["cands"]))):
        w = [i for i in ids if C[i]["a"] and C[i]["cands"]]
        rep[arm] = {"kept_a": sum(normalize_answer(pick(i)) == normalize_answer(C[i]["a"]) for i in w), "with_candidates": len(w),
                    "distinct_texts_mean": round(sum(len(S.distinct(C[i]["cands"])) for i in w) / len(w), 2)}
    json.dump(rep, open(out_p, "w"), indent=1, sort_keys=True)
    print(json.dumps(rep, sort_keys=True))


if __name__ == "__main__":
    if len(sys.argv) != 10:
        print(__doc__)
        sys.exit(2)
    main(*sys.argv[1:])
