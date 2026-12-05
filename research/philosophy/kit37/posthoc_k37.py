"""POST HOC analysis of the kit37 answers (written 28.11.2026 after the frozen scoring; not part of PREREG_kit37, no decision).

usage: posthoc_k37.py SEED_PKG.py EVAL_KIT37.jsonl NAME=ANSWERS.jsonl [...]

Per run:
  1. world_exact x facts_exact per subset: how often the verdict is right although the Facts block is wrong, and the reverse.
  2. R: of the items with the reduced facts read exactly but the verdict wrong, how many give the CONTROL world's verdict
     (scored against C's gold) -- the removed fact still acts.
  3. invented atoms by kind: statement swapped (same predicate and other arguments as a gold atom, other statement),
     instance swapped (same, other instance), malformed (arity differs from every gold atom of that predicate), other."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import score_k37 as S  # noqa: E402


def split_atom(a):
    m = re.match(r"(\w+)\((.*)\)$", a)
    return m.group(1), m.group(2).split(",")


def kind_of(atom, gold):
    p, args = split_atom(atom)
    same = [split_atom(g)[1] for g in gold if split_atom(g)[0] == p]
    if not same:
        return "other predicate"
    if all(len(g) != len(args) for g in same):
        return "malformed (arity)"
    for g in same:
        if len(g) != len(args):
            continue
        diff = [k for k in range(len(args)) if g[k] != args[k]]
        if len(diff) == 1:
            k = diff[0]
            if re.fullmatch(r"s\d+", g[k]):
                return "statement swapped"
            if p in ("author", "line") and k == len(args) - 1:
                return "instance swapped"
            return "one other argument"
    return "other"


def main():
    pkg, items = S.K36.load_pkg(sys.argv[1]), S.load(sys.argv[2])
    by = {(x["meta"]["subset"], x["meta"]["world"]): x for x in items}
    worlds = sorted({x["meta"]["world"] for x in items})
    out = {}
    for name, path in (a.split("=", 1) for a in sys.argv[3:]):
        ans = {r["id"]: r for r in S.load(path)}
        r = {"world_x_facts": {}, "invented_kinds": {}}
        for sub in ("C", "B1", "B2", "B3", "B4", "B5", "B6", "R"):
            tab, kinds = Counter(), Counter()
            for w in worlds:
                x = by[sub, w]
                t = ans.get(x["id"], {}).get("tuned", "")
                ok = bool(t) and ans[x["id"]].get("tuned_finish") != "budget" and S.world_exact(pkg, x["meta"]["gold"], t)
                said, gold = S.atoms_of(t), S.gold_atoms(x["meta"]["facts"])
                tab[f"world {'ok' if ok else 'wrong'} / facts {'ok' if said == gold else 'wrong'}"] += 1
                for a in (said - gold).elements():
                    kinds[kind_of(a, list(gold))] += 1
            r["world_x_facts"][sub] = dict(sorted(tab.items()))
            r["invented_kinds"][sub] = dict(kinds.most_common())
        ghost, wrong, right = [], [], []
        for w in worlds:
            x, c = by["R", w], by["C", w]
            t = ans.get(x["id"], {}).get("tuned", "")
            rem = x["meta"]["render"]["removed"].split("(")[0]
            if S.atoms_of(t) == S.gold_atoms(x["meta"]["facts"]) and not S.world_exact(pkg, x["meta"]["gold"], t):
                wrong.append(rem)
                if S.world_exact(pkg, c["meta"]["gold"], t):
                    ghost.append(rem)
            elif S.world_exact(pkg, x["meta"]["gold"], t):
                right.append(rem)
        r["R_facts_ok_verdict_wrong"] = len(wrong)
        r["R_of_these_give_control_verdict"] = len(ghost)
        r["R_removed_predicate_verdict_right"] = dict(Counter(right).most_common())
        r["R_removed_predicate_facts_ok_verdict_wrong"] = dict(Counter(wrong).most_common())
        r["R_removed_predicate_control_verdict"] = dict(Counter(ghost).most_common())
        out[name] = r
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
