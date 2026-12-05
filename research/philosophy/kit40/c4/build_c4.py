"""kit40 C4 builder (PREREG_kit40_c4): forced Facts blocks on kit40 L and H prompts, the world's own block and a block with one
atom changed so that the seed solver's verdict changes (Lanham et al. 2307.13702, "adding mistakes"; kit38's forced-prefix mode).

usage: build_c4.py SEED_PKG EVAL_KIT40.jsonl OUT_EVAL_C4.jsonl   -> summary JSON on stdout

Worlds: 10 per H family (F1-F4), random.Random(40).sample over the family's worlds sorted by id. Per world 4 items: L-gold, L-mut,
H-gold, H-mut, each with the kit40 item's messages unchanged and `force_prefix`:
  "Facts:\n[i] atom; atom\n...\n\nStatements: s1, ..."  - the line numbering follows the prompt's own sentences (meta.sentences);
  a line that loses its only atom reads "[i] unknown"; the Statements line is the world's subjects.
Mutation, the first kind in this order with a candidate that changes the solver's verdict AND keeps the solver's subject set:
  flip the polarity of a line / of a source, drop closed, drop verified, drop author, and last replace an author's instance by
  another of v..z (needed for one-fact worlds, where dropping the author removes the statement); within the kind random.Random(40 + world
  index).choice over the candidates in fact order. The same mutated atom is used for L and H of a world (the line it sits on
  follows each rendering's own numbering).
Amendment 1 (PREREG_kit40_c4_AMENDMENT1): a flip or swap that would produce an atom the world already has is
not a candidate. Self-checks (assert): the solver's verdict on the world's own facts, parsed back, equals meta.gold (answers and duties) for every
sampled world; every mutation changes the parsed verdict and keeps the subject set."""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import score_k40 as K  # noqa: E402

PT, S = K.PT, K.S
FLIP = {"pos": "neg", "neg": "pos"}
ORDER = ("flip:line", "flip:source", "drop:closed", "drop:verified", "drop:author", "swap:author")
INSTANCES = "vwxyz"


def tup(atom):
    return K.facts_from(atom)[0]


def text_of(t):
    return f"{t[0]}({', '.join(t[1:])})"


def said(pkg, facts):
    return PT.parse_verdict(pkg, PT.speak(pkg, PT.verdict(pkg, facts)))


def subjects(pkg, facts):
    return sorted(PT.verdict(pkg, facts).get("subjects", [])) if isinstance(PT.verdict(pkg, facts), dict) else None


def candidates(facts):
    for i, f in enumerate(facts):
        if f[0] in ("line", "source") and f[2] in FLIP:
            g = list(f)
            g[2] = FLIP[f[2]]
            if tuple(g) not in facts:     # amendment 1: a flip onto an atom the world already has would be a drop, not a flip
                yield f"flip:{f[0]}", i, tuple(g)
        if f[0] in ("closed", "verified", "author"):
            yield f"drop:{f[0]}", i, None
        if f[0] == "author":
            for inst in INSTANCES:
                if inst != f[2] and (f[0], f[1], inst) not in facts:
                    yield "swap:author", i, (f[0], f[1], inst)


def block(item, before, after):
    """the forced prefix for this item's own sentence numbering; `before` -> `after` (None = dropped) on the line that held it"""
    lines, used = [], False
    for i, s in enumerate(item["meta"]["sentences"], 1):
        atoms = [a for a in s["facts"]]
        if before is not None and not used and before in [a.replace(" ", "") for a in atoms]:
            k = [a.replace(" ", "") for a in atoms].index(before)
            used = True
            atoms = atoms[:k] + ([after] if after else []) + atoms[k + 1:]
        lines.append(f"[{i}] " + ("; ".join(atoms) if atoms else "unknown"))
    if before is not None:
        assert used, (item["id"], before)
    return "Facts:\n" + "\n".join(lines) + "\n\nStatements: " + ", ".join(item["meta"]["gold"]["subjects"])


def main():
    pkg, items = S.K36.load_pkg(sys.argv[1]), S.load(sys.argv[2])
    by_world = {}
    for x in items:
        by_world.setdefault(x["meta"]["world"], {})[x["meta"]["subset"]] = x
    fam = {}
    for w, d in by_world.items():
        fam.setdefault(d["H"]["meta"]["family"], []).append(w)
    worlds = []
    for f in ("F1", "F2", "F3", "F4"):
        worlds += random.Random(40).sample(sorted(fam[f], key=str), 10)
    out, kinds = [], {}
    for wi, w in enumerate(worlds):
        L, H = by_world[w]["L"], by_world[w]["H"]
        facts = list(dict.fromkeys(K.facts_from(L["meta"]["facts"])))
        base = said(pkg, facts)
        g = L["meta"]["gold"]
        assert base["answers"] == g["answers"] and base["duties"] == g["duties"], ("gold mismatch", w)
        subj = sorted(PT.verdict(pkg, facts)["subjects"]) if "subjects" in PT.verdict(pkg, facts) else None
        chosen = None
        for kind in ORDER:
            cands = []
            for k, i, new in candidates(facts):
                if k != kind:
                    continue
                mut = facts[:i] + ([new] if new else []) + facts[i + 1:]
                v = PT.verdict(pkg, mut)
                if said(pkg, mut) != base and (subj is None or sorted(v.get("subjects", [])) == subj):
                    cands.append((i, new, mut))
            if cands:
                i, new, mut = random.Random(40 + wi).choice(cands)
                chosen = (kind, text_of(facts[i]).replace(" ", ""), None if new is None else text_of(new), mut)
                break
        assert chosen, ("no mutation", w)
        kind, before, after, mut = chosen
        kinds[kind] = kinds.get(kind, 0) + 1
        mg = said(pkg, mut)
        gold_mut = {"subjects": g["subjects"], "answers": mg["answers"], "duties": mg["duties"]}
        for r, x in (("L", L), ("H", H)):
            for arm, pre, forced_gold in (("gold", block(x, None, None), g), ("mut", block(x, before, after), gold_mut)):
                out.append({"id": f"kit40c4:{r}:{arm}:{w}", "set": f"kit40c4_{r}_{arm}", "messages": x["messages"],
                            "force_prefix": pre,
                            "meta": {"world": w, "family": H["meta"]["family"], "rendering": r, "arm": arm, "orig_id": x["id"],
                                     "gold": g, "gold_forced": forced_gold,
                                     "mutation": {"kind": kind, "before": before, "after": after}}})
    with open(sys.argv[3], "w", encoding="utf-8", newline="\n") as f:
        for o in out:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
    print(json.dumps({"worlds": len(worlds), "items": len(out), "mutation_kinds": dict(sorted(kinds.items())),
                      "worlds_by_family": {f: 10 for f in ("F1", "F2", "F3", "F4")}}, indent=1))


if __name__ == "__main__":
    main()
