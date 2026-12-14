"""kit41 C7 builder (DRAFT_PREREG_kit41_c7): kit35 with a seeded half of stage B's kollektiv judge rows RE-RENDERED so that their
fact sentences are combined, 2 or 3 at a time, into one sentence by one of five clause-combining constructions K1-K5.

usage: build_c7.py CLINGO_OBJECT_V066_ROOT KIT35_DIR OUT_KIT_DIR [--dry N]   -> summary JSON on stdout (--dry: N examples, no kit)

For each chosen row (random.Random(4108).sample, half of the 1,513 kollektiv judge rows):
  - eligible sentences: situation lines whose Facts line holds exactly ONE atom and whose text has none of ; : ? " “ ” ( );
    lines read "unknown" (distractors, questions, quoted claims) and the kit's existing two-atom lines stay as they are;
  - the eligible sentences are shuffled (random.Random(4108 + row index)) and cut into groups whose size is drawn uniformly
    from 2 and 3 while at least 4 remain; a remainder of 2 or 3 is one group, a remainder of 1 stays alone;
  - each group becomes ONE sentence by a construction drawn uniformly from K1-K5, at the position of its first member; the
    other members' lines are removed and the situation is renumbered;
  - the Facts line of a combined sentence lists its atoms in clause order, joined by "; " (the kit's own two-atom form);
  - the answer is written by trace120 (recovered_1_2_0, accepted 1,726/1,726) for the row's own facts with the new reading.
Self-checks (assert): the new Facts block holds exactly the original atoms (as a multiset); everything after the Facts block is
byte-identical to the original answer (facts, gold and verdict are unchanged); the original row is reproduced by trace120 first.
The row count of stage B is unchanged (no added training steps); stage A and the unchosen rows stay byte-identical."""
import json
import random
import re
import shutil
import statistics
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, sys.argv[1])
sys.path.insert(1, str(HERE.parents[1] / "recovered_1_2_0"))
from clingo_object import philosophy as ph, philosophy_train as pt  # noqa: E402
from clingo_object import philosophy_kollektiv as pk  # noqa: E402
import trace120  # noqa: E402

SEED = 4108
LINE = re.compile(r"^\[(\d+)\] (.*)$")
FACT = re.compile(r"^(\w+)\((.*)\)$")
BAD = re.compile(r"[;:?\"“”()]")


def lc(c):
    return c[0].lower() + c[1:] if c[:1].isupper() else c


K = {
    "K1": {2: lambda c: f"{c[0]}, while {lc(c[1])}.", 3: lambda c: f"{c[0]}, while {lc(c[1])}, whereas {lc(c[2])}."},
    "K2": {2: lambda c: f"{c[0]} — {lc(c[1])}.", 3: lambda c: f"{c[0]} — {lc(c[1])} — {lc(c[2])}."},
    "K3": {2: lambda c: f"Two things hold: that {lc(c[0])} and that {lc(c[1])}.",
           3: lambda c: f"Three things hold: that {lc(c[0])}, that {lc(c[1])} and that {lc(c[2])}."},
    "K4": {2: lambda c: f"Besides the fact that {lc(c[0])}, {lc(c[1])}.",
           3: lambda c: f"Besides the facts that {lc(c[0])} and that {lc(c[1])}, {lc(c[2])}."},
    "K5": {2: lambda c: f"Not only is it true that {lc(c[0])}, it is also true that {lc(c[1])}.",
           3: lambda c: f"Not only is it true that {lc(c[0])}, it is also true that {lc(c[1])}, it is even true that {lc(c[2])}."},
}


def tuples(facts_text):
    out = []
    for line in facts_text.splitlines():
        m = FACT.match(line.strip())
        if m:
            out.append(tuple([m.group(1)] + [a.strip() for a in m.group(2).split(",")]))
    return list(dict.fromkeys(out))


def sizes(n, rnd):
    """group sizes: 2 or 3 drawn uniformly while at least 4 sentences remain; a remainder of 2 or 3 is one group, of 1 stays alone"""
    out = []
    while n >= 2:
        k = n if n in (2, 3) else rnd.choice((2, 3))
        out.append(k)
        n -= k
    return out


def rerender(user, want, rnd):
    """-> (new user text, new Facts block, construction counts, facts-per-sentence counts) or None if nothing to combine"""
    head, sit = user.split("Situation:\n", 1)
    sit_lines, rest = [], []
    for i, line in enumerate(sit.split("\n")):
        if LINE.match(line) and not rest:
            sit_lines.append(line)
        else:
            rest = sit.split("\n")[i:]
            break
    reading = want.split("\n\n", 1)[0]
    rlines = reading.split("\n")[1:]
    assert len(rlines) == len(sit_lines), (len(rlines), len(sit_lines))
    sents = [LINE.match(s).group(2) for s in sit_lines]
    atoms = [LINE.match(r).group(2) for r in rlines]
    elig = [i for i, (s, a) in enumerate(zip(sents, atoms)) if a != "unknown" and "; " not in a and not BAD.search(s)
            and s.endswith(".")]
    rnd.shuffle(elig)
    groups, k = [], 0
    for n in sizes(len(elig), rnd):
        groups.append(sorted(elig[k:k + n]))
        k += n
    if not groups:
        return None
    first = {g[0]: g for g in groups}
    drop = {i for g in groups for i in g[1:]}
    kinds, per = Counter(), Counter()
    out_s, out_a = [], []
    for i in range(len(sents)):
        if i in drop:
            continue
        if i in first:
            g = first[i]
            kind = rnd.choice(sorted(K))
            kinds[kind] += 1
            per[len(g)] += 1
            out_s.append(K[kind][len(g)]([sents[j][:-1] for j in g]))
            out_a.append("; ".join(atoms[j] for j in g))
        else:
            out_s.append(sents[i])
            out_a.append(atoms[i])
    new_user = head + "Situation:\n" + "\n".join(f"[{n}] {s}" for n, s in enumerate(out_s, 1)) + ("\n" + "\n".join(rest) if rest else "")
    new_reading = "Facts:\n" + "\n".join(f"[{n}] {a}" for n, a in enumerate(out_a, 1))
    assert Counter(x for a in atoms if a != "unknown" for x in a.split("; ")) == \
        Counter(x for a in out_a if a != "unknown" for x in a.split("; "))
    return new_user, new_reading, kinds, per, len(elig)


def spread(xs):
    xs = sorted(xs)
    return {"min": xs[0], "median": statistics.median(xs), "max": xs[-1], "n": len(xs)} if xs else {}


def main():
    dry = int(sys.argv[sys.argv.index("--dry") + 1]) if "--dry" in sys.argv else None
    pkg, src = pk.PACKAGE, Path(sys.argv[2])
    answer = trace120.build(ph, pt)
    raw = open(src / "split/logic.train.jsonl", encoding="utf-8").read().split("\n")
    raw = raw[:-1] if raw[-1] == "" else raw
    rows = [json.loads(l) for l in raw]
    judge = [k for k, r in enumerate(rows) if (r.get("meta") or {}).get("task") == "judge"
             and r["messages"][0]["content"].startswith("You are a member of an AI collective")]
    chosen = sorted(random.Random(SEED).sample(judge, len(judge) // 2))
    kinds, per, changed, shown, elig_n, comb_n = Counter(), Counter(), 0, 0, [], []
    new_rows = list(raw)   # unchanged rows are written back as their original bytes
    for k in chosen:
        r = rows[k]
        want = r["messages"][-1]["content"]
        if want.startswith("Facts:\n\n\n"):
            continue
        facts = tuples(r["meta"]["facts"])
        reading = want.split("\n\n", 1)[0]
        assert answer(pkg, r["meta"]["facts"], reading, facts) == want   # the original row is reproduced first
        got = rerender(r["messages"][1]["content"], want, random.Random(SEED + k))
        if got is None:
            continue
        new_user, new_reading, kd, pr, ne = got
        elig_n.append(ne)
        comb_n.append(sum(pr.values()))
        content = answer(pkg, r["meta"]["facts"], new_reading, facts)
        assert content.split("\n\n", 1)[1] == want.split("\n\n", 1)[1]   # everything after the Facts block is unchanged
        msgs = [dict(m) for m in r["messages"]]
        msgs[1] = dict(msgs[1], content=new_user)
        msgs[-1] = dict(msgs[-1], content=content)
        new_rows[k] = json.dumps(dict(r, messages=msgs, meta=dict(r["meta"], c7={"source_row": k, "constructions": dict(kd)})),
                                 ensure_ascii=False)
        kinds.update(kd)
        per.update(pr)
        changed += 1
        if dry is not None and shown < dry:
            shown += 1
            print("=== row", k, dict(kd))
            print("\n".join(l for l in new_user.split("\n") if LINE.match(l) and ("while" in l or " — " in l or "hold:" in l
                                                                                    or "Besides" in l or "Not only" in l)))
            print(new_reading)
    summary = {"stage_b_rows": len(rows), "kollektiv_judge_rows": len(judge), "chosen": len(chosen), "rerendered": changed,
               "combined_sentences_by_facts": dict(sorted(per.items())), "constructions": dict(sorted(kinds.items())),
               "eligible_one_fact_sentences_per_rerendered_row": spread(elig_n),
               "combined_sentences_per_rerendered_row": spread(comb_n)}
    if dry is None:
        out = Path(sys.argv[3])
        if out.exists():
            shutil.rmtree(out)
        shutil.copytree(src, out, ignore=shutil.ignore_patterns("out", "out_*", "__pycache__"))
        with open(out / "split/logic.train.jsonl", "w", encoding="utf-8", newline="\n") as f:
            for line in new_rows:
                f.write(line + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
