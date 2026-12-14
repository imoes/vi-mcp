"""POST HOC (29.11.2026, written after all kit 37 scores existed; not pre-registered): "model reads, solver derives" on kit 37.
For every answer, the fact atoms of the model's own Facts block (text before "Statements:", the kit 37 scorer's atoms_of) are solved
by the seed (philosophy_train.verdict); the derived verdict is spoken (philosophy_train.speak) and scored with the kit 37 world_exact
rule against the item's gold. Compared, per item, with the model's own verdict (world_exact of its answer). An atom list the solver
rejects counts as wrong ("solver_error").
usage: reader_solver_k37.py SEED_PKG.py EVAL_KIT37.jsonl NAME=ANSWERS.jsonl [...]   -> JSON on stdout"""
import json
import re
import sys
from math import comb
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "research/philosophy/kit37"))
sys.path.insert(0, str(HERE.parent / "research/philosophy/kit36"))
import score_k37 as S  # noqa: E402
from clingo_object import philosophy_train as PT  # noqa: E402


def facts_from(text):
    out = []
    for atom, n in S.atoms_of(text).items():
        m = re.match(r"^(\w+)\((.*)\)$", atom)
        out += [tuple([m.group(1)] + m.group(2).split(","))] * n
    return out


def sign_p(b, c):
    n, k = b + c, min(b, c)
    return min(1.0, 2 * sum(comb(n, j) for j in range(k + 1)) / 2 ** n) if n else 1.0


def main():
    pkg, items = S.K36.load_pkg(sys.argv[1]), S.load(sys.argv[2])
    res = {"note": "post hoc, not pre-registered; two-sided exact sign test on discordant items, descriptive"}
    for name, path in (a.split("=", 1) for a in sys.argv[3:]):
        ans = {r["id"]: r for r in S.load(path)}
        per = {}
        for x in items:
            a = ans.get(x["id"], {})
            t = a.get("tuned", "")
            gold = x["meta"]["gold"]
            model = a.get("tuned_finish") == "stop" and S.world_exact(pkg, gold, t)
            try:
                rs = S.world_exact(pkg, gold, PT.speak(pkg, PT.verdict(pkg, list(dict.fromkeys(facts_from(t))))))
                err = False
            except Exception:  # noqa: BLE001
                rs, err = False, True
            sub = x["meta"]["subset"]
            c = per.setdefault(sub, {"n": 0, "model": 0, "reader_solver": 0, "rs_only": 0, "model_only": 0, "solver_error": 0})
            c["n"] += 1; c["model"] += model; c["reader_solver"] += rs; c["solver_error"] += err
            c["rs_only"] += rs and not model; c["model_only"] += model and not rs
        for c in per.values():
            c["p_two_sided"] = round(sign_p(c["rs_only"], c["model_only"]), 6)
        res[name] = dict(sorted(per.items()))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
