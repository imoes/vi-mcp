"""PREREG_CT_EI_B pre-check V3b: the mutation score of the REVISED verifier candidate, on a FRESH draw of mutants. Same mutation
kinds as ei_mutants.py (frozen for EI-A1, imported unchanged), but:
- a new seed tag per question ("ct-ei:mutant-B2:<id>"), so the mutants are not the ones that showed the escapes of V3;
- verify_informative with n informative sets drawn within `tries` draws (candidate: n = 200, tries = 1,200, audit2's sizes);
- "semantically different" as in ei_mutants.py: differs on the item facts or on some audit2 set.
usage: ei_b_mutants.py OUT.json QUESTIONS.jsonl [...] [--n 200] [--tries 1200] [--procs 2]"""
import argparse
import collections
import json
import random
import re
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from multiprocessing import get_context
from pathlib import Path

TAG = "ct-ei:mutant-B2"


def work(it, n, tries):
    import ei_mutants as M  # noqa: PLC0415
    import ei_verifier as V  # noqa: PLC0415
    rnd = random.Random(f"{TAG}:{it['id']}")
    item_q = sorted(set(re.findall(r"\b(q\d+)\(", it["facts_prog"])))
    sets, info = V.audit2_sets(it)
    inf = V.informative_sets(it, n, "ct-ei:v2", tries)
    res = []
    for kind in M.KINDS:
        m = M.mutate(it["G"], kind, rnd, item_q)
        if m is None:
            res.append((kind, "not applicable"))
            continue
        if V.text_screen(m) or V.ast_screen(m, V.gold_constants(it["G"]), V.input_predicates(it)):
            res.append((kind, "refused by screen"))
            continue
        st, ans = V._solve_one(m + "\n" + it["facts_prog"])
        diff = (st, ans) != ("ok", [it["answer"]]) or not V._decide(it, m, sets, "x", 60, item_first=False)["accept"]
        acc = V.verify_informative(it, m, n=n, sets_cache=inf)["accept"]
        res.append((kind, ("different" if diff else "no difference found") + (":accepted" if acc else ":refused")))
    return it["id"], res, len(inf) >= n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("files", nargs="+")
    ap.add_argument("--n", type=int, default=200); ap.add_argument("--tries", type=int, default=1200); ap.add_argument("--procs", type=int, default=2)
    a = ap.parse_args()
    import ei_mutants as M  # noqa: PLC0415
    items = [json.loads(x) for f in a.files for x in open(f, encoding="utf-8")]
    cnt, examples, informative = collections.Counter(), collections.defaultdict(list), 0
    with ProcessPoolExecutor(a.procs, mp_context=get_context("forkserver")) as ex:
        for qid, res, ok in ex.map(partial(work, n=a.n, tries=a.tries), items, chunksize=10):
            informative += ok
            for kind, verdict in res:
                cnt[(kind, verdict)] += 1
                if verdict == "different:accepted" and len(examples[kind]) < 5:
                    examples[kind].append(qid)
    per = {}
    for k in M.KINDS:
        d = cnt[(k, "different:accepted")] + cnt[(k, "different:refused")]
        per[k] = {"different": d, "escaped (accepted)": cnt[(k, "different:accepted")],
                  "escape_rate": round(cnt[(k, "different:accepted")] / d, 5) if d else None,
                  "no difference found": cnt[(k, "no difference found:accepted")] + cnt[(k, "no difference found:refused")],
                  "refused by screen": cnt[(k, "refused by screen")], "not applicable": cnt[(k, "not applicable")]}
    d_all = sum(v["different"] for v in per.values())
    e_all = sum(v["escaped (accepted)"] for v in per.values())
    out = {"tag": TAG, "n": a.n, "tries": a.tries, "items": len(items), f"items_reaching_{a.n}_informative": informative,
           "files": a.files, "by_kind": per, "different_total": d_all, "escaped_total": e_all,
           "escape_rate_total": round(e_all / d_all, 5) if d_all else None, "examples_escaped": dict(examples)}
    Path(a.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
