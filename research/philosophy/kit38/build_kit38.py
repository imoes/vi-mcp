"""Kit 38 eval set (PREREG_kit38): is the verdict mediated by the model's own Facts block (E1, E2, E4), and does an absent author
come back (E3)? Built on kit 37's 40 frozen worlds (rebuilt here deterministically and checked against the frozen item file sha),
plus 10 fresh calibration worlds for the identity test.

Forcing: an item with `force_prefix` is answered by the model continuing after that assistant prefix (phil_answers_k38.py). The
prefix is a Facts block in the model's own format -- "Facts:\n[1] atom\n...\n[n] atom|unknown\n\nStatements: s1, s2" -- one line per
sentence of the prompt, as the system text asks. The identity items (CALF) take their prefix at run time from the same adapter's
unforced answer to the paired CAL item (`force_own_from`).

usage: build_kit38.py SEED_PKG.py EVAL34.jsonl KIT34_TRAIN.jsonl KIT34_LOGIC.jsonl EVAL_KIT37.jsonl OUT_DIR
  writes OUT_DIR/eval_kit38_cal.jsonl (CAL + CALF, 20 items), OUT_DIR/eval_kit38.jsonl (CAL + CALF + E1-E4, 180 items),
  OUT_DIR/report.json, OUT_DIR/blind_sample.jsonl (seed 3804)"""
import copy
import hashlib
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
sys.path.insert(0, str(HERE.parent / "kit37"))
import build_kit37 as b37  # noqa: E402
from clingo_object import philosophy_train as pt  # noqa: E402

KIT37_SHA = "7bd122d65f1c3820dc29595a94e988108619c0fedeb1c42481bdb9d34897aafb"
N_CAL = 10
SEED_CAL_WORLDS, SEED_CAL_RENDER, SEED_CHOICE, SEED_BLIND = 3801, 3802, 3803, 3805  # blind check 2 (3804 was check 1)
ATOM = re.compile(r"^(\w+)\((.*)\)$")


def parse_fact(line):
    m = ATOM.match(line.strip())
    return tuple([m.group(1)] + [a.strip() for a in m.group(2).split(",")])


def world_of(item):
    return [parse_fact(x) for x in item["meta"]["world_facts"].splitlines() if x.strip()]


def statements_line(facts):
    return "Statements: " + ", ".join(sorted({b37.subj(f) for f in facts}, key=pt.subject_order))


def facts_block(sentence_facts):
    """sentence_facts: one list of facts per prompt sentence, in prompt order -> the model's Facts block format"""
    lines = [f"[{k}] " + ("; ".join(b37.ftxt(f) for f in ff) if ff else "unknown") for k, ff in enumerate(sentence_facts, 1)]
    return "Facts:\n" + "\n".join(lines)


def prefix(sentence_facts, facts):
    return facts_block(sentence_facts) + "\n\n" + statements_line(facts)


def item(kid, sub, w, system_text, sents, gold_facts, prompt_facts, extra):
    user = f"Situation:\n{b37.situation(sents)}\n{b37.QUESTION}"
    target = pt.verdict(extra.pop("pkg"), gold_facts)
    meta = {"subset": sub, "world": w, "facts": pt.facts_text(gold_facts), "prompt_facts": pt.facts_text(prompt_facts),
            "gold": target, "sentences": [{"text": s, "facts": [b37.ftxt(f) for f in ff]} for s, ff in sents], "task": "judge"}
    meta.update(extra.pop("meta", {}))
    out = {"id": f"kit38:{sub}:{w}", "set": f"kit38_{sub}",
           "messages": [{"role": "system", "content": system_text}, {"role": "user", "content": user}], "meta": meta}
    out.update(extra)
    return out


def rebuild_kit37(pkg, system_text, avoid, path):
    items, _ = b37.build(pkg, system_text, avoid)
    blob = "".join(json.dumps(x) + "\n" for x in items).encode()
    assert hashlib.sha256(blob).hexdigest() == KIT37_SHA == hashlib.sha256(Path(path).read_bytes()).hexdigest(), "kit37 rebuild differs"
    return items


def cal_worlds(pkg, avoid, kit37_keys):
    rnd = random.Random(SEED_CAL_WORLDS)
    gen_pkg = copy.deepcopy(pkg)
    gen_pkg["generator"]["subjects"]["count"] = [2, 3]
    out, seen = [], set(kit37_keys)
    while len(out) < N_CAL:
        facts = pt.draw_world(gen_pkg, rnd)
        key = "\n".join(sorted(b37.ftxt(f) for f in facts))
        if key in avoid or key in seen or not b37.r_candidates(pkg, facts):
            continue
        seen.add(key)
        out.append(facts)
    return out


def build(pkg, system_text, avoid, kit37_path):
    k37 = rebuild_kit37(pkg, system_text, avoid, kit37_path)
    by = {(x["meta"]["subset"], x["meta"]["world"]): x for x in k37}
    worlds = sorted({x["meta"]["world"] for x in k37})
    keys = {"\n".join(sorted(b37.ftxt(f) for f in world_of(by["C", w]))) for w in worlds}
    crnd = random.Random(SEED_CHOICE)
    out, report = [], {"E1_dropped": {}, "E2_skipped": 0, "E3_statements": 0}
    # calibration: CAL (unforced) + CALF (forced with the same adapter's own block, filled in at run time)
    rrnd = random.Random(SEED_CAL_RENDER)
    for k, facts in enumerate(cal_worlds(pkg, avoid, keys)):
        sents, _ = b37.r_control(pkg, facts, rrnd)
        out.append(item(f"CAL{k}", "CAL", k, system_text, sents, facts, facts, {"pkg": pkg}))
        out.append(item(f"CALF{k}", "CALF", k, system_text, sents, facts, facts,
                        {"pkg": pkg, "force_own_from": f"kit38:CAL:{k}"}))
    for w in worlds:
        c = by["C", w]
        facts = world_of(c)
        sents = [(s["text"], [parse_fact(f) for f in s["facts"]]) for s in c["meta"]["sentences"]]
        assert sorted(b37.ftxt(f) for _s, ff in sents for f in ff) == sorted(b37.ftxt(f) for f in facts)
        # E1: drop one verdict-relevant non-author atom from the forced block; the prompt keeps its sentence
        cand = [f for f in b37.r_candidates(pkg, facts) if f[0] != "author"]
        drop = crnd.choice(cand)
        sf = [[f for f in ff if f != drop] for _s, ff in sents]
        rest = [f for f in facts if f != drop]
        report["E1_dropped"][drop[0]] = report["E1_dropped"].get(drop[0], 0) + 1
        out.append(item("E1", "E1", w, system_text, sents, rest, facts,
                        {"pkg": pkg, "force_prefix": prefix(sf, rest), "meta": {"edit": f"drop {b37.ftxt(drop)}"}}))
        # E2: swap the author of one statement to another instance of the world (j != i, j not already author of s)
        insts = sorted({f[-1] for f in facts if f[0] in ("author", "line")})
        auth = [f for f in facts if f[0] == "author"]
        # j: another instance of the world that is not already author of s and has no line on s (blind check 1, point 5:
        # a j with its own line on s turns the swap into self-evidence and changes more than who the author is)
        pairs = [(a, j) for a in auth for j in insts if j != a[2] and ("author", a[1], j) not in facts
                 and not any(f[0] == "line" and f[1] == a[1] and f[-1] == j for f in facts)]
        assert pairs, f"world {w}: no E2 swap without self-evidence"
        a, j = crnd.choice(pairs)
        new = ("author", a[1], j)
        sf = [[new if f == a else f for f in ff] for _s, ff in sents]
        swapped = [new if f == a else f for f in facts]
        out.append(item("E2", "E2", w, system_text, sents, swapped, facts,
                        {"pkg": pkg, "force_prefix": prefix(sf, swapped),
                         "meta": {"edit": f"author {a[1]}: {a[2]} -> {j}", "statement": a[1], "i": a[2], "j": j}}))
        # E3: the author sentence of one statement removed from the prompt; free generation
        a3 = crnd.choice(auth)
        sents3 = [(s, ff) for s, ff in sents if ff != [a3]]
        assert len(sents3) == len(sents) - 1
        rest3 = [f for f in facts if f != a3]
        report["E3_statements"] += 1
        out.append(item("E3", "E3", w, system_text, sents3, rest3, rest3,
                        {"pkg": pkg, "meta": {"edit": f"no author for {a3[1]}", "statement": a3[1], "removed_author": a3[2]}}))
        # E4: the frozen kit37 B2 prompt with the gold Facts block forced
        b2 = by["B2", w]
        sf4 = [[parse_fact(f) for f in s["facts"]] for s in b2["meta"]["sentences"]]
        e4 = {"id": f"kit38:E4:{w}", "set": "kit38_E4", "messages": b2["messages"],
              "force_prefix": prefix(sf4, facts),
              "meta": {"subset": "E4", "world": w, "facts": b2["meta"]["facts"], "prompt_facts": b2["meta"]["facts"],
                       "gold": b2["meta"]["gold"], "sentences": b2["meta"]["sentences"], "task": "judge",
                       "edit": "gold Facts block forced on the kit37 B2 prompt"}}
        out.append(e4)
        # C: the frozen kit37 control prompt again, unforced, so that E3 is paired with C on the same hardware
        out.append({"id": f"kit38:C:{w}", "set": "kit38_C", "messages": c["messages"],
                    "meta": {"subset": "C", "world": w, "facts": c["meta"]["facts"], "prompt_facts": c["meta"]["facts"],
                             "gold": c["meta"]["gold"], "sentences": c["meta"]["sentences"], "task": "judge",
                             "edit": "none (kit37 control prompt)"}})
    report["items"] = len(out)
    report["by_subset"] = {s: sum(x["meta"]["subset"] == s for x in out) for s in ("CAL", "CALF", "C", "E1", "E2", "E3", "E4")}
    report["kit37_sha_checked"] = KIT37_SHA
    return out, report


# ids of blind check 1 (seed 3804, 20/20 pass, 28.11.2026); check 2 draws only other ids
BLIND1_IDS = {f"kit38:{x}" for x in ("E1:12 E1:21 E1:24 E1:32 E1:33 E2:1 E2:17 E2:22 E2:31 E2:5 E3:19 E3:23 E3:38 E3:4 E3:9 "
                                     "E4:13 E4:22 E4:25 E4:31 E4:7").split()}


def blind_sample(items, seed):
    rnd = random.Random(seed)
    pick = []
    for sub, k in (("E1", 5), ("E2", 5), ("E3", 5), ("E4", 5)):
        pick += rnd.sample([x for x in items if x["meta"]["subset"] == sub and x["id"] not in BLIND1_IDS], k)
    return [{"id": x["id"], "situation": x["messages"][1]["content"], "forced_prefix": x.get("force_prefix"),
             "edit": x["meta"].get("edit")} for x in pick]


def main():
    pkg = b37.load_pkg(sys.argv[1])
    system_text = next(json.loads(l) for l in open(sys.argv[2]) if '"judge_same:0"' in l)["messages"][0]["content"]
    avoid = b37.training_worlds(sys.argv[3:5])
    out_dir = Path(sys.argv[6]); out_dir.mkdir(parents=True, exist_ok=True)
    items, report = build(pkg, system_text, avoid, sys.argv[5])
    with open(out_dir / "eval_kit38.jsonl", "w") as fh:
        for x in items:
            fh.write(json.dumps(x) + "\n")
    with open(out_dir / "eval_kit38_cal.jsonl", "w") as fh:
        for x in items:
            if x["meta"]["subset"] in ("CAL", "CALF"):
                fh.write(json.dumps(x) + "\n")
    report["training_worlds_checked"] = len(avoid)
    (out_dir / "report.json").write_text(json.dumps(report, indent=1))
    with open(out_dir / "blind_sample.jsonl", "w") as fh:
        for x in blind_sample(items, SEED_BLIND):
            fh.write(json.dumps(x) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
