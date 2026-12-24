"""Z18 step B (PREREG_Z18INV.md): the inventory rows, the test prompts and the pre-freeze checks, by code. CPU only.

usage:
  z18inv_data.py build SRC RELEASE TOKDIR OUT
    SRC      the Z18 source directory (pinned files of z18_data.PINS)
    RELEASE  the corrected FOLIO release file dataset_rawpairs.jsonl (pinned below), for the C-c split check
    TOKDIR   a directory with the Qwen3 tokenizer.json, for the token counts (pinned below)
    OUT      -> b_train.jsonl, k_train.jsonl (training rows of arms B and K),
                items_inv_proverh.jsonl, items_inv_folio.jsonl (test items with own and shuffled inventory, no gold label),
                inv_report.json (coverage, testable counts, budget, split check, hashes; every gate with its verdict)

The inventory of a problem is the set of predicate/arity and constants in its gold FOL, in canonical names (z18_fol.canon).
B rows are the Z18 reader rows (z18_data.build_train, the same rows in the same order) with their own problem's inventory;
K rows the same rows with the inventory of another problem of the same source (a seeded single-cycle derangement).
Exit 0 if every gate holds, 3 if a gate fails (the report says which).
"""
import json
import random
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_data as D   # noqa: E402
import z18_fol as F    # noqa: E402
import z18_split as S  # noqa: E402

INV_PROMPT = "Use only these predicates and constants.\n{}\nWrite this sentence as one first-order logic formula.\nSentence: {}"
SHUFFLE_SEED = 1818
COVERAGE_FLOOR = 0.90          # PREREG §2
TESTABLE_FLOOR = 400           # PREREG §4, of 500 ProverQA-hard items
LONG_ROW_FACTOR = 1.5          # PREREG §7: longest row above 1.5 x the longest Z18 row -> the shortening rule on the 3070
Z18_EPOCHS = 3
Z18_TOK_PER_S = 1238.0         # measured, PREREG §7 (3.384 M tokens / 2,734 s)
Z18_INFER_S = 480.0            # measured mean of 490/472/478 s for 24,664 sentences, PREREG §7
RELEASE_SHA = "9265b6d30f78e73d"            # prefix of the C-b pin (RESULT_Z18C2)
TOKENIZER_SHA = "aeb13307a71acd8fe81861d94ad54ab689df773318809eed3cbe794b4492dae4"   # Qwen/Qwen3-1.7B tokenizer.json
NO_CONSTANTS = "(none)"


# ---------------------------------------------------------------------------------------------------------------- inventory
def names(fol_text):
    """One canonical FOL line -> (predicates {(name, arity)}, constants {name}). Raises F.Failure if it does not parse."""
    node = F.parse(fol_text)
    return F.predicates(node), F.constants(node)


def inventory(fol_texts):
    """Gold FOL lines (raw) -> (predicates, constants, failures). Each line goes through z18_fol.folio_formula first."""
    preds, consts, failures = set(), set(), 0
    for t in fol_texts:
        try:
            p, c = names(F.folio_formula(t))
        except F.Failure:
            failures += 1
            continue
        preds |= p
        consts |= c
    return frozenset(preds), frozenset(consts), failures


def inv_text(preds, consts):
    p = ", ".join(f"{n}/{a}" for n, a in sorted(preds))
    c = ", ".join(sorted(consts)) or NO_CONSTANTS
    return f"Predicates: {p}\nConstants: {c}"


def covered(fol_text, preds, consts):
    """Every predicate/arity and constant of the target is in the inventory."""
    p, c = names(fol_text)
    return p <= preds and c <= consts


def derangement(keys, seed, inv_of=None):
    """A seeded single cycle over sorted keys: key -> another key, never itself (needs at least two keys).

    With inv_of, a partner whose inventory equals the key's own is skipped: the next key along the cycle is taken, so a shuffled
    inventory always differs from the own one (problems of the same FOLIO story share one). A key whose every partner has its
    inventory maps to None.
    """
    order = sorted(keys)
    random.Random(seed).shuffle(order)
    n = len(order)
    if n < 2:
        return {}
    out = {}
    for i, k in enumerate(order):
        j = (i + 1) % n
        while inv_of is not None and j != i and inv_of(order[j]) == inv_of(k):
            j = (j + 1) % n
        out[k] = order[j] if j != i else None
    return out


# ---------------------------------------------------------------------------------------------------------------- training
def train_pairs(src):
    """Mirror of z18_data.build_train's reader pairs, with each sentence's first problem.

    Returns (pairs, problems, report): pairs = [(text, fol, source, pid)] in the Z18 row order; problems = pid -> list of raw FOL.
    ProofWriter targets are already canonical (z18_fol.pw_formula); they enter the inventory unchanged.
    """
    rep = Counter()
    pw_test_contexts = {r["context"].strip() for r in D.load_records(D.checked(src, D.BENCHES["pw"]))}
    folio_test_premises = set()
    for r in D.load_records(D.checked(src, D.BENCHES["folio"])):
        folio_test_premises.update(p.strip() for p in r["premises"])

    r_pairs, conflicts, problems, seen_in = {}, set(), {}, Counter()

    def add(text, fol, source, pid):
        text = text.strip()
        seen_in[text] += 1
        if text in r_pairs and r_pairs[text][0] != fol:
            conflicts.add(text)
        r_pairs.setdefault(text, (fol, source, pid))

    with open(D.checked(src, "proofwriter-dataset-V2020.12.3/OWA/depth-5/meta-train.jsonl"), encoding="utf-8") as f:
        for i, line in enumerate(f):
            r = json.loads(line)
            if r["theory"].strip() in pw_test_contexts:
                continue
            pid = f"pw{i}"
            fols = []
            for t in list(r["triples"].values()) + list(r["rules"].values()):
                fol = F.pw_formula(t["representation"])
                fols.append(fol)
                add(t["text"], fol, "proofwriter", pid)
            for q in r["questions"].values():
                fol = F.pw_formula(q["representation"])
                fols.append(fol)
                add(q["question"], fol, "proofwriter", pid)
            problems[pid] = fols

    with open(D.checked(src, "FOLIO/data/v0.0/folio-train.jsonl"), encoding="utf-8") as f:
        for j, line in enumerate(f):
            r = json.loads(line)
            if any(p.strip() in folio_test_premises for p in r["premises"]):
                continue
            if len(r["premises"]) != len(r["premises-FOL"]):
                continue
            pid = f"folio{j}"
            problems[pid] = list(r["premises-FOL"])        # v0.0 train has no conclusion-FOL (PREREG §2: premises-FOL)
            for text, fol in zip(r["premises"], r["premises-FOL"]):
                try:
                    add(text, F.folio_formula(fol), "folio", pid)
                except F.Failure:
                    pass
    for text in conflicts:
        del r_pairs[text]
    items = sorted(r_pairs.items())
    random.Random(D.DATA_SEED).shuffle(items)          # the same permutation as z18_data.build_train (same length, same seed)
    pairs = [(t, fol, source, pid) for t, (fol, source, pid) in items]
    rep["sentences_in_several_problems"] = sum(1 for t, _, _, _ in pairs if seen_in[t] > 1)
    return pairs, problems, dict(rep)


def build_train_rows(pairs, problems):
    """-> (b_rows, k_rows, z18_rows, stats). z18_rows are the plain Z18 rows, for the identity check against r_train.jsonl."""
    invs = {pid: inventory(fols) for pid, fols in problems.items()}
    used = {pid for _, _, _, pid in pairs}
    by_source = {}
    for _, _, source, pid in pairs:
        by_source.setdefault(source, set()).add(pid)
    other = {}
    for source, pids in sorted(by_source.items()):
        other.update(derangement(pids, SHUFFLE_SEED, lambda p: invs[p][:2]))
    b_rows, k_rows, z18_rows = [], [], []
    st = {"rows": len(pairs), "problems_used": len(used), "inventory_line_failures": sum(invs[p][2] for p in used),
          "b_covered": Counter(), "k_covered": Counter(), "k_identical_inventory": Counter(), "rows_by_source": Counter()}
    for text, fol, source, pid in pairs:
        own, sh = invs[pid], invs[other[pid]]
        z18_rows.append(D.row(D.R_PROMPT.format(text), fol))
        b_rows.append(D.row(INV_PROMPT.format(inv_text(own[0], own[1]), text), fol))
        k_rows.append(D.row(INV_PROMPT.format(inv_text(sh[0], sh[1]), text), fol))
        st["rows_by_source"][source] += 1
        st["b_covered"][source] += covered(fol, own[0], own[1])
        st["k_covered"][source] += covered(fol, sh[0], sh[1])
        st["k_identical_inventory"][source] += (own[0], own[1]) == (sh[0], sh[1])
    for k in ("b_covered", "k_covered", "k_identical_inventory", "rows_by_source"):
        st[k] = dict(st[k])
    st["b_coverage"] = sum(st["b_covered"].values()) / len(pairs)
    st["k_coverage"] = sum(st["k_covered"].values()) / len(pairs)
    return b_rows, k_rows, z18_rows, st


# ---------------------------------------------------------------------------------------------------------------- test items
def test_items(src, bench):
    """-> list of items {id, sentences, statement, testable, inv, inv_shuf}; no gold label. Testable: every gold FOL line normalises."""
    records = D.load_records(D.checked(src, D.BENCHES[bench]))
    out = []
    for i, r in enumerate(records):
        item, _ = D.read_test(bench, r, i)
        fols = list(r["nl2fol"].values()) + [r["conclusion_fol"]] if bench == "proverh" else list(r["premises-FOL"]) + [r["conclusion-FOL"]]
        preds, consts, fail = inventory(fols)
        out.append({"id": item["id"], "sentences": item["sentences"], "statement": item["statement"],
                    "testable": fail == 0, "_inv": (preds, consts)})
    testable = [it["id"] for it in out if it["testable"]]
    by_id = {it["id"]: it for it in out}
    other = derangement(testable, SHUFFLE_SEED, lambda i: by_id[i]["_inv"])
    for it in out:
        it["inv"] = inv_text(*it["_inv"]) if it["testable"] else None
        it["inv_shuf"] = inv_text(*by_id[other[it["id"]]]["_inv"]) if it["testable"] else None
    for it in out:
        del it["_inv"]
    return out


# ---------------------------------------------------------------------------------------------------------------- tokens
def chat_ids(tok, user, assistant=None):
    """Qwen3 chat form as the kit trains it (thinking off): user turn, empty think block, assistant turn."""
    text = f"<|im_start|>user\n{user}<|im_end|>\n<|im_start|>assistant\n"
    if assistant is None:
        return len(tok.encode(text, add_special_tokens=False).ids), 0
    head = text + "<think>\n\n</think>\n\n"
    target = f"{assistant}<|im_end|>\n"
    return len(tok.encode(head + target, add_special_tokens=False).ids), len(tok.encode(target, add_special_tokens=False).ids)


def token_stats(tok, rows):
    total = target = longest = 0
    for r in rows:
        n, t = chat_ids(tok, r["messages"][0]["content"], r["messages"][1]["content"])
        total += n
        target += t
        longest = max(longest, n)
    return {"sequence_tokens": total, "target_tokens": target, "longest_sequence": longest}


def prompt_mean(tok, prompts):
    return sum(chat_ids(tok, p)[0] for p in prompts) / len(prompts)


# ---------------------------------------------------------------------------------------------------------------- C-c split
def split_check(release):
    recs = [json.loads(x) for x in Path(release).read_text(encoding="utf-8").splitlines() if x.strip()]
    stories = [r for r in recs if r["id"].startswith("story_")]
    differ = []
    n_sent = 0
    for s in stories:
        ours = len(S.sentences(s["NL_sentence"]))
        n_sent += ours
        old = len([x for x in s["FOL_sentence_old"].split("\n") if x.strip()])
        if ours != old:
            differ.append({"id": s["id"], "split": ours, "old_lines": old})
    conclusions = sum(1 for r in recs if r["id"].startswith("concl_"))
    return {"stories": len(stories), "stories_split_differs_from_old_lines": len(differ), "differ": differ,
            "story_sentences": n_sent, "conclusions": conclusions, "cc_calls_per_seed": n_sent + conclusions}


def cc_items(release):
    """Arm C-c: one item per release conclusion, {id, story, sentences (Z18 splitter), statement, testable}. No label, no FOL."""
    recs = [json.loads(x) for x in Path(release).read_text(encoding="utf-8").splitlines() if x.strip()]
    stories = {r["id"]: r for r in recs if r["id"].startswith("story_")}
    out = []
    for c in recs:
        if not c["id"].startswith("concl_"):
            continue
        story = "story_" + c["id"].split("_")[1]                      # = z18c2_gold.story_of
        out.append({"id": c["id"], "story": story, "sentences": S.sentences(stories[story]["NL_sentence"]),
                    "statement": c["NL_sentence"].strip(), "testable": True})
    return out


# ---------------------------------------------------------------------------------------------------------------- main
def dump(path, rows):
    data = "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows)
    Path(path).write_text(data, encoding="utf-8")
    return sha256(data.encode("utf-8")).hexdigest()


def build(src, release, tokdir, out):
    from tokenizers import Tokenizer
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    tok_path = Path(tokdir) / "tokenizer.json"
    if sha256(tok_path.read_bytes()).hexdigest() != TOKENIZER_SHA:
        raise SystemExit("pin mismatch: tokenizer.json")
    if not sha256(Path(release).read_bytes()).hexdigest().startswith(RELEASE_SHA):
        raise SystemExit("pin mismatch: release")
    tok = Tokenizer.from_file(str(tok_path))
    rep = {"constants": {"SHUFFLE_SEED": SHUFFLE_SEED, "COVERAGE_FLOOR": COVERAGE_FLOOR, "TESTABLE_FLOOR": TESTABLE_FLOOR,
                         "INV_PROMPT": INV_PROMPT}, "gates": {}}

    pairs, problems, prep = train_pairs(src)
    b_rows, k_rows, z18_rows, st = build_train_rows(pairs, problems)
    rep["train"] = {**prep, **st}
    rep["hashes"] = {"z18_rows_rebuilt": sha256("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in z18_rows)
                                                .encode("utf-8")).hexdigest(),
                     "b_train.jsonl": dump(out / "b_train.jsonl", b_rows), "k_train.jsonl": dump(out / "k_train.jsonl", k_rows)}

    items = {b: test_items(src, b) for b in ("proverh", "folio")}
    for b, its in items.items():
        rep["hashes"][f"items_inv_{b}.jsonl"] = dump(out / f"items_inv_{b}.jsonl", its)
    rep["testable"] = {b: sum(it["testable"] for it in its) for b, its in items.items()}
    rep["test_shuf_identical_inventory"] = {b: sum(1 for it in its if it["testable"] and it["inv"] == it["inv_shuf"])
                                            for b, its in items.items()}

    z = token_stats(tok, z18_rows)
    bt, kt = token_stats(tok, b_rows), token_stats(tok, k_rows)
    plain = [D.R_PROMPT.format(s) for b in items for it in items[b] for s in it["sentences"] + [it["statement"]]]
    inv = [INV_PROMPT.format(it["inv"], s) for b in items for it in items[b] if it["testable"] for s in it["sentences"] + [it["statement"]]]
    ratio = prompt_mean(tok, inv) / prompt_mean(tok, plain)
    train_s = {name: t["sequence_tokens"] * Z18_EPOCHS / Z18_TOK_PER_S for name, t in (("b", bt), ("k", kt))}
    per_call = Z18_INFER_S / 24_664                     # measured seconds per sentence call in Z18 (all benches)
    infer_s = per_call * len(inv) * ratio                # B, K or B-shuf on the testable proverh + folio calls: an estimate
    sc = split_check(release)
    cc_s = per_call * sc["cc_calls_per_seed"] * 3
    plan = {"B_3_seeds": 3 * (train_s["b"] + infer_s), "B_shuf_3_seeds": 3 * infer_s, "K_3_seeds": 3 * (train_s["k"] + infer_s),
            "K_1_seed": train_s["k"] + infer_s, "C_c": cc_s}
    total = plan["B_3_seeds"] + plan["B_shuf_3_seeds"] + plan["K_3_seeds"] + plan["C_c"]
    rep["tokens"] = {"z18_rows": z, "b_rows": bt, "k_rows": kt, "test_prompt_ratio_inv_over_plain": ratio,
                     "test_calls_per_seed": len(inv)}
    rep["budget_3070_scale"] = {
        "note": "training seconds from token counts x 3 epochs / the measured 1,238 tok/s; inference seconds = the measured seconds per "
                "Z18 call x calls x the prompt-length ratio (an estimate). On another GPU the frozen projection after B s1 decides "
                "(PREREG §7).",
        "train_s_per_seed": train_s, "infer_s_per_seed_estimate": infer_s, "plan_s": plan,
        "total_h_all_arms_estimate": total / 3600,
        "total_h_with_K_1_seed_estimate": (total - plan["K_3_seeds"] + plan["K_1_seed"]) / 3600}
    rep["split_check"] = sc
    rep["hashes"]["items_cc.jsonl"] = dump(out / "items_cc.jsonl", cc_items(release))

    rep["gates"]["z18_rows_identical"] = None      # filled by the caller against r_train.jsonl's hash
    rep["gates"]["coverage"] = {"value": st["b_coverage"], "floor": COVERAGE_FLOOR, "holds": st["b_coverage"] >= COVERAGE_FLOOR}
    rep["gates"]["testable"] = {"value": rep["testable"]["proverh"], "floor": TESTABLE_FLOOR,
                                "holds": rep["testable"]["proverh"] >= TESTABLE_FLOOR}
    longest_ratio = bt["longest_sequence"] / z["longest_sequence"]
    rep["gates"]["long_rows"] = {"value": longest_ratio, "factor": LONG_ROW_FACTOR, "over": longest_ratio > LONG_ROW_FACTOR,
                                 "consequence": "on the 3070 the shortening rule applies (PREREG §7); on the 3060 none"}
    return rep


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 5 or argv[0] != "build":
        raise SystemExit(__doc__)
    src, release, tokdir, out = argv[1:]
    rep = build(src, release, tokdir, out)
    z18_hash = json.loads((Path(src).parent / "step3" / "data_report.json").read_text())["pairs"]["r_train.jsonl_sha256"] \
        if (Path(src).parent / "step3" / "data_report.json").exists() else None
    rep["gates"]["z18_rows_identical"] = {"rebuilt": rep["hashes"]["z18_rows_rebuilt"], "z18": z18_hash,
                                          "holds": z18_hash is not None and z18_hash == rep["hashes"]["z18_rows_rebuilt"]}
    Path(out, "inv_report.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")
    ok = all(rep["gates"][g]["holds"] for g in ("z18_rows_identical", "coverage", "testable"))
    print(json.dumps({k: rep[k] for k in ("gates", "testable", "budget_3070_scale")}, indent=1))
    return 0 if ok else 3


if __name__ == "__main__":
    raise SystemExit(main())
