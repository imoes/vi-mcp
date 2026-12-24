"""Z18FT items F (PREREG_Z18FT.md §2), CPU: 500 fresh three-option items from the ProverQA train file, in the dev format.

No item text is printed or logged: the report holds counts and hashes only (the blind-set rule, PREREG_Z18FT §2).

usage: z18ft_data.py build DATA_DIR TRAIN_FILES OUT
  DATA_DIR     the Z18 data directory: src/ProverQA/train/provergen-5000.json (SRC_PIN), src/ProverQA/dev/{medium,hard}.json
               (z18_data.PINS), src/ProverGen/logic_data/icl_examples/ProverGen.json (z18cot_data.TEMPLATE_PINS)
  TRAIN_FILES  comma-separated NAME=PATH of the training row files of B, K, R1.7 and V (pinned in TRAIN_PINS)
  OUT          -> records_ft.json (dev format WITH the answer: stays on the CPU host), gold_ft.jsonl (stays on the CPU host),
                  items_ft.jsonl (z18_data.read_test format, no gold), v_items_ft.jsonl (V and W items, no gold),
                  cot_items_ft.jsonl (C's prompts, no gold), ft_report.json (counts and hashes only)

The rule, in this order (PREREG_Z18FT §2):
  1. The pool is every record whose instruction ends with the three options "A) True / B) False / C) Uncertain" (THREE_TAIL).
  2. Each pool record is parsed (parse_record). A record that does not parse is rejected with a named class and never repaired.
     If more than REJECT_SHARE of the pool is rejected, the build stops.
  3. A parsed record whose context sentences or statement equal, exactly or nearly, a line of any reference is excluded from the
     pool (counted per reference, split into exact and near). References: the training rows of B, K, R1.7 and V (z18fb_data.train_sentences); the dev items
     of ProverQA medium and hard (sentences and statement, z18_data.read_test); the two pinned CoT templates (their demonstration
     contexts, statements and reasoning). Exact = z18v_data.norm, near = z18fb_data.loose: the thresholds of Z18FB.
  4. N items are drawn with random.Random(SEED).sample from the remaining pool, sorted by record index; then sorted by index.
     Fewer than N remaining stops the build.
  5. The overlap of F with every reference is counted again on the drawn items (must be 0 exact and 0 near; a gate condition).
"""
import json
import random
import re
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_data as D          # noqa: E402
import z18_split as SP        # noqa: E402
import z18cot_data as CD      # noqa: E402
import z18fb_data as FB       # noqa: E402
import z18inv_data as ID      # noqa: E402
import z18v_data as VD        # noqa: E402

SRC_REL = "ProverQA/train/provergen-5000.json"
SRC_PIN = "c5895d323f88c456cededb28b0935155a61dc9b3d3f573addf4200d552abdc46"
SPLIT_PIN = "8c11d6316dfeb81c5ff6802f19a6705c7bff40832dd4bd01dffd5a550e28eb88"       # z18_split.py, unchanged since Z18
TRAIN_PINS = {"B": "fcfc0ba7ae2f553a5410927b12a305ffd6ecef5b75f3c3647ddb73e06d0e1581",
              "K": "b5f1f4b1bcd7d4fbe639ccd9d59fcf6853e9f24d64e18be6e2cf6a55e35469c6",
              "R": "56594eedbcacd78ce54ee2adc04ea22c4807ef6930b0b76bbf74d8b564e1f545",
              "V": "52557e84c99c0e74236f320586a6ebc8e64b1dc63ce7815271f1fbb700d0f423"}   # PREREG_Z18FB §2 table
DEV = {"dev_medium": ("medium", "ProverQA/dev/medium.json"), "dev_hard": ("proverh", "ProverQA/dev/hard.json")}
SEED = 20261222
N = 500
REJECT_SHARE = 0.01
BENCH = "ft"
C_TEMPLATE = "medium_CoT"          # F has no level; C gets the medium template, as in the Z18COT comparison
ID_FMT = "pg5000_{:04d}"
OPTIONS = list(D.OPT_UNCERTAIN)    # ["A) True", "B) False", "C) Uncertain"], as in every dev record
THREE_TAIL = "\n\nOptions:\n" + "\n".join(OPTIONS) + "\n"
STEM = D.Q_UNCERTAIN.format("")    # "Based on the above information, is the following statement true, false, or uncertain? "
_INSTR = re.compile(r"(?s)Context:\n(?P<context>.*)\n\nQuestion: (?P<question>.*)\n\nOptions:\n(?P<options>.*)")
_GOLD = re.compile(r"correct option is: ([ABC])\.")
REJECT_CLASSES = ("markers", "options", "question", "context", "gold_missing", "gold_conflict")


# ------------------------------------------------------------------------------------------------------------ parsing
def is_three_option(rec):
    return isinstance(rec.get("instruction"), str) and rec["instruction"].endswith(THREE_TAIL)


def parse_record(rec, index):
    """One train record -> (dev-format record, None) or (None, reject class). Pure; never repairs a record.

    Dev format: {"id", "context", "question", "options", "answer"} with answer the option letter, as in ProverQA dev."""
    t = rec["instruction"]
    if not t.startswith("Context:\n") or t.count("\n\nQuestion: ") != 1 or t.count("\n\nOptions:\n") != 1:
        return None, "markers"
    m = _INSTR.fullmatch(t)
    if not m:
        return None, "markers"
    if m.group("options").rstrip("\n").split("\n") != OPTIONS:
        return None, "options"
    q = m.group("question")
    if not q.startswith(STEM) or q.count("?") != 1 or not q[len(STEM):].strip():
        return None, "question"
    ctx = m.group("context")
    if not ctx.strip() or "\n\n" in ctx or not SP.sentences(ctx):
        return None, "context"
    letters = _GOLD.findall(rec.get("output") or "")
    if not letters:
        return None, "gold_missing"
    letter = letters[-1]
    try:
        js = json.loads(rec["output"])
    except (TypeError, ValueError):
        js = None                                       # the phrase decides; a JSON form, when it loads, must agree
    if isinstance(js, dict) and "answer" in js and str(js["answer"]).strip() != letter:
        return None, "gold_conflict"
    return {"id": ID_FMT.format(index), "context": ctx, "question": q, "options": list(OPTIONS), "answer": letter}, None


def item_lines(rec):
    """The lines a reader sees: the context sentences and the statement (z18_split, unchanged)."""
    return SP.sentences(rec["context"]) + [SP.statement(rec["question"])]


# ------------------------------------------------------------------------------------------------------------ references
def template_lines(text):
    """The demonstration lines of a CoT template: each block's context sentences, statement and reasoning sentences."""
    lines, blocks = [], 0
    for m in re.finditer(r"(?s)Context:\n(.*?)\n\nQuestion: (.*?)\n\nOptions:", text):
        if "[[CONTEXT]]" in m.group(1):
            continue                                    # the slot for the test item, not a demonstration
        blocks += 1
        lines += SP.sentences(m.group(1)) + [SP.statement(m.group(2))]
    for m in re.finditer(r'"reasoning":\s*"(.*?)",\s*\n', text):
        lines += SP.sentences(m.group(1))
    return lines, blocks


def keysets(lines):
    return {"exact": {VD.norm(s) for s in lines}, "near": {FB.loose(s) for s in lines}, "lines": len(lines)}


def hits(lines, ref):
    """-> (exact line hits, near line hits) of `lines` against one reference's key sets."""
    return sum(VD.norm(s) in ref["exact"] for s in lines), sum(FB.loose(s) in ref["near"] for s in lines)


# ------------------------------------------------------------------------------------------------------------ the rule
def select(train_records, refs, seed=SEED, n=N, reject_share=REJECT_SHARE):
    """Steps 1-4 of the module rule. Pure. -> (F records sorted by index, report). Raises SystemExit on a stop condition."""
    pool = [(i, r) for i, r in enumerate(train_records) if is_three_option(r)]
    rejected, excluded, parsed = Counter(), Counter(), []
    for i, r in pool:
        rec, why = parse_record(r, i)
        if rec is None:
            rejected[why] += 1
            continue
        lines = item_lines(rec)
        hit_refs = []
        for name, ref in refs.items():
            ex, ne = hits(lines, ref)
            if ex or ne:
                hit_refs.append(name)
                excluded[f"{name}:exact"] += bool(ex)       # records with at least one exact line hit
                excluded[f"{name}:near"] += bool(ne)        # records with at least one near line hit
                excluded[f"{name}:any"] += 1
        if hit_refs:
            excluded["any"] += 1
            continue
        parsed.append((i, rec))
    rep = {"records": len(train_records), "pool_three_option": len(pool), "rejected": dict(rejected),
           "rejected_total": sum(rejected.values()), "reject_limit": int(reject_share * len(pool)),
           "excluded_by_overlap": dict(excluded), "eligible": len(parsed), "seed": seed, "n": n}
    if rep["rejected_total"] > rep["reject_limit"]:
        raise SystemExit(f"STOP: {rep['rejected_total']} rejections > {rep['reject_limit']} ({reject_share:.0%} of the pool)")
    if len(parsed) < n:
        raise SystemExit(f"STOP: {len(parsed)} eligible records < N = {n}")
    eligible = sorted(parsed, key=lambda x: x[0])
    drawn = sorted(random.Random(seed).sample(eligible, n), key=lambda x: x[0])
    return [rec for _, rec in drawn], rep


def overlap_on_f(records, refs, train_rows):
    """Step 5: the overlap of the drawn items with every reference (gate: 0 exact and 0 near each)."""
    out = {}
    items = [{"sentences": SP.sentences(r["context"]), "statement": SP.statement(r["question"])} for r in records]
    for name, rows in train_rows.items():
        out[name] = FB.overlap(items, rows)            # the Z18FB function, unchanged
    for name, ref in refs.items():
        if name in train_rows:
            continue
        lines = [s for r in records for s in item_lines(r)]
        ex, ne = hits(lines, ref)
        out[name] = {"test_lines": len(lines), "exact_line_hits": ex, "near_line_hits": ne, "reference_lines": ref["lines"]}
    return out


# ------------------------------------------------------------------------------------------------------------ outputs
def v_items(records):
    """V and W items as z18fb_data writes them. No FOL exists, so every item is testable; the partner is a seeded derangement
    over the ids (z18inv_data.derangement, SHUFFLE_SEED), needed only because z18v_items.build writes a W-other file. W-other is
    not run (PREREG_Z18FT §3)."""
    ids = [r["id"] for r in records]
    partner = ID.derangement(ids, ID.SHUFFLE_SEED)
    out = []
    for r in records:
        sents, stmt = SP.sentences(r["context"]), SP.statement(r["question"])
        out.append({"id": r["id"], "sentences": sents, "statement": stmt, "testable": True, "partner": partner[r["id"]],
                    "v_prompt": VD.v_prompt(sents + [stmt])})
    return out


def write_jsonl(path, rows):
    Path(path).write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")


def file_sha(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def build_from(train_records, dev_records, templates, train_rows, out, seed=SEED, n=N):
    """The whole build from loaded inputs (pure apart from writing OUT). dev_records: {name: (bench, records)};
    templates: {key: text}; train_rows: {name: rows}."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    refs = {name: keysets([s for r in rows for s in FB.train_sentences(r)]) for name, rows in train_rows.items()}
    for name, (bench, recs) in dev_records.items():
        lines = []
        for i, r in enumerate(recs):
            item, _ = D.read_test(bench, r, i)
            lines += item["sentences"] + [item["statement"]]
        refs[name] = keysets(lines)
    tpl_blocks = {}
    for key, text in templates.items():
        lines, blocks = template_lines(text)
        if blocks == 0:
            raise SystemExit(f"STOP: no demonstration block found in template {key}")
        tpl_blocks[key] = blocks
        refs[f"template_{key}"] = keysets(lines)
    records, rep = select(train_records, refs, seed, n)
    items, gold = [], []
    for i, r in enumerate(records):
        item, g = D.read_test("medium", r, i)          # the ProverQA reader (any non-FOLIO bench reads the same fields)
        items.append(item)
        gold.append({"id": item["id"], "gold": g})
    (out / "records_ft.json").write_text(json.dumps(records, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    write_jsonl(out / "gold_ft.jsonl", gold)
    write_jsonl(out / "items_ft.jsonl", items)
    write_jsonl(out / f"v_items_{BENCH}.jsonl", v_items(records))
    write_jsonl(out / "cot_items_ft.jsonl", [{"id": r["id"], "messages": CD.messages(templates[C_TEMPLATE], r)} for r in records])
    rep.update({"labels": dict(sorted(Counter(g["gold"] for g in gold).items())),
                "lines": sum(len(it["sentences"]) + 1 for it in items),
                "template_blocks": tpl_blocks, "c_template": C_TEMPLATE,
                "reference_lines": {k: v["lines"] for k, v in refs.items()},
                "overlap_on_f": overlap_on_f(records, refs, train_rows),
                "outputs_sha256": {p.name: file_sha(p) for p in sorted(out.iterdir())
                                   if p.is_file() and p.name != "ft_report.json"}})
    rep["overlap_zero"] = all(v["exact_line_hits"] == 0 and v["near_line_hits"] == 0 for v in rep["overlap_on_f"].values())
    return rep


def build(data, train_files, out):
    data = Path(data)
    src = data / "src"
    if file_sha(src / SRC_REL) != SRC_PIN:
        raise SystemExit("pin mismatch: provergen-5000.json")
    if file_sha(Path(SP.__file__)) != SPLIT_PIN:
        raise SystemExit("pin mismatch: z18_split.py")
    train_records = json.loads((src / SRC_REL).read_text(encoding="utf-8"))
    dev = {name: (bench, D.load_records(D.checked(src, rel))) for name, (bench, rel) in DEV.items()}
    templates = CD.templates(src)                       # raises on a template pin mismatch
    train_rows, train_sha = {}, {}
    for spec in train_files.split(","):
        name, path = spec.split("=", 1)
        train_sha[name] = file_sha(path)
        if train_sha[name] != TRAIN_PINS.get(name):
            raise SystemExit(f"pin mismatch: training file {name}")
        train_rows[name] = [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
    if sorted(train_rows) != sorted(TRAIN_PINS):
        raise SystemExit(f"training files must be exactly {sorted(TRAIN_PINS)}")
    rep = build_from(train_records, dev, templates, train_rows, out)
    rep["pins"] = {"source_sha256": SRC_PIN, "z18_split_sha256": SPLIT_PIN, "train_sha256": train_sha,
                   "dev_sha256": {name: D.PINS[rel] for name, (_, rel) in DEV.items()}, "template_sha256": dict(CD.TEMPLATE_PINS)}
    (Path(out) / "ft_report.json").write_text(json.dumps(rep, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return rep


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 4 or argv[0] != "build":
        raise SystemExit(__doc__)
    rep = build(*argv[1:])
    print(json.dumps({k: rep[k] for k in ("records", "pool_three_option", "rejected", "excluded_by_overlap", "eligible", "n",
                                          "labels", "overlap_zero")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
