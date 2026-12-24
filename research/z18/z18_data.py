"""Z18 (PREREG_Z18.md §4, §8 step 3): training pairs and test items, by code. CPU, after Gate 0.

usage:
  z18_data.py train SRC OUT   -> OUT/r_train.jsonl (reader: sentence -> FOL), OUT/e_train.jsonl (end-to-end: context+question -> letter),
                                 OUT/data_report.json (counts, every drop with its reason, overlap checks, input hashes)
  z18_data.py smoke - OUT     -> OUT/smoke_train.jsonl (64 synthetic rows, both formats) and OUT/items_smoke.jsonl (4 synthetic items):
                                 the GPU smoke stage (z18_slot.sh smoke); no source file is read
  z18_data.py items SRC OUT   -> OUT/items_<bench>.jsonl (no gold labels; these go to the GPU host) and OUT/gold_<bench>.jsonl
                                 (id + gold label; these stay with the scorer). Benches: pronto, proverh, folio, pw, easy, medium.
Rows are {"messages": [user, assistant]}, the format of training_runtime.py. Every input file is checked against its pin first.
The test readers access only the fields PREREG §3 allows; test_z18.py checks it with a key-recording record.
"""
import json
import random
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_fol as F    # noqa: E402
import z18_split as S  # noqa: E402

PINS = {
    "proofwriter-dataset-V2020.12.3/OWA/depth-5/meta-train.jsonl": "d0501d29506159e9b59f3cb9dcff10b4eb44f4d94dd52f9ee0bf93e5054a262f",
    "FOLIO/data/v0.0/folio-train.jsonl": "008d34b750d31fa7f014e953228adf4db81ec34bbda9e7f67c96c60438d1e6b2",
    "FOLIO/data/v0.0/folio-validation.jsonl": "6922c988ef10987bd6545568ee8e63e897af80994591fa20539767da58f8e3d1",
    "Logic-LLM/data/ProntoQA/dev.json": "2d2e9d0adbef05cd66b51d11516b8fb3d3fb2cbc1664867d1123a000f7b11a5f",
    "Logic-LLM/data/ProofWriter/test.json": "ecb47ebdada00671e029bcd7a2fb41bfecf2a216f53b075b77816e46d6615698",
    "ProverQA/dev/hard.json": "79428ef614d43729ce82e4d065055fdc6a39abad0f20cb226c5288fc315468e4",
    "ProverQA/dev/easy.json": "b38f8da5207e29bee19a6db1093f0b2a44d50402c9a4c86bec9f3aa41c606d7f",
    "ProverQA/dev/medium.json": "053210391c40a46e3f126a3ef54067659232cbc02204a6fdbe09df32a396c61e",
}
BENCHES = {"pronto": "Logic-LLM/data/ProntoQA/dev.json", "proverh": "ProverQA/dev/hard.json",
           "folio": "FOLIO/data/v0.0/folio-validation.jsonl", "pw": "Logic-LLM/data/ProofWriter/test.json",
           "easy": "ProverQA/dev/easy.json", "medium": "ProverQA/dev/medium.json"}
DATA_SEED = 18          # the same training data for every seed; seeds vary training only
E_PW_SAMPLE = 15_000    # PREREG §10: the 4B's count of ProofWriter questions
R_PROMPT = "Write this sentence as one first-order logic formula.\nSentence: {}"
E_PROMPT = "Context:\n{}\n\nQuestion: {}\n\nOptions:\n{}\n\nAnswer with the letter of the correct option only."
Q_UNKNOWN = "Based on the above information, is the following statement true, false, or unknown? {}"
Q_UNCERTAIN = "Based on the above information, is the following statement true, false, or uncertain? {}"
OPT_UNKNOWN = ["A) True", "B) False", "C) Unknown"]
OPT_UNCERTAIN = ["A) True", "B) False", "C) Uncertain"]
WORD = {"true": "True", "false": "False", "unknown": "Uncertain", "uncertain": "Uncertain"}


def checked(src, rel):
    path = Path(src) / rel
    got = sha256(path.read_bytes()).hexdigest()
    if got != PINS[rel]:
        raise SystemExit(f"pin mismatch: {rel}")
    return path


def row(user, assistant):
    return {"messages": [{"role": "user", "content": user}, {"role": "assistant", "content": assistant}]}


def e_user(context, question, options):
    return E_PROMPT.format(context, question, "\n".join(options))


def option_words(options):
    """['A) True', ...] -> {'A': 'True', ...} with Unknown and Uncertain both 'Uncertain'."""
    out = {}
    for o in options:
        letter, _, word = o.partition(")")
        out[letter.strip()] = WORD[word.strip().lower()]
    return out


# ------------------------------------------------------------------------------------------------------------- test readers
def read_test(bench, record, index):
    """One test record -> (item without gold, gold). Only the fields PREREG §3 allows are accessed."""
    if bench == "folio":
        premises, conclusion = record["premises"], record["conclusion"]
        item = {"id": f"folio_val_{index}", "sentences": S.sentences(premises), "statement": conclusion.strip(),
                "e_user": e_user(" ".join(p.strip() for p in premises), Q_UNCERTAIN.format(conclusion.strip()), OPT_UNCERTAIN),
                "letters": option_words(OPT_UNCERTAIN)}
        return item, WORD[record["label"].strip().lower()]
    rid, context, question, options = record["id"], record["context"], record["question"], record["options"]
    item = {"id": rid, "sentences": S.sentences(context), "statement": S.statement(question),
            "e_user": e_user(context, question, options), "letters": option_words(options)}
    return item, option_words(options)[record["answer"].strip()]


def load_records(path):
    text = Path(path).read_text(encoding="utf-8")
    if str(path).endswith(".jsonl"):
        return [json.loads(x) for x in text.splitlines() if x.strip()]
    return json.loads(text)


def build_items(src, out):
    report = {}
    for bench, rel in BENCHES.items():
        records = load_records(checked(src, rel))
        with open(out / f"items_{bench}.jsonl", "w", encoding="utf-8") as fi, open(out / f"gold_{bench}.jsonl", "w", encoding="utf-8") as fg:
            labels = Counter()
            for i, r in enumerate(records):
                item, gold = read_test(bench, r, i)
                fi.write(json.dumps(item, ensure_ascii=False) + "\n")
                fg.write(json.dumps({"id": item["id"], "gold": gold}) + "\n")
                labels[gold] += 1
        report[bench] = {"n": len(records), "gold": dict(labels), "sha256": PINS[rel]}
    (out / "items_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


# ------------------------------------------------------------------------------------------------------------- training
def build_train(src, out):
    rep = {"inputs": {}, "dropped": Counter(), "pairs": {}}
    pw_test_contexts = {r["context"].strip() for r in load_records(checked(src, BENCHES["pw"]))}
    folio_test_premises = set()
    for r in load_records(checked(src, BENCHES["folio"])):
        folio_test_premises.update(p.strip() for p in r["premises"])
    rep["inputs"] = {k: v for k, v in PINS.items() if "dev/" not in k and "ProntoQA" not in k}

    r_pairs, conflicts, e_pw = {}, set(), []

    def add(text, fol, source):
        text = text.strip()
        if text in r_pairs and r_pairs[text][0] != fol:
            conflicts.add(text)
        r_pairs.setdefault(text, (fol, source))

    theories = overlap = 0
    with open(checked(src, "proofwriter-dataset-V2020.12.3/OWA/depth-5/meta-train.jsonl"), encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            theories += 1
            if r["theory"].strip() in pw_test_contexts:
                overlap += 1
                continue
            for t in list(r["triples"].values()) + list(r["rules"].values()):
                add(t["text"], F.pw_formula(t["representation"]), "proofwriter")
            for q in r["questions"].values():
                add(q["question"], F.pw_formula(q["representation"]), "proofwriter")
                letter = {True: "A", False: "B", "Unknown": "C"}[q["answer"]]
                e_pw.append(row(e_user(r["theory"], Q_UNKNOWN.format(q["question"]), OPT_UNKNOWN), letter))
    rep["proofwriter_theories"] = theories
    rep["proofwriter_theories_equal_to_a_T-PW_context"] = overlap

    e_folio, folio_examples = [], 0
    with open(checked(src, "FOLIO/data/v0.0/folio-train.jsonl"), encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            folio_examples += 1
            if any(p.strip() in folio_test_premises for p in r["premises"]):
                rep["dropped"]["folio_example_shares_a_T-FOLIO_premise"] += 1
                continue
            letter = {"True": "A", "False": "B", "Unknown": "C"}[r["label"]]
            e_folio.append(row(e_user(" ".join(p.strip() for p in r["premises"]), Q_UNCERTAIN.format(r["conclusion"].strip()),
                                      OPT_UNCERTAIN), letter))
            if len(r["premises"]) != len(r["premises-FOL"]):
                rep["dropped"]["folio_example_premise_count_differs_from_fol_count"] += 1
                continue
            for text, fol in zip(r["premises"], r["premises-FOL"]):
                try:
                    add(text, F.folio_formula(fol), "folio")
                except F.Failure:
                    rep["dropped"]["folio_premise_unnormalized"] += 1
    rep["folio_examples"] = folio_examples
    for text in conflicts:
        del r_pairs[text]
    rep["dropped"]["sentence_with_two_different_targets"] = len(conflicts)

    rng = random.Random(DATA_SEED)
    r_rows = [row(R_PROMPT.format(t), fol) for t, (fol, _) in sorted(r_pairs.items())]
    rng.shuffle(r_rows)
    e_rows = rng.sample(e_pw, min(E_PW_SAMPLE, len(e_pw))) + e_folio
    rng.shuffle(e_rows)
    sources = Counter(src_ for _, src_ in r_pairs.values())
    rep["pairs"] = {"r_rows": len(r_rows), "r_by_source": dict(sources), "e_rows": len(e_rows),
                    "e_proofwriter_sampled": min(E_PW_SAMPLE, len(e_pw)), "e_proofwriter_available": len(e_pw), "e_folio": len(e_folio)}
    for name, rows in (("r_train.jsonl", r_rows), ("e_train.jsonl", e_rows)):
        data = "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows)
        (out / name).write_text(data, encoding="utf-8")
        rep["pairs"][name + "_sha256"] = sha256(data.encode("utf-8")).hexdigest()
    rep["dropped"] = dict(rep["dropped"])
    (out / "data_report.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
    return rep


def build_smoke(out):
    """Synthetic sentences only (names and words made up here), for the GPU smoke stage."""
    rng = random.Random(DATA_SEED)
    names, kinds, props = ["Tom", "Ann", "Max", "Eva"], ["cat", "dog", "bird", "fish"], ["red", "big", "calm", "fast"]
    rows = []
    for _ in range(48):
        n, k, p = rng.choice(names), rng.choice(kinds), rng.choice(props)
        rows.append(rng.choice([row(R_PROMPT.format(f"{n} is a {k}."), f"{k}({n.lower()})"),
                                row(R_PROMPT.format(f"All {k}s are {p}."), f"∀x ({k}(x) → {p}(x))"),
                                row(R_PROMPT.format(f"{n} is not {p}."), f"¬{p}({n.lower()})")]))
    for _ in range(16):
        n, k, p = rng.choice(names), rng.choice(kinds), rng.choice(props)
        ctx = f"{n} is a {k}. All {k}s are {p}."
        rows.append(row(e_user(ctx, Q_UNCERTAIN.format(f"{n} is {p}."), OPT_UNCERTAIN), "A"))
    (out / "smoke_train.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
    items = []
    for i, (n, k, p) in enumerate([("Tom", "cat", "red"), ("Ann", "dog", "big"), ("Max", "bird", "calm"), ("Eva", "fish", "fast")]):
        ctx = f"{n} is a {k}. All {k}s are {p}."
        items.append({"id": f"smoke{i}", "sentences": S.sentences(ctx), "statement": f"{n} is {p}.",
                      "e_user": e_user(ctx, Q_UNCERTAIN.format(f"{n} is {p}."), OPT_UNCERTAIN), "letters": option_words(OPT_UNCERTAIN)})
    (out / "items_smoke.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in items), encoding="utf-8")
    return {"smoke_rows": len(rows), "smoke_items": len(items)}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 3 or argv[0] not in ("train", "items", "smoke"):
        raise SystemExit(__doc__)
    out = Path(argv[2])
    out.mkdir(parents=True, exist_ok=True)
    rep = {"train": lambda: build_train(argv[1], out), "items": lambda: build_items(argv[1], out),
           "smoke": lambda: build_smoke(out)}[argv[0]]()
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
