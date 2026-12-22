"""CT S1 part A data (PREREG_CT_S1.md): the same family-D items with four training targets.

- D  : the R2-small derivation trace (gen_traces_synth.item target: one `use` line per goal literal, then `answer: eN`).
- F  : the full gold program: facts, every prompt rule, the goal rule, `#show answer/1.`
- G  : the gold program WITHOUT facts (the harness adds the item's facts before clingo runs; LLASP protocol).
- GR : half G rows, half repair rows. A repair row's prompt is the problem + a mutated G program (30 % of its tokens replaced by
       `MASK`, CYCLE's Past Generation Mask) + the label-free clingo report of the UNMASKED mutant run with the item's facts; the
       target is the gold G program. Only mutants whose report is not "exactly one answer" are used: a mutant with a single wrong
       answer cannot be reported without the gold, so it never occurs in training or test.

Every item: CT library seed `ct:lib:<seed>`, item seeds `ct:D:<seed>:<split>:<depth>`; determinacy checked with clingo; items whose
prompt or (facts, goal) appear in another split, in the S0 items or in the Z3 test sets are dropped and counted.

usage: s1a_data.py OUT_DIR --seed s1 [--train 20000] [--dev 300] [--test 300] --z3-tests DIR --s0-items FILE"""
import argparse
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "symbolic_regression" / "z3"))
sys.path.insert(0, str(HERE))
import gen_traces_synth as G  # noqa: E402
import ct_items as CI  # noqa: E402
from ct_s0 import feedback, run_clingo  # noqa: E402
from s1a_common import mask, repair_prompt  # noqa: E402

SPLITS = (("train", (1, 2, 3)), ("dev", (1, 2, 3)), ("testI", (1, 2, 3)), ("testD5", (5,)), ("testD7", (7,)))


def programs(it):
    _, rules, goal = CI.render(it, "sym")
    full = CI.gold_program(it, rules, goal)
    facts = "".join(f + ".\n" for f in it["facts"])
    assert full.startswith(facts)
    return full, full[len(facts):], facts


def mutate(prog, rnd):
    """one random edit of a G program; returns (kind, mutant)"""
    lines = [l for l in prog.splitlines() if l.strip()]
    rule_idx = [i for i, l in enumerate(lines) if ":-" in l]
    kind = rnd.choice(["drop_rule", "swap_pred", "unsafe_var", "syntax", "goal_arg"])
    if kind == "drop_rule":
        i = rnd.choice(rule_idx)
        lines = lines[:i] + lines[i + 1:]
    elif kind == "swap_pred":
        i = rnd.choice(rule_idx)
        preds = re.findall(r"\b(p\d|q\d)\(", lines[i])
        if preds:
            old = rnd.choice(preds)
            new = rnd.choice([p for p in ["p1", "p2", "p3", "p4", "p5", "p6"] if p != old] if old.startswith("p") else ["q1", "q2"])
            lines[i] = lines[i].replace(old + "(", new + "(", 1)
    elif kind == "unsafe_var":
        i = rnd.choice(rule_idx)
        head, body = lines[i].split(":-", 1)
        lines[i] = head.replace("Y", "W", 1) + ":-" + body
    elif kind == "syntax":
        i = rnd.choice(range(len(lines)))
        lines[i] = rnd.choice([lines[i].rstrip("."), lines[i].replace(")", "", 1), lines[i].replace(",", " ", 1)])
    else:  # goal_arg: change the start entity of the goal rule
        i = next(j for j, l in enumerate(lines) if l.startswith("answer("))
        lines[i] = re.sub(r"\((e\d)", lambda m: "(" + rnd.choice([f"e{k}" for k in range(1, 9) if f"e{k}" != m.group(1)]),
                          lines[i], count=1)
    return kind, "\n".join(lines) + "\n"


def build(seed, n_by_split, z3_dir, s0_items):
    lib = G.library(random.Random(f"ct:lib:{seed}"))
    z3_prompts, z3_pairs = CI.load_z3(z3_dir)
    seen_prompts = set(z3_prompts)
    seen_pairs = set(z3_pairs)
    for l in open(s0_items):
        r = json.loads(l)
        if r["surface"] == "sym":
            seen_prompts.add(r["problem"])
    out, stats = {}, {"overlap_dropped": 0, "undetermined_dropped": 0, "gen_fail": 0}
    for split, depths in SPLITS:
        n = n_by_split[split]
        rows, k = [], 0
        rnds = {d: random.Random(f"ct:D:{seed}:{split}:{d}") for d in depths}
        while len(rows) < n:
            d = depths[k % len(depths)]
            it = G.item(rnds[d], lib, d, "ctx")
            if it is None:
                stats["gen_fail"] += 1; continue
            problem, rules, goal = CI.render(it, "sym")
            key = (tuple(it["facts"]), re.search(r"Goal: (.*)", it["prompt"]).group(1))
            if problem in seen_prompts or it["prompt"] in seen_prompts or key in seen_pairs:
                stats["overlap_dropped"] += 1; continue
            full, gprog, facts = programs(it)
            ok, _ = CI.determined(full, it["answer"])
            if not ok:
                stats["undetermined_dropped"] += 1; continue
            seen_prompts.add(problem); seen_prompts.add(it["prompt"]); seen_pairs.add(key)
            rows.append({"id": f"{split}-{len(rows)}", "depth": d, "problem": problem, "answer": it["answer"], "facts": it["facts"],
                         "D": it["target"], "F": full, "G": gprog, "facts_prog": facts})
            k += 1
        out[split] = rows
    return out, stats


def repair_rows(rows, seed, n):
    """n repair rows from distinct items, mutants with a non-empty report only"""
    rnd = random.Random(f"ct:repair:{seed}")
    res, kinds, tries = [], {}, 0
    idx = list(range(len(rows)))
    rnd.shuffle(idx)
    for i in idx:
        if len(res) >= n:
            break
        r = rows[i]
        for _ in range(6):
            tries += 1
            kind, mut = mutate(r["G"], rnd)
            run = run_clingo(mut + "\n" + r["facts_prog"])  # program first: report line numbers match the program
            rep = feedback(run)
            if rep is not None:
                res.append({"id": r["id"] + "-rep", "prompt": repair_prompt(r["problem"], mask(mut, rnd), rep), "target": r["G"],
                            "kind": kind})
                kinds[kind] = kinds.get(kind, 0) + 1
                break
    return res, {"repair_rows": len(res), "kinds": kinds, "mutant_tries": tries}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--seed", required=True)
    ap.add_argument("--train", type=int, default=20000); ap.add_argument("--dev", type=int, default=300)
    ap.add_argument("--test", type=int, default=300)
    ap.add_argument("--z3-tests", required=True); ap.add_argument("--s0-items", required=True)
    a = ap.parse_args()
    n = {"train": a.train, "dev": a.dev, "testI": a.test, "testD5": a.test, "testD7": a.test}
    data, stats = build(a.seed, n, a.z3_tests, a.s0_items)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    tr = data["train"]
    rnd = random.Random(f"ct:gr:{a.seed}")
    half = len(tr) // 2
    g_half = rnd.sample(range(len(tr)), half)
    rep, rstats = repair_rows([tr[i] for i in sorted(set(range(len(tr))) - set(g_half))], a.seed, len(tr) - half)
    stats.update(rstats)
    arms = {"D": [{"id": r["id"], "prompt": r["problem"], "target": r["D"]} for r in tr],
            "F": [{"id": r["id"], "prompt": r["problem"], "target": r["F"]} for r in tr],
            "G": [{"id": r["id"], "prompt": r["problem"], "target": r["G"]} for r in tr]}
    arms["GR"] = [{"id": tr[i]["id"], "prompt": tr[i]["problem"], "target": tr[i]["G"]} for i in sorted(g_half)] + rep
    for arm, rows in arms.items():
        with open(out / f"train_{arm}.jsonl", "w") as f:
            f.writelines(json.dumps(r) + "\n" for r in rows)
    for split in ("dev", "testI", "testD5", "testD7"):
        with open(out / f"{split}.jsonl", "w") as f:
            f.writelines(json.dumps(r) + "\n" for r in data[split])
    stats["rows"] = {k: len(v) for k, v in arms.items()}
    (out / "build_stats.json").write_text(json.dumps(stats, indent=1))
    print(json.dumps(stats))


if __name__ == "__main__":
    main()
