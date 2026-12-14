"""kit41 C9 builder (PREREG_kit41_c9): absent vs changed slot on worlds C4 did not use — forced Facts blocks with an author atom
dropped, a closed atom dropped, or an author swapped (RESEARCH_kit40_c4 §C9).

usage: build_c9.py SEED_PKG EVAL_KIT40.jsonl EVAL_C4.jsonl OUT_EVAL_C9.jsonl   -> summary JSON on stdout

Worlds: kit40 worlds NOT used by C4 (the worlds of EVAL_C4.jsonl) whose facts hold at least one closed(S) atom. Per H family
(F1-F4) the eligible worlds, sorted by id, are put in the order random.Random(4109).sample(eligible, len(eligible)); the first 10
in that order that have a candidate of all three kinds are taken. Every skipped world is named with the kinds it lacks; a family
with fewer than 10 usable worlds keeps fewer (named), and no other family fills its place.
A candidate of a kind is a mutation, by build_c4's candidate rule (amendment 1 included), that changes the seed solver's parsed
verdict AND keeps its subject set:
  drop:author  remove one author(S, I) atom
  drop:closed  remove one closed(S) atom
  swap:author  replace the instance of one author(S, I) atom by another of v..z the world does not already have
Within a kind: random.Random(f"c9:{world}:{kind}").choice over the candidates in fact order.
Per world 4 items, all on the L prompt (the kit40 L item's messages unchanged), each with `force_prefix` = build_c4.block (the
item's own sentence numbering, "[i] unknown" for a line that loses its only atom, the Statements line = the world's subjects):
  gold (the world's own block), drop:author, drop:closed, swap:author.
meta.gold_forced = the solver's verdict on the forced block (answers and duties, the world's subjects). For drop:author the meta also
says whether the authorless statement has line atoms in the block (`authorless_has_lines`, descriptive split, RESEARCH_kit40_c4).
Self-checks (assert): the solver's verdict on the world's own facts equals meta.gold for every used world; every mutation changes the
parsed verdict and keeps the subject set; every mut block differs from the gold block in exactly the stated atom."""
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "kit40" / "c4"))
import build_c4 as B4  # noqa: E402

K, PT, S = B4.K, B4.PT, B4.S
SEED = 4109
KINDS = ("drop:author", "drop:closed", "swap:author")
PER_FAMILY = 10
ATOM = re.compile(r"\b(author|line|closed|peer_offers|foreign|unreviewed|source|verified)\(([^()]*)\)")


def atoms(block):
    return Counter(f"{m.group(1)}({re.sub(r'[ ]', '', m.group(2))})" for m in ATOM.finditer(block.split("Statements:")[0]))


def kind_candidates(pkg, facts, base, subj, kind):
    out = []
    for k, i, new in B4.candidates(facts):
        if k != kind:
            continue
        mut = facts[:i] + ([new] if new else []) + facts[i + 1:]
        v = PT.verdict(pkg, mut)
        if B4.said(pkg, mut) != base and (subj is None or sorted(v.get("subjects", [])) == subj):
            out.append((i, new, mut))
    return out


def main():
    pkg, items = S.K36.load_pkg(sys.argv[1]), S.load(sys.argv[2])
    used_c4 = {json.loads(l)["meta"]["world"] for l in open(sys.argv[3], encoding="utf-8")}
    by_world = {}
    for x in items:
        by_world.setdefault(x["meta"]["world"], {})[x["meta"]["subset"]] = x
    out, skipped, taken, kinds_split = [], [], {}, Counter()
    for fam in ("F1", "F2", "F3", "F4"):
        eligible = sorted((w for w, d in by_world.items() if d["H"]["meta"]["family"] == fam and w not in used_c4
                           and any(f[0] == "closed" for f in K.facts_from(d["L"]["meta"]["facts"]))), key=str)
        order = random.Random(SEED).sample(eligible, len(eligible))
        taken[fam] = []
        for w in order:
            if len(taken[fam]) == PER_FAMILY:
                break
            L = by_world[w]["L"]
            facts = list(dict.fromkeys(K.facts_from(L["meta"]["facts"])))
            base, g = B4.said(pkg, facts), L["meta"]["gold"]
            assert base["answers"] == g["answers"] and base["duties"] == g["duties"], ("gold mismatch", w)
            v0 = PT.verdict(pkg, facts)
            subj = sorted(v0["subjects"]) if "subjects" in v0 else None
            cands = {k: kind_candidates(pkg, facts, base, subj, k) for k in KINDS}
            missing = [k for k in KINDS if not cands[k]]
            if missing:
                skipped.append({"world": w, "family": fam, "lacks": missing})
                continue
            taken[fam].append(w)
            gold_block = B4.block(L, None, None)
            out.append({"id": f"kit41c9:L:gold:{w}", "set": "kit41c9_L_gold", "messages": L["messages"], "force_prefix": gold_block,
                        "meta": {"world": w, "family": fam, "rendering": "L", "arm": "gold", "kind": "gold", "orig_id": L["id"],
                                 "gold": g, "gold_forced": g, "mutation": None}})
            for kind in KINDS:
                i, new, mut = random.Random(f"c9:{w}:{kind}").choice(cands[kind])
                before, after = B4.text_of(facts[i]).replace(" ", ""), None if new is None else B4.text_of(new)
                blk = B4.block(L, before, after)
                rem, add = atoms(gold_block) - atoms(blk), atoms(blk) - atoms(gold_block)
                assert rem == Counter([before]) and add == (Counter([after.replace(" ", "")]) if after else Counter()), (w, kind)
                mg = B4.said(pkg, mut)
                meta = {"world": w, "family": fam, "rendering": "L", "arm": "mut", "kind": kind, "orig_id": L["id"], "gold": g,
                        "gold_forced": {"subjects": g["subjects"], "answers": mg["answers"], "duties": mg["duties"]},
                        "mutation": {"kind": kind, "before": before, "after": after}}
                if kind == "drop:author":
                    s = facts[i][1]
                    meta["authorless_has_lines"] = any(f[0] == "line" and f[1] == s for f in mut)
                    kinds_split["drop:author " + ("lines" if meta["authorless_has_lines"] else "no lines")] += 1
                out.append({"id": f"kit41c9:L:{kind}:{w}", "set": f"kit41c9_L_{kind.replace(':', '_')}", "messages": L["messages"],
                            "force_prefix": blk, "meta": meta})
    with open(sys.argv[4], "w", encoding="utf-8", newline="\n") as f:
        for o in out:
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
    print(json.dumps({"c4_worlds_excluded": len(used_c4), "worlds": sum(len(v) for v in taken.values()), "items": len(out),
                      "worlds_by_family": {f: len(v) for f, v in taken.items()}, "taken": taken, "skipped": skipped,
                      "drop_author_split": dict(sorted(kinds_split.items()))}, indent=1))


if __name__ == "__main__":
    main()
