"""Z18b (PREREG_Z18B.md §1, §3, §5, §8): fresh ProntoQA items, their rewrites, the gate, the training-form census. CPU only.

usage:
  z18b_fresh.py generate V1_DIR OUT           run the pinned ProntoQA v1 generator once with the frozen flags and seed
                                              -> OUT/generated.json, OUT/generate_report.json (incl. venv path and pip freeze)
  z18b_fresh.py items GENERATED SRC DEV OUT   -> OUT/items_pfresh{U,W,A}.jsonl (no gold; these go to the GPU host),
                                              OUT/gold_pfresh{U,W,A}.jsonl (stay with the scorer), OUT/rewrite_map.jsonl,
                                              OUT/items_report.json
  z18b_fresh.py gate V1_DIR ITEMS_DIR OUT     G1 (PREREG_Z18B §5) for W and for A: meaning per sentence by the generator's own
                                              parser, form of the rewrite, gold labels by clingo on gold FOL
                                              -> OUT/gate_report.json, OUT/goldfol.jsonl (sentence -> gold formula)
  z18b_fresh.py trainforms R_TRAIN            PREREG_Z18B §1: sentence forms of the Z18 reader training file (counts only)

Conditions: U = the generator's text; W = rewrite_sentence ("Every X is …", primary); A = rewrite_sentence_all ("All Xs are …",
secondary). SRC is the Z18 source tree (Logic-LLM/data/ProntoQA/dev.json is read only for its contexts, to exclude them). DEV is
the development output of seed 7 (excluded the same way). Every input is checked against its pin first. Prints counts only.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections import Counter
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_data as D       # noqa: E402
import z18_split as SP     # noqa: E402
import z18b_rewrite as RW  # noqa: E402

GEN_COMMIT = "066f73fc70bfaa92ed2476fd3c41b4951ad6e63a"     # asaparov/prontoqa, branch v1 (the 2210.01240 version)
GEN_PINS = {   # sha256 of the files of `git archive 066f73fc` that the generator imports or reads
    "run_experiment.py": "a278cdb003ea3d7cd4aff2714ccef9959add836a6ce31968a00f16d12c65d434",
    "syntax.py": "b30f20a75c9f8372812fc05ae1c261d227027000245c8011aa13963ccd633c8c",
    "fol.py": "fc87fd0ac16ddd4fe870a1b2ba357ee0dd896cb934d7d9e1c4512989ed592e71",
    "theory.py": "76225400489bd781d9fdc7cd73411c863a75e56c7959a3cc15e59e43df7fd22a",
    "proof.py": "e155aba06cf3ef05a103475397a572bc43fa40d020eae42610282a3564d94a74",
    "prompt.py": "a894355ef87024fab78d3632233f12af92bce8277f93039a0c8ecb4ec6650ea6",
    "gpt3.py": "7751641ee0f2ebc85de1893e2acc0af277395ffbe3460ed0d6e9de4ab68e5ca2",
    "opt.py": "9b6171a571020f18a750ffd59c41c8dc995ed679a9076ff4e4eaa589010bcae6",
    "unifiedqa.py": "e18c879ac84ccd4648cc3fae95b2ac802923d9fb54eedf8a256a2c144141a49d",
    "bad_patterns.txt": "b170a554ac183ca31d5d46b111a03ee898247ea84e8e19a6a02d81e562961e3f",
}
SEED = 181214          # the test seed, fixed in PREREG_Z18B §3 before any generation with it
DEV_SEED = 7           # the development run (disclosed, PREREG_Z18B §12); its items are excluded from the test
N_GENERATE = 600
N_ITEMS = 500
FLAGS = ["--model-name", "json", "--model-size", "none", "--ordering", "postorder", "--num-trials", str(N_GENERATE),
         "--few-shot-examples", "0", "--ontology", "fictional", "--min-hops", "5", "--max-hops", "5"]
SPENT = "Logic-LLM/data/ProntoQA/dev.json"
SPENT_SHA = D.PINS[SPENT]
DEV_SHA = "fae8eacca1e19195ed6e270905b02ffc5065ea3720b207d3ad2aa0dc0f46fcd5"
R_TRAIN_SHA = "56594eedbcacd78ce54ee2adc04ea22c4807ef6930b0b76bbf74d8b564e1f545"   # Z18 step 3 r_train.jsonl (data_report.json)
QUESTION = "Is the following statement true or false? {}"     # the one question form of all 500 spent items (PREREG_Z18B §3)
OPTIONS = ["A) True", "B) False"]
CONDITIONS = {"W": RW.rewrite_sentence, "A": RW.rewrite_sentence_all}    # rewritten conditions; U is the generator's text
_QUERY = re.compile(r"^True or false: (.+)$")


def file_sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def check_pin(path, expected):
    got = file_sha(path)
    if got != expected:
        raise SystemExit(f"pin mismatch: {path} sha256 {got} != {expected}")


# ------------------------------------------------------------------------------------------------------------- generate
def generate(v1_dir, out, seed=SEED):
    v1_dir, out = Path(v1_dir), Path(out)
    for name, pin in GEN_PINS.items():
        check_pin(v1_dir / name, pin)
    work = out / "gen"
    if work.exists():
        raise SystemExit(f"{work} exists; the generation runs once")
    work.mkdir(parents=True)
    for name in GEN_PINS:
        shutil.copyfile(v1_dir / name, work / name)
    # Amendment 1: "-E -s" (no PYTHON* variables, no user site) instead of "-I". "-I" also drops the script's own directory from
    # sys.path, so the generator's "from theory import *" failed (first attempt, 14.12. 11:01:26Z, nothing generated).
    cmd = [sys.executable, "-E", "-s", "-W", "ignore", "run_experiment.py", *FLAGS, "--seed", str(seed)]
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    proc = subprocess.run(cmd, cwd=work, capture_output=True, text=True)
    (out / "generate.stderr").write_text(proc.stderr, encoding="utf-8")
    produced = work / f"5hop_seed{seed}.json"
    report = {"generator_commit": GEN_COMMIT, "command": cmd[1:], "seed": seed, "started": started,
              "finished": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "exit": proc.returncode,
              "stderr_lines": len(proc.stderr.splitlines()), "environment": environment()}
    if proc.returncode != 0 or not produced.exists():
        report["error"] = "generator failed"
        (out / "generate_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        return report
    shutil.copyfile(produced, out / "generated.json")
    report["generated_sha256"] = file_sha(out / "generated.json")
    report["examples"] = len(json.loads((out / "generated.json").read_text(encoding="utf-8")))
    (out / "generate_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def environment():
    """The interpreter, its venv and its packages (PREREG_Z18B §3; the coordinator's condition 4)."""
    freeze = subprocess.run([sys.executable, "-m", "pip", "freeze"], capture_output=True, text=True)
    return {"python": sys.version.split()[0], "executable": sys.executable, "venv": sys.prefix,
            "pip_freeze": freeze.stdout.splitlines() if freeze.returncode == 0 else None}


# ------------------------------------------------------------------------------------------------------------- items
def norm(text):
    return " ".join(text.split())


def ordered_examples(generated):
    """{'example1': {...}, ...} -> test examples in trial order."""
    keys = sorted(generated, key=lambda k: int(k[len("example"):]))
    return [generated[k]["test_example"] for k in keys]


def record(prefix, index, context, statement, answer):
    return {"id": f"pfresh_{prefix}_{index:04d}", "context": context, "question": QUESTION.format(statement),
            "options": OPTIONS, "answer": "A" if answer == "True" else "B"}


def build_items(generated, spent_contexts, dev_contexts, n_items=N_ITEMS):
    """-> (items {U,W,A}, gold {U,W,A}, rewrite map, report). The three conditions share item numbers, statements and gold."""
    excluded = {norm(c) for c in spent_contexts} | {norm(c) for c in dev_contexts}
    seen, drops, kept = set(), Counter(), []
    for ex in ordered_examples(generated):
        ctx, query, answer = ex["question"], ex["query"], ex["answer"]
        m = _QUERY.match(query)
        if m is None:
            drops["query_form"] += 1
            continue
        if answer not in ("True", "False"):
            drops["answer_form"] += 1
            continue
        sents = SP.sentences(ctx)
        if " ".join(sents) != ctx:
            drops["split_round_trip"] += 1
            continue
        key = norm(ctx)
        if key in excluded:
            drops["spent_or_dev_context"] += 1
            continue
        if key in seen:
            drops["duplicate_context"] += 1
            continue
        seen.add(key)
        kept.append((sents, m.group(1), answer))
        if len(kept) == n_items:
            break
    items = {c: [] for c in ("U", *CONDITIONS)}
    gold = {c: [] for c in items}
    rmap, counts, per_item = {}, Counter(), Counter()
    for i, (sents, statement, answer) in enumerate(kept, 1):
        texts = {"U": sents}
        for cond, rule in CONDITIONS.items():
            texts[cond], c = RW.rewrite_sentences(sents, rule)
            if cond == "W":
                counts.update(c)
                per_item[c["rewritten"]] += 1
        for k, s in enumerate(sents):
            rmap[s] = {"cls": RW.rewrite_sentence(s)[1], **{cond: texts[cond][k] for cond in CONDITIONS}}
        for cond in items:
            item, g = D.read_test("pronto", record(cond, i, " ".join(texts[cond]), statement, answer), i)
            items[cond].append(item)
            gold[cond].append({"id": item["id"], "gold": g})
    report = {"examples": len(ordered_examples(generated)), "kept": len(kept), "drops": dict(drops),
              "gold": dict(Counter(g["gold"] for g in gold["U"])), "sentences": dict(counts),
              "items_by_rewritten_sentences": {str(k): v for k, v in sorted(per_item.items())},
              "enough": len(kept) == n_items}
    return items, gold, rmap, report


def write_jsonl(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def write_items(out, items, gold, rmap):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for cond in items:
        write_jsonl(out / f"items_pfresh{cond}.jsonl", items[cond])
        write_jsonl(out / f"gold_pfresh{cond}.jsonl", gold[cond])
    write_jsonl(out / "rewrite_map.jsonl", [{"sentence": k, **v} for k, v in sorted(rmap.items())])


def items(generated_path, src, dev_path, out):
    src, out = Path(src), Path(out)
    check_pin(src / SPENT, SPENT_SHA)
    check_pin(dev_path, DEV_SHA)
    spent = [r["context"] for r in D.load_records(src / SPENT)]          # contexts only, nothing printed
    dev = [ex["question"] for ex in ordered_examples(json.loads(Path(dev_path).read_text(encoding="utf-8")))]
    generated = json.loads(Path(generated_path).read_text(encoding="utf-8"))
    its, gold, rmap, report = build_items(generated, spent, dev)
    write_items(out, its, gold, rmap)
    report["generated_sha256"] = file_sha(generated_path)
    report["files"] = {p.name: file_sha(p) for p in sorted(out.glob("*.jsonl"))}
    (out / "items_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


# ------------------------------------------------------------------------------------------------------------- gate
def load_generator(v1_dir):
    """Import the pinned generator's parser and morphology. run_experiment reads bad_patterns.txt relative to the cwd."""
    v1_dir = Path(v1_dir).resolve()
    for name, pin in GEN_PINS.items():
        check_pin(v1_dir / name, pin)
    sys.path.insert(0, str(v1_dir))
    cwd = os.getcwd()
    os.chdir(v1_dir)
    try:
        import run_experiment as gen_run  # noqa: E402
        import syntax as gen_syntax       # noqa: E402
        import fol as gen_fol             # noqa: E402
    finally:
        os.chdir(cwd)
    return gen_run, gen_syntax, gen_fol


def lf_text(f, gen_fol):
    """A generator logical form -> one line in the Z18 Unicode syntax (z18_fol.parse reads it)."""
    if isinstance(f, gen_fol.FOLForAll):
        return f"∀x{f.variable} ({lf_text(f.operand, gen_fol)})"
    if isinstance(f, gen_fol.FOLIfThen):
        return f"{_side(f.antecedent, gen_fol)} → {_side(f.consequent, gen_fol)}"
    if isinstance(f, gen_fol.FOLNot):
        return f"¬{_side(f.operand, gen_fol)}"
    if isinstance(f, gen_fol.FOLFuncApplication):
        args = []
        for a in f.args:
            if isinstance(a, gen_fol.FOLVariable):
                args.append(f"x{a.variable}")
            elif isinstance(a, gen_fol.FOLConstant):
                args.append(str(a.constant).lower())
            else:
                raise ValueError("unsupported term")
        return f"{f.function}({', '.join(args)})"
    raise ValueError(f"unsupported formula {type(f).__name__}")


def _side(f, gen_fol):
    text = lf_text(f, gen_fol)
    return text if isinstance(f, (gen_fol.FOLFuncApplication, gen_fol.FOLNot)) else f"({text})"   # ¬ binds strongest


def gate(v1_dir, items_dir, out, n_items=N_ITEMS):
    """G1 for each rewritten condition against U. W failing is NO TEST; A failing drops arm A only (PREREG_Z18B §5)."""
    import z18_fol as F
    gen_run, gen_syntax, gen_fol = load_generator(v1_dir)
    items_dir, out = Path(items_dir), Path(out)

    def parse(sentence):
        return gen_syntax.parse_sentence(sentence[:-1] if sentence.endswith(".") else sentence, gen_run.morphology, False)

    its = {c: D.load_records(items_dir / f"items_pfresh{c}.jsonl") for c in ("U", *CONDITIONS)}
    gold = {c: {g["id"]: g["gold"] for g in D.load_records(items_dir / f"gold_pfresh{c}.jsonl")} for c in its}
    goldfol, labels = {}, {c: Counter() for c in its}
    for cond, it_list in its.items():                       # G1c: clingo on gold FOL, per condition
        for it in it_list:
            lfs = [parse(s) for s in it["sentences"] + [it["statement"]]]
            if any(x is None for x in lfs):
                labels[cond]["unparsed"] += 1
                continue
            lines = [lf_text(x, gen_fol) for x in lfs]
            for s, line in zip(it["sentences"] + [it["statement"]], lines):
                goldfol[s] = line
            res = F.decide(lines[:-1], lines[-1])
            labels[cond]["equal_gold" if res["label"] == gold[cond][it["id"]] else f"differs:{res['label'] or res['failure']}"] += 1
    per_cond = {}
    for cond, rule in CONDITIONS.items():
        c = Counter()
        for u, w in zip(its["U"], its[cond]):
            c["items"] += 1
            if u["id"][len("pfresh_U_"):] != w["id"][len(f"pfresh_{cond}_"):] or gold["U"][u["id"]] != gold[cond][w["id"]]:
                c["pair_or_gold_mismatch"] += 1
            if u["statement"] != w["statement"] or len(u["sentences"]) != len(w["sentences"]):
                c["form_mismatch"] += 1
                continue
            for a, b in zip(u["sentences"], w["sentences"]):
                c["sentence_pairs"] += 1
                text, cls = rule(a)
                c[f"class_{cls}"] += 1
                if b != text:
                    c["not_the_rewrite_of_u"] += 1
                if cond == "W" and RW._ARE.search(b):
                    c["w_sentence_with_are"] += 1
                if cls == "rewritten":
                    c["rewritten_parsed_by_generator"] += parse(b) is not None
                la, lb = parse(a), parse(b)
                if la is None or lb is None:
                    c["unparsed_by_generator"] += 1
                elif la != lb:
                    c["meaning_changed"] += 1
                else:
                    c["meaning_equal"] += 1
        n = c["items"]
        checks = {
            "G1a_meaning_equal_on_every_sentence_pair": c["meaning_equal"] == c["sentence_pairs"] and c["sentence_pairs"] > 0,
            "G1b_form": (c["class_unrewritable"] == 0 and c["not_the_rewrite_of_u"] == 0 and c["w_sentence_with_are"] == 0
                         and c["form_mismatch"] == 0 and c["pair_or_gold_mismatch"] == 0 and c["class_rewritten"] > 0
                         and c["rewritten_parsed_by_generator"] == c["class_rewritten"]),
            "G1c_gold_label_by_clingo_U": labels["U"]["equal_gold"] == n,
            f"G1c_gold_label_by_clingo_{cond}": labels[cond]["equal_gold"] == n,
        }
        per_cond[cond] = {"counts": dict(c), "checks": checks, "pass": all(checks.values()) and n == n_items, "n": n}
    report = {"conditions": per_cond, "labels": {k: dict(v) for k, v in labels.items()},
              "pass": per_cond["W"]["pass"], "arm_A_pass": per_cond["A"]["pass"]}
    out.mkdir(parents=True, exist_ok=True)
    write_jsonl(out / "goldfol.jsonl", [{"sentence": k, "formula": v} for k, v in sorted(goldfol.items())])
    (out / "gate_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


# ------------------------------------------------------------------------------------------------------------- census
FORMS = ("Every", "Each", "All", "No")
_PLURAL_SUBJECT = re.compile(r"^[A-Z][a-z]*s are ")


def sentence_form(sentence):
    """PREREG_Z18B §1: the form class of one training sentence, by its first word, else plural subject, else other."""
    first = sentence.split(" ", 1)[0]
    if first in FORMS:
        return first
    return "plural_subject" if _PLURAL_SUBJECT.match(sentence) else "other"


def trainforms(r_train):
    """Sentence forms of the Z18 reader training file. Field: the user message after 'Sentence: ' (z18_data.R_PROMPT)."""
    check_pin(r_train, R_TRAIN_SHA)
    c, all_are = Counter(), 0
    for line in Path(r_train).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        s = json.loads(line)["messages"][0]["content"].split("Sentence: ", 1)[1]
        form = sentence_form(s)
        c[form] += 1
        all_are += form == "All" and " are " in s
    return {"sentences": sum(c.values()), "forms": dict(sorted(c.items())), "All_with_are": all_are}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["generate"] and len(argv) == 3:
        rep = generate(argv[1], argv[2])
    elif argv[:1] == ["items"] and len(argv) == 5:
        rep = items(argv[1], argv[2], argv[3], argv[4])
    elif argv[:1] == ["gate"] and len(argv) == 4:
        rep = gate(argv[1], argv[2], argv[3])
    elif argv[:1] == ["trainforms"] and len(argv) == 2:
        rep = trainforms(argv[1])
    else:
        print(__doc__)
        return 2
    print(json.dumps({k: v for k, v in rep.items() if k not in ("files", "environment")}, indent=2))
    return 1 if rep.get("error") else 0      # Amendment 1: a failed generation is a failed step


if __name__ == "__main__":
    sys.exit(main())
