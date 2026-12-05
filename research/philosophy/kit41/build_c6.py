"""kit41 C6 builder (PREREG_kit41_c6, DRAFT): kit35 plus counterfactual-block rows in stage B (FRODO 2402.13950 §3.2).

usage: build_c6.py CLINGO_OBJECT_V066_ROOT KIT35_DIR OUT_KIT_DIR   -> summary JSON on stdout

For a seeded half of kit35 stage B's kollektiv judge rows (random.Random(4106), one counterfactual row per chosen row):
  - the world's facts get ONE atom changed, by the C4 rule (first kind in this order with a candidate that changes the seed
    solver's verdict and keeps its subject set, never onto an atom the world already has): flip a line's polarity, flip a source's,
    drop closed, drop verified, drop author, swap an author's instance; within the kind random.Random(4106 + row index);
  - the row keeps its system text and its user prompt (the situation still states the ORIGINAL facts);
  - the assistant content is the full kollektiv 1.2.0 judge answer for the CHANGED facts, written by recovered_1_2_0/trace120
    (accepted: 1,726/1,726 kit35 judge rows byte for byte, vi-mcp-sr 5695d0ee), with the row's own Facts block reading where the
    changed atom sits on the line that held the original one (a dropped atom leaves its other atoms, or "unknown");
  - `masked_prefix` = that answer up to the end of its "Statements:" line: the changed block is conditioned on, never trained;
    the target is everything after it (Count … verdict), i.e. the solver's answer ON THE CHANGED BLOCK.
Amendment 1 (PREREG_kit41_c6_AMENDMENT1, 03.12.2026): a changed answer that trace120's own checks refuse is skipped, counted and
named in the summary (`refused_by_trace120`) instead of stopping the build; a failure to reproduce the ORIGINAL row still stops it.
Stage A (train.jsonl) and every original stage-B row stay byte-identical. The kit's training_runtime.py must be the reviewed version
with masked_prefix support (its sha is pinned in the prereg); this builder only writes data and the manifest."""
import json
import random
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, sys.argv[1])
sys.path.insert(1, str(HERE.parent / "recovered_1_2_0"))
from clingo_object import philosophy as ph, philosophy_train as pt  # noqa: E402
from clingo_object import philosophy_kollektiv as pk  # noqa: E402
import trace120  # noqa: E402

SEED = 4106
FLIP = {"pos": "neg", "neg": "pos"}
ORDER = ("flip:line", "flip:source", "drop:closed", "drop:verified", "drop:author", "swap:author")
FACT = re.compile(r"^(\w+)\((.*)\)$")


def tuples(facts_text):
    out = []
    for line in facts_text.splitlines():
        m = FACT.match(line.strip())
        if m:
            out.append(tuple([m.group(1)] + [a.strip() for a in m.group(2).split(",")]))
    return list(dict.fromkeys(out))


def text_of(t):
    return f"{t[0]}({', '.join(t[1:])})"


def candidates(facts):
    for i, f in enumerate(facts):
        if f[0] in ("line", "source") and f[2] in FLIP:
            g = (f[0], f[1], FLIP[f[2]]) + tuple(f[3:])
            if g not in facts:
                yield f"flip:{f[0]}", i, g
        if f[0] in ("closed", "verified", "author"):
            yield f"drop:{f[0]}", i, None
        if f[0] == "author":
            for inst in "vwxyz":
                g = (f[0], f[1], inst)
                if inst != f[2] and g not in facts:
                    yield "swap:author", i, g


def mutate(pkg, facts, rnd):
    base = pt.parse_verdict(pkg, pt.speak(pkg, pt.verdict(pkg, facts)))
    subj = sorted(pt.verdict(pkg, facts).get("subjects", []))
    for kind in ORDER:
        cands = []
        for k, i, new in candidates(facts):
            if k != kind:
                continue
            mut = facts[:i] + ([new] if new else []) + facts[i + 1:]
            v = pt.verdict(pkg, mut)
            if pt.parse_verdict(pkg, pt.speak(pkg, v)) != base and sorted(v.get("subjects", [])) == subj:
                cands.append((i, new, mut))
        if cands:
            i, new, mut = rnd.choice(cands)
            return kind, facts[i], new, mut
    return None


def changed_reading(reading, before, after):
    """the row's own Facts block with `before` replaced by `after` (or dropped) on the first line that holds it"""
    out, done = [], False
    for line in reading.split("\n"):
        m = re.match(r"^\[(\d+)\] (.*)$", line)
        if m and not done:
            atoms = [a.strip() for a in m.group(2).split(";")]
            norm = [a.replace(" ", "") for a in atoms]
            key = text_of(before).replace(" ", "")
            if key in norm:
                k = norm.index(key)
                atoms = atoms[:k] + ([text_of(after)] if after else []) + atoms[k + 1:]
                line = f"[{m.group(1)}] " + ("; ".join(atoms) if atoms else "unknown")
                done = True
        out.append(line)
    assert done, (reading[:200], before)
    return "\n".join(out)


def main():
    pkg, src, out = pk.PACKAGE, Path(sys.argv[2]), Path(sys.argv[3])
    answer = trace120.build(ph, pt)
    rows = [json.loads(l) for l in open(src / "split/logic.train.jsonl", encoding="utf-8")]
    judge = [k for k, r in enumerate(rows) if (r.get("meta") or {}).get("task") == "judge"
             and r["messages"][0]["content"].startswith("You are a member of an AI collective")]
    chosen = sorted(random.Random(SEED).sample(judge, len(judge) // 2))
    cf, kinds, refused = [], {}, {}
    for k in chosen:
        r = rows[k]
        facts = tuples(r["meta"]["facts"])
        got = mutate(pkg, facts, random.Random(SEED + k))
        if got is None:
            kinds["no candidate"] = kinds.get("no candidate", 0) + 1
            continue
        kind, before, after, mut = got
        want = r["messages"][-1]["content"]
        reading = "Facts:\n" if want.startswith("Facts:\n\n\n") else want.split("\n\n", 1)[0]
        assert answer(pkg, r["meta"]["facts"], reading, facts) == want   # the original row is reproduced first
        new_reading = changed_reading(reading, before, after)
        mut_text = "\n".join(text_of(t) for t in mut)
        # PREREG_kit41_c6 amendment 1: a changed answer that trace120's own solver checks refuse is skipped, counted and named
        # (the frozen build stopped here on 6 drop:author rows); selection, seeds, ORDER and "first match wins" are unchanged
        try:
            content = answer(pkg, mut_text, new_reading, mut)
        except AssertionError:
            refused.setdefault(kind, []).append(k)
            continue
        kinds[kind] = kinds.get(kind, 0) + 1
        head = content[:content.index("\n", content.index("\n\nStatements:") + 2)]
        msgs = [dict(m) for m in r["messages"][:-1]] + [{"role": "assistant", "content": content, "masked_prefix": head}]
        cf.append({"messages": msgs, "meta": {"task": "judge_counterfactual", "facts": r["meta"]["facts"], "facts_forced": mut_text,
                                              "gold": pt.verdict(pkg, mut), "mutation": {"kind": kind, "before": text_of(before),
                                                                                       "after": text_of(after) if after else None},
                                              "source_row": k}})
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(src, out, ignore=shutil.ignore_patterns("out", "out_*", "__pycache__"))
    with open(out / "split/logic.train.jsonl", "a", encoding="utf-8", newline="\n") as f:
        for c in cf:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    print(json.dumps({"stage_b_rows_before": len(rows), "kollektiv_judge_rows": len(judge), "chosen": len(chosen),
                      "counterfactual_rows": len(cf), "mutation_kinds": dict(sorted(kinds.items())),
                      "refused_by_trace120": {kd: sorted(v) for kd, v in sorted(refused.items())},
                      "stage_b_rows_after": len(rows) + len(cf)}, indent=1))


if __name__ == "__main__":
    main()
