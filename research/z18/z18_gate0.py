"""Z18 Gate 0 (PREREG_Z18.md §7), CPU, code only, no reader, no test file. Runs only after the coordinator's freeze check.

usage: z18_gate0.py SRC OUT_DIR [--part pw|pq|fo|all] [--seed N] [--limit N]
  SRC      the directory holding the source clones (proofwriter-dataset-V2020.12.3, ProverGen, FOLIO)
  OUT_DIR  writes gate0_<part>.jsonl (one line per checked item) and gate0_summary.json

Parts:
  G0-PW  (revision 2) gold FOL from the representations of ProofWriter OWA depth-5 meta-dev.jsonl -> §6. ProofWriter's gold labels
         follow directional forward chaining (no contraposition); §6 is classical and entails every forward derivation. Blocking:
         on every question whose gold label is True or False and whose §6 result is not inconsistent, §6 = gold (bar 100 %); any
         miss is an encoding bug -> NO TEST. Reported, not blocking: overall agreement, "classically stronger" (gold Uncertain,
         §6 decides) and inconsistent counts.
         Also the D+2 flip count: the same items with two extra fresh constants; labels that change are counted (not blocking).
  G0-PQ  (i) every formula of ProverGen data/translation_examples.json ('root' keys and the 'logic expression:' lines) and every
         template of data/rules.json (slots filled with F0(c), F1(c), ...) parses: bar 100 %.
         (ii) 2,000 seeded random problems built only from the rules.json templates, chains of 6-9 steps; z18_fol's label must equal
         z18_tt's label: bar 100 %.
  G0-FO  (revision 2) FOLIO v0.0 train holds premises-FOL but no conclusion-FOL, so no label can be checked. Per story (unique
         story_id): every premise normalizes and parses, and the premises have a model under §6: bar >= 90 % of the stories.
The summary names the outcome per part; nothing is retried.
"""
import argparse
import hashlib
import json
import random
import re
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_fol as F  # noqa: E402
import z18_tt as T   # noqa: E402

PW_DEV = "proofwriter-dataset-V2020.12.3/OWA/depth-5/meta-dev.jsonl"
PW_DEV_SHA = "1a2e13c9"            # prefix pinned in PREREG §7; the full hash is in PREREG_Z18.sha256
RULES = "ProverGen/data/rules.json"
EXAMPLES = "ProverGen/data/translation_examples.json"
FOLIO_TRAIN = "FOLIO/data/v0.0/folio-train.jsonl"
PQ_SEED = 18
PQ_N = 2000
GOLD = {True: "True", False: "False", "Unknown": "Uncertain"}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pw_items(src, limit=None):
    """(theory id, question id, premise lines, conclusion line, gold label) for every question of meta-dev."""
    with open(Path(src) / PW_DEV, encoding="utf-8") as f:
        for n, line in enumerate(f):
            if limit is not None and n >= limit:
                return
            r = json.loads(line)
            try:
                prem = [F.pw_formula(t["representation"]) for t in r["triples"].values()]
                prem += [F.pw_formula(t["representation"]) for t in r["rules"].values()]
                bad = None
            except F.Failure as e:
                prem, bad = [], e
            for qid, q in r["questions"].items():
                try:
                    if bad:
                        raise bad
                    concl = F.pw_formula(q["representation"])
                except F.Failure as e:
                    yield r["id"], qid, None, None, GOLD[q["answer"]], e.cls
                    continue
                yield r["id"], qid, prem, concl, GOLD[q["answer"]], None


def part_pw(src, out, limit=None):
    n = ok = flips = decided = decided_ok = stronger = inconsistent = 0
    classes, flip_kinds = Counter(), Counter()
    with open(out / "gate0_pw.jsonl", "w", encoding="utf-8") as f:
        for tid, qid, prem, concl, gold, fail in pw_items(src, limit):
            n += 1
            if fail:
                res = {"label": None, "failure": fail}
            else:
                res = F.decide(prem, concl)
            good = res["label"] == gold
            ok += good
            if gold in ("True", "False") and res["failure"] != "inconsistent":
                decided += 1
                decided_ok += good
            stronger += gold == "Uncertain" and res["label"] in ("True", "False")
            inconsistent += res["failure"] == "inconsistent"
            classes[res["failure"] or ("correct" if good else "wrong_label")] += 1
            plus2 = F.decide(prem, concl, extra=2) if not fail else {"label": None, "failure": fail}
            flip = res["label"] != plus2["label"]
            flips += flip
            if flip:
                flip_kinds[f"{res['label'] or res['failure']}->{plus2['label'] or plus2['failure']}"] += 1
            f.write(json.dumps({"theory": tid, "question": qid, "gold": gold, "label": res["label"], "failure": res["failure"],
                                "label_d2": plus2["label"], "failure_d2": plus2["failure"]}) + "\n")
    return {"part": "G0-PW", "n": n, "agree": ok, "agree_rate": ok / n if n else 0.0, "decided": decided, "decided_agree": decided_ok,
            "bar": "100 % on gold-decided, classically consistent questions", "pass": decided > 0 and decided_ok == decided,
            "classically_stronger": stronger, "inconsistent": inconsistent, "classes": dict(classes),
            "d2_flips": flips, "d2_flip_kinds": dict(flip_kinds), "if_fail": "NO TEST"}


def pq_formulas(src):
    """The construction set: translation example formulas and the rules.json templates with filled slots."""
    ex = json.loads((Path(src) / EXAMPLES).read_text(encoding="utf-8"))
    found = list(ex["root"].keys())
    for group in (ex["root"], ex["normal"]):
        for conv in group.values():
            for m in conv:
                for line in m["content"].splitlines():
                    if line.startswith("logic expression:"):
                        found.append(line[len("logic expression:"):].strip())
    rules = json.loads((Path(src) / RULES).read_text(encoding="utf-8"))
    for key in ("normal_rules", "goal_rules"):
        for tpl in rules[key]:
            k = iter(range(10))
            found.append(re.sub(r"\[F\]", lambda _: f"F{next(k)}(c)", tpl))
    return found


def fill(tpl, lits):
    it = iter(lits)
    return re.sub(r"\[F\]", lambda _: next(it), tpl)


def make_problem(rng, normal, goal):
    """One random problem from the templates: a chain of 6-9 rule steps, distractor rules, facts, a goal formula."""
    consts = ["ann"] if rng.random() < 0.6 else ["ann", "bob"]
    npred = rng.randint(10, 18)
    preds = [f"F{i}" for i in range(npred)]

    def lit(p, arg):
        return ("¬" if rng.random() < 0.25 else "") + f"{p}({arg})"
    premises = [lit(preds[0], consts[0]).lstrip("¬")]
    current = preds[0]
    used = 1
    for _ in range(rng.randint(6, 9)):
        tpl = rng.choice(normal)
        slots = tpl.count("[F]")
        quantified = rng.random() < 0.7
        arg = "x" if quantified else rng.choice(consts)
        names = [current] + [preds[(used + j) % npred] for j in range(slots - 1)]
        used += slots - 1
        lits = [f"{names[0]}({arg})"] + [lit(p, arg) for p in names[1:]]
        rule = fill(tpl, lits)
        premises.append(f"∀x ({rule})" if quantified else rule)
        current = names[-1]
    for _ in range(rng.randint(0, 4)):
        tpl = rng.choice(normal)
        arg = "x" if rng.random() < 0.5 else rng.choice(consts)
        rule = fill(tpl, [lit(rng.choice(preds), arg) for _ in range(tpl.count("[F]"))])
        premises.append(f"∀x ({rule})" if arg == "x" else rule)
    for _ in range(rng.randint(0, 2)):
        premises.append(lit(rng.choice(preds), rng.choice(consts)))
    rng.shuffle(premises)
    if rng.random() < 0.5:
        conclusion = lit(current if rng.random() < 0.6 else rng.choice(preds), consts[0])
    else:
        tpl = rng.choice(goal)
        conclusion = fill(tpl, [lit(rng.choice(preds[:used + 1]), consts[0]) for _ in range(tpl.count("[F]"))])
    return premises, conclusion


def part_pq(src, out, seed=PQ_SEED, n=PQ_N):
    formulas = pq_formulas(src)
    parsed = 0
    for x in formulas:
        try:
            F.parse(x)
            parsed += 1
        except F.Failure:
            pass
    rules = json.loads((Path(src) / RULES).read_text(encoding="utf-8"))
    rng = random.Random(seed)
    agree, labels, disagree = 0, Counter(), []
    with open(out / "gate0_pq.jsonl", "w", encoding="utf-8") as f:
        for i in range(n):
            prem, concl = make_problem(rng, rules["normal_rules"], rules["goal_rules"])
            a = F.decide(prem, concl)
            a_lab = a["label"] or a["failure"]
            try:
                b_lab = T.label(prem, concl)
            except T.TTError as e:
                b_lab = f"tt_error:{e}"
            same = a_lab == b_lab
            agree += same
            labels[a_lab] += 1
            if not same:
                disagree.append(i)
            f.write(json.dumps({"i": i, "premises": prem, "conclusion": concl, "fol": a_lab, "tt": b_lab}, ensure_ascii=False) + "\n")
    return {"part": "G0-PQ", "formulas": len(formulas), "parsed": parsed, "parse_pass": parsed == len(formulas), "problems": n,
            "seed": seed, "agree": agree, "agree_pass": agree == n, "labels": dict(labels), "disagreements": disagree[:50],
            "pass": parsed == len(formulas) and agree == n, "if_fail": "ProverQA-hard not scored (encoding not shown)"}


def part_fo(src, out):
    stories = {}
    with open(Path(src) / FOLIO_TRAIN, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            stories.setdefault(r["story_id"], r["premises-FOL"])
    ok, classes = 0, Counter()
    with open(out / "gate0_fo.jsonl", "w", encoding="utf-8") as f:
        for sid, fols in sorted(stories.items()):
            try:
                lines = [F.folio_formula(x) for x in fols]
                res = F.consistent(lines)
            except F.Failure as e:
                res = {"ok": False, "failure": e.cls}
            ok += res["ok"]
            classes[res["failure"] or "consistent"] += 1
            f.write(json.dumps({"story_id": sid, "ok": res["ok"], "failure": res["failure"]}) + "\n")
    n = len(stories)
    rate = ok / n if n else 0.0
    return {"part": "G0-FO", "stories": n, "ok": ok, "rate": rate, "bar": 0.90, "pass": rate >= 0.90, "classes": dict(classes),
            "if_fail": "FOLIO not scored", "scope": "parse and consistency only; FOLIO v0.0 train has no conclusion-FOL"}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--part", default="all", choices=["pw", "pq", "fo", "all"])
    ap.add_argument("--seed", type=int, default=PQ_SEED)
    ap.add_argument("--limit", type=int, help="development only: first N theories / problems")
    o = ap.parse_args(argv)
    out = Path(o.out)
    out.mkdir(parents=True, exist_ok=True)
    summary = {"started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "inputs": {}}
    for rel in (PW_DEV, RULES, EXAMPLES, FOLIO_TRAIN):
        summary["inputs"][rel] = sha(Path(o.src) / rel)
    if not summary["inputs"][PW_DEV].startswith(PW_DEV_SHA):
        raise SystemExit("meta-dev.jsonl differs from the pinned file")
    if o.part in ("pw", "all"):
        summary["G0-PW"] = part_pw(o.src, out, o.limit)
    if o.part in ("pq", "all"):
        summary["G0-PQ"] = part_pq(o.src, out, o.seed, o.limit or PQ_N)
    if o.part in ("fo", "all"):
        summary["G0-FO"] = part_fo(o.src, out)
    summary["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    summary["development_run"] = o.limit is not None or o.seed != PQ_SEED
    (out / "gate0_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: {kk: vv for kk, vv in v.items() if kk not in ("disagreements",)} if isinstance(v, dict) else v
                      for k, v in summary.items() if k != "inputs"}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
