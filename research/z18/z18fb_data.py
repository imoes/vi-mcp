"""Z18 step 2 (PREREG_Z18FB.md §2, §3, §9) data, CPU only: V items for ProverQA medium and the training-overlap count.

No item text is printed or logged: the report holds counts and hashes only (the blind-set rule, PREREG_Z18FB §2).

usage: z18fb_data.py build SRC TOKDIR TRAIN_FILES OUT
  SRC          the Z18 source directory (z18_data.checked paths; medium.json is pinned in z18_data.PINS)
  TOKDIR       directory with the Qwen3-1.7B tokenizer.json (pinned in z18inv_data.TOKENIZER_SHA)
  TRAIN_FILES  comma-separated NAME=PATH of training row files to count against medium, e.g. B=b_train.jsonl,K=k_train.jsonl
  OUT          output directory: v_items_medium.jsonl, fb_report.json

Items: one per medium record, in source order: {id, sentences, statement, testable, partner, v_prompt}, as z18v_data.v_items
writes them for hard. testable = every gold FOL line of the record normalises (z18inv_data.inventory, the same rule as Z18 B and
Z18V); partner = the frozen derangement (z18inv_data.derangement, SHUFFLE_SEED 1818) over the testable ids, skipping a partner with
the same gold inventory. There is no Z18 B item file for medium, so the partner map has no second check here; its test is the
derangement's own property (never itself, never the same inventory).
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_data as D          # noqa: E402
import z18inv_data as ID      # noqa: E402
import z18v_data as VD        # noqa: E402

BENCH = "medium"
PROVERQA = ("proverh", "medium", "easy")     # same record format: nl2fol + conclusion_fol


def fols_of(bench, record):
    if bench not in PROVERQA:
        raise ValueError(f"not a ProverQA bench: {bench}")
    return list(record["nl2fol"].values()) + [record["conclusion_fol"]]


def items_from_records(bench, records):
    """-> items in record order (pure: the records are given)."""
    rows, invs, testable = [], {}, []
    for i, r in enumerate(records):
        item, _ = D.read_test(bench, r, i)
        preds, consts, fail = ID.inventory(fols_of(bench, r))
        rows.append(item)
        if fail == 0:
            testable.append(item["id"])
            invs[item["id"]] = (preds, consts)
    other = ID.derangement(testable, ID.SHUFFLE_SEED, lambda k: invs[k])
    out = []
    for it in rows:
        ok = it["id"] in invs
        out.append({"id": it["id"], "sentences": it["sentences"], "statement": it["statement"], "testable": ok,
                    "partner": other.get(it["id"]) if ok else None,
                    "v_prompt": VD.v_prompt(it["sentences"] + [it["statement"]])})
    return out


def fb_items(src, bench=BENCH):
    return items_from_records(bench, D.load_records(D.checked(src, D.BENCHES[bench])))


# ------------------------------------------------------------------------------------------------------------ overlap
def loose(text):
    """Near-duplicate key: lower case, letters and digits only (drops spaces, punctuation and the final full stop)."""
    return re.sub(r"[^0-9a-z]", "", text.lower())


def train_sentences(row):
    """The sentences a training row shows the model. Reader rows (B, K, R): the text after the last 'Sentence: '. V rows: the
    lines after 'Sentences:'."""
    user = row["messages"][0]["content"]
    if "\nSentences:\n" in user:
        return [s for s in user.split("\nSentences:\n", 1)[1].split("\n") if s.strip()]
    if "Sentence: " in user:
        return [user.rsplit("Sentence: ", 1)[1]]
    raise ValueError("a training row without a sentence field")


def overlap(items, rows):
    """Exact (z18v_data.norm) and near (loose) overlap of a training file's sentences with the items' lines; counts only."""
    exact = {VD.norm(s) for r in rows for s in train_sentences(r)}
    near = {loose(s) for r in rows for s in train_sentences(r)}
    lines = [s for it in items for s in it["sentences"] + [it["statement"]]]
    hit_items_exact = sum(1 for it in items if any(VD.norm(s) in exact for s in it["sentences"] + [it["statement"]]))
    return {"train_rows": len(rows), "train_sentences_distinct": len(exact), "test_lines": len(lines),
            "exact_line_hits": sum(VD.norm(s) in exact for s in lines), "near_line_hits": sum(loose(s) in near for s in lines),
            "items_with_exact_hit": hit_items_exact}


# ------------------------------------------------------------------------------------------------------------ build
def build(src, tokdir, train_files, out):
    from tokenizers import Tokenizer
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    tok_path = Path(tokdir) / "tokenizer.json"
    if ID.sha256(tok_path.read_bytes()).hexdigest() != ID.TOKENIZER_SHA:
        raise SystemExit("pin mismatch: tokenizer.json")
    tok = Tokenizer.from_file(str(tok_path))
    items = fb_items(src)
    ID.dump(out / f"v_items_{BENCH}.jsonl", items)
    rep = {"bench": BENCH, "source_sha256": D.PINS[D.BENCHES[BENCH]], "items": len(items),
           "testable": sum(it["testable"] for it in items),
           "partner_none": sum(1 for it in items if it["testable"] and it["partner"] is None),
           "v_prompt_tokens": {"mean": ID.prompt_mean(tok, [it["v_prompt"] for it in items if it["testable"]]),
                               "longest": max(ID.chat_ids(tok, it["v_prompt"])[0] for it in items)},
           "overlap": {}}
    for spec in train_files.split(","):
        name, path = spec.split("=", 1)
        rows = [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]
        rep["overlap"][name] = dict(overlap(items, rows), file_sha256=ID.sha256(Path(path).read_bytes()).hexdigest())
    (out / "fb_report.json").write_text(json.dumps(rep, indent=2, sort_keys=True), encoding="utf-8")
    return rep


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 5 or argv[0] != "build":
        raise SystemExit(__doc__)
    print(json.dumps(build(*argv[1:]), indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
