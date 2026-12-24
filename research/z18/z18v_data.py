"""Z18 stage 1 data (PREREG_Z18V.md §2, §3): the vocabulary writer V's training rows and test items, CPU only.

V reads all sentences of a problem and writes its inventory on ONE line (generation stops at a newline, as in z18_infer):
  "Predicates: name/arity, ... | Constants: c1, ... "   (sorted, canonical; "(none)" for no constants)
`to_inv_text` turns that line into B's two-line inventory (z18inv_data.inv_text), which the B reader then gets.

usage: z18v_data.py build SRC TOKDIR B_BUILD OUT
  SRC      the Z18 source directory (z18_data.checked paths)
  TOKDIR   directory with the Qwen3-1.7B tokenizer.json (pinned in z18inv_data.TOKENIZER_SHA)
  B_BUILD  Z18 B's build directory (items_inv_{proverh,folio}.jsonl): the identity check of the partner map
  OUT      output directory: v_train.jsonl, v_items_{proverh,folio}.jsonl, v_report.json
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_data as D          # noqa: E402
import z18_fol as F           # noqa: E402
import z18inv_data as ID      # noqa: E402
import z18v_items as VI       # noqa: E402

V_PROMPT = ("List the predicates with their arity and the constants needed to write these sentences in first-order logic.\n"
            "Sentences:\n{}")
v_line, parse_v_line, to_inv_text = VI.v_line, VI.parse_v_line, VI.inv_text   # the one definition (z18v_items, runs on the GPU host)


def v_prompt(sentences):
    return V_PROMPT.format("\n".join(s.strip() for s in sentences))


# ------------------------------------------------------------------------------------------------------------ training problems
def problem_sentences(src):
    """pid -> the problem's sentences from the source records, in source order (the Z18 rows keep a repeated sentence only under
    its first problem, so they cannot give whole problems). Same exclusions and pid numbering as z18inv_data.train_pairs."""
    pw_test_contexts = {r["context"].strip() for r in D.load_records(D.checked(src, D.BENCHES["pw"]))}
    folio_test_premises = set()
    for r in D.load_records(D.checked(src, D.BENCHES["folio"])):
        folio_test_premises.update(p.strip() for p in r["premises"])
    out = {}
    with open(D.checked(src, "proofwriter-dataset-V2020.12.3/OWA/depth-5/meta-train.jsonl"), encoding="utf-8") as f:
        for i, line in enumerate(f):
            r = json.loads(line)
            if r["theory"].strip() in pw_test_contexts:
                continue
            texts = [t["text"] for t in list(r["triples"].values()) + list(r["rules"].values())]
            texts += [q["question"] for q in r["questions"].values()]
            out[f"pw{i}"] = ("proofwriter", [t.strip() for t in texts])
    with open(D.checked(src, "FOLIO/data/v0.0/folio-train.jsonl"), encoding="utf-8") as f:
        for j, line in enumerate(f):
            r = json.loads(line)
            if any(p.strip() in folio_test_premises for p in r["premises"]):
                continue
            if len(r["premises"]) != len(r["premises-FOL"]):
                continue
            out[f"folio{j}"] = ("folio", [p.strip() for p in r["premises"]])
    return out


def v_train_rows(src):
    """-> (rows, report). One row per problem used by Z18 B (3,647), target = that problem's oracle inventory, in pid order."""
    pairs, problems, _ = ID.train_pairs(src)
    used = sorted({pid for _, _, _, pid in pairs}, key=lambda p: (p.rstrip("0123456789"), int(re.sub(r"\D", "", p))))
    sents = problem_sentences(src)
    rows, rep = [], {"problems": len(used), "by_source": {}, "empty_inventory": 0, "sentences": 0}
    for pid in used:
        source, texts = sents[pid]
        preds, consts, _ = ID.inventory(problems[pid])
        if not preds:
            rep["empty_inventory"] += 1
            continue
        rows.append(D.row(v_prompt(texts), v_line(preds, consts)))
        rep["by_source"][source] = rep["by_source"].get(source, 0) + 1
        rep["sentences"] += len(texts)
    rep["rows"] = len(rows)
    return rows, used, sents, rep


# ------------------------------------------------------------------------------------------------------------ test items
def v_items(src, bench, b_build):
    """-> items {id, sentences, statement, testable, partner, v_prompt}. partner = B-shuf's frozen derangement partner; checked
    against B's items (the partner's gold inventory text must equal the item's inv_shuf)."""
    items = ID.test_items(src, bench)
    b_lines = (Path(b_build) / f"items_inv_{bench}.jsonl").read_text(encoding="utf-8").splitlines()
    b_items = {r["id"]: r for r in (json.loads(x) for x in b_lines if x.strip())}
    records = D.load_records(D.checked(src, D.BENCHES[bench]))
    testable, invs = [], {}
    for i, r in enumerate(records):
        item, _ = D.read_test(bench, r, i)
        fols = list(r["nl2fol"].values()) + [r["conclusion_fol"]] if bench == "proverh" else list(r["premises-FOL"]) + [r["conclusion-FOL"]]
        preds, consts, fail = ID.inventory(fols)
        if fail == 0:
            testable.append(item["id"])
            invs[item["id"]] = (preds, consts)
    other = ID.derangement(testable, ID.SHUFFLE_SEED, lambda i: invs[i])
    out, mismatch = [], 0
    for it in items:
        partner = other.get(it["id"]) if it["testable"] else None
        if it["testable"]:
            mismatch += ID.inv_text(*invs[partner]) != b_items[it["id"]]["inv_shuf"]
            mismatch += it["inv"] != b_items[it["id"]]["inv"]
        out.append({"id": it["id"], "sentences": it["sentences"], "statement": it["statement"], "testable": it["testable"],
                    "partner": partner, "v_prompt": v_prompt(it["sentences"] + [it["statement"]])})
    if mismatch:
        raise SystemExit(f"{bench}: partner map differs from Z18 B's items in {mismatch} fields")
    return out


# ------------------------------------------------------------------------------------------------------------ disjointness
def norm(text):
    return re.sub(r"\s+", " ", text.strip().lower()).rstrip(".")


def disjointness(used, sents, src):
    """PREREG_Z18V §3 (coordinator fix b): overlap of V's training problems with the test items, by id and by normalised text."""
    train_ids = set(used)
    train_stories = {tuple(sorted(norm(s) for s in sents[p][1])) for p in used}
    train_sentences = {norm(s) for p in used for s in sents[p][1]}
    rep = {}
    for bench in ("proverh", "folio"):
        records = D.load_records(D.checked(src, D.BENCHES[bench]))
        ids, story_hits, sent_hits, sent_total = 0, 0, 0, 0
        for i, r in enumerate(records):
            item, _ = D.read_test(bench, r, i)
            ids += item["id"] in train_ids
            lines = item["sentences"] + [item["statement"]]
            story_hits += tuple(sorted(norm(s) for s in item["sentences"])) in train_stories
            sent_total += len(lines)
            sent_hits += sum(norm(s) in train_sentences for s in lines)
        rep[bench] = {"items": len(records), "id_overlap": ids, "story_overlap": story_hits,
                      "sentence_overlap": sent_hits, "sentences": sent_total}
    return rep


# ------------------------------------------------------------------------------------------------------------ build
def build(src, tokdir, b_build, out):
    from tokenizers import Tokenizer
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    tok_path = Path(tokdir) / "tokenizer.json"
    if ID.sha256(tok_path.read_bytes()).hexdigest() != ID.TOKENIZER_SHA:
        raise SystemExit("pin mismatch: tokenizer.json")
    tok = Tokenizer.from_file(str(tok_path))
    rows, used, sents, rep = v_train_rows(src)
    for r in rows:                                   # every target parses back to itself (format round trip)
        if parse_v_line(r["messages"][1]["content"]) is None:
            raise SystemExit("a V target does not parse")
    ID.dump(out / "v_train.jsonl", rows)
    rep["tokens"] = ID.token_stats(tok, rows)
    rep["disjointness"] = disjointness(used, sents, src)
    for bench in ("proverh", "folio"):
        items = v_items(src, bench, b_build)
        ID.dump(out / f"v_items_{bench}.jsonl", items)
        rep[f"v_prompt_tokens_{bench}"] = {"items": len(items),
                                           "mean": ID.prompt_mean(tok, [it["v_prompt"] for it in items if it["testable"]]),
                                           "longest": max(ID.chat_ids(tok, it["v_prompt"])[0] for it in items)}
    (out / "v_report.json").write_text(json.dumps(rep, indent=2, sort_keys=True), encoding="utf-8")
    return rep


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 5 or argv[0] != "build":
        raise SystemExit(__doc__)
    print(json.dumps(build(*argv[1:]), indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
