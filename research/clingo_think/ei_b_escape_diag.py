"""PREREG_CT_EI_B pre-check V3, diagnosis of the escapes (code only, CPU host). Rebuilds exactly ei_mutants.py's seeded mutants
(same rnd tag and kind order) for the given questions, keeps the rule_extra mutants that verify_informative(n = 40) accepts and that
differ from gold on the item facts or an audit2 set (the escapes), and reports for each:
- which audit2 part catches it (the 200 informative sets or the per-rule sensitivity sets);
- the first informative set index (drawn up to MAX_INF sets with tag "ct-ei:v2") on which it differs from gold, i.e. the n that
  verify_informative would need;
- the copied rule and its new head, for the reading.
usage: ei_b_escape_diag.py QUESTIONS.jsonl OUT.json [--procs 2]"""
import argparse
import json
import random
import re
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

MAX_INF, MAX_TRIES = 400, 4000


def work(it):
    import ei_mutants as M  # noqa: PLC0415
    import ei_verifier as V  # noqa: PLC0415
    rnd = random.Random(f"ct-ei:mutant:{it['id']}")
    item_q = sorted(set(re.findall(r"\b(q\d+)\(", it["facts_prog"])))
    for kind in M.KINDS:  # replay the kinds in order so rnd is in the same state as in ei_mutants.work
        m = M.mutate(it["G"], kind, rnd, item_q)
        if kind == "rule_extra":
            break
    if m is None:
        return None
    inf40 = V.informative_sets(it, 40)
    if not V.verify_informative(it, m, sets_cache=inf40)["accept"]:
        return None
    inf = V.informative_sets(it, V.AUDIT2_SETS, "ct-ei:audit2", V.AUDIT2_TRIES)
    sens, _ = V.sensitivity_sets(it)
    by_inf = not V._decide(it, m, inf, "x", 60, item_first=False)["accept"]
    by_sens = bool(sens) and not V._decide(it, m, [sens[i] for i in sorted(sens)], "x", 60, item_first=False)["accept"]
    if not (by_inf or by_sens):
        return None  # accepted and no difference found: not an escape
    first = None
    big = V.informative_sets(it, MAX_INF, "ct-ei:v2", MAX_TRIES)
    for k, f in enumerate(big):
        if not V._decide(it, m, [f], "x", 30, item_first=False)["accept"]:
            first = k + 1
            break
    extra = [ln for ln in m.splitlines() if ln.strip() and ln not in it["G"].splitlines()]
    return {"id": it["id"], "depth": it["depth"], "caught_by_audit2_informative": by_inf, "caught_by_sensitivity": by_sens,
            "first_differing_informative_set": first, "informative_sets_drawn": len(big), "added_rule": extra}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("questions"); ap.add_argument("out"); ap.add_argument("--procs", type=int, default=2)
    a = ap.parse_args()
    items = [json.loads(x) for x in open(a.questions, encoding="utf-8")]
    with ProcessPoolExecutor(a.procs, mp_context=get_context("forkserver")) as ex:
        esc = [r for r in ex.map(work, items, chunksize=20) if r]
    out = {"escapes": len(esc), "rows": esc}
    Path(a.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
