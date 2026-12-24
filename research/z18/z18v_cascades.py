"""Z18V Amendment 1, POST HOC and DESCRIPTIVE (exploratory, not preregistered; written and committed before the A1 outputs were
unsealed). Counts the OOM cascades of V's vocabulary inference per seed, and for every cascade that ends WITHOUT a batch-1 OOM asks
which of two explanations its numbers fit:

- H1 "batch_dependent": in the padded batch the generation ran on to a length that no member of the batch reached when it ran
  alone. Greedy decoding is not bit-identical across batch compositions, so a row can run away in a batch and stop alone.
- H2 "long_finite_compatible": some member of the top-level batch, run alone, itself reached at least the length at which the
  smallest failing batch ran out of memory. A long but finite row fits that.
- "undetermined": between the two bounds (the prompt-template margin).

How a cascade is reconstructed (frozen z18v_infer_a1.run, no other source):
- The inference sorts the work list by prompt length in characters (stable sort) and runs top-level batches of 8. The rows of one
  top-level batch are written contiguously, so output row j belongs to top-level batch j // 8. The script checks that the output
  keys equal the sorted work keys, in order; otherwise it stops.
- Each OOM prints one JSON line {"oom_batch", "total_len", "seconds"} to the step log (logs/<name>.log). The slot log carries one
  progress line per top-level batch with the cumulative OOM batch count, so the difference gives the number of OOM lines per batch.
- total_len is the padded prompt length plus the generated steps at the failure. For a cascade without a batch-1 OOM, T is the
  smallest total_len among the lines of the smallest failing batch size. max_p is the largest raw prompt length (tokenizer, no chat
  template) in the top-level batch; the template adds a constant that is below C = 64 tokens. max_k is the largest new_tokens of
  the batch's rows (all ran alone or in a smaller batch that finished).
  H1 if max_k + max_p + C < T;  H2-compatible if max_k + max_p >= T;  undetermined otherwise.
  max_k is taken over the whole top-level batch, so H1 is the strict claim and H2 only "compatible".

Output: counts and token lengths only, no model text, no prompt text.

usage: z18v_cascades.py TOKDIR KIT RUN OUT.json
  TOKDIR  directory with the pinned Qwen3-1.7B tokenizer.json
  KIT     the A1 kit (items/v_items_{proverh,folio}.jsonl)
  RUN     the unsealed A1 run: out/vocab_V_s<i>.jsonl, logs/vocab_V_s<i>.log, slot_z18v_a1.log
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18v_infer as VI        # noqa: E402

BATCH = 8
TEMPLATE_MARGIN = 64
V_ITEMS = ("items/v_items_proverh.jsonl", "items/v_items_folio.jsonl")
SEEDS = (1, 2, 3)


def sorted_work(item_files):
    """The inference's order: the work list sorted by prompt length in characters (stable)."""
    work = VI.vocab_work_list(item_files)
    return sorted(work, key=lambda w: len(w[1]))


def oom_lines(step_log_text):
    out = []
    for line in step_log_text.splitlines():
        line = line.strip()
        if line.startswith("{") and '"oom_batch"' in line:
            out.append(json.loads(line))
    return out


def progress_deltas(slot_log_text, out_name):
    """-> OOM batches per top-level batch, from the cumulative counts of the progress lines of one output file."""
    cum = []
    for line in slot_log_text.splitlines():
        parts = line.split()
        if len(parts) >= 9 and parts[1] == "progress" and parts[2] == out_name:
            cum.append(int(parts[parts.index("oom_batches") + 1]))
    return [b - a for a, b in zip([0] + cum[:-1], cum)]


def classify(lines, rows, prompt_tokens):
    """One top-level batch with at least one OOM line -> a description of its cascade."""
    with_b1 = sum(1 for x in lines if x["oom_batch"] == 1)
    d = {"oom_lines": len(lines), "batch_sizes": [x["oom_batch"] for x in lines], "batch1_ooms": with_b1}
    if with_b1:
        d["class"] = "with_batch1"
        return d
    b_min = min(x["oom_batch"] for x in lines)
    t = min(x["total_len"] for x in lines if x["oom_batch"] == b_min)
    max_k = max(r["new_tokens"] for r in rows)
    max_p = max(prompt_tokens)
    if max_k + max_p + TEMPLATE_MARGIN < t:
        c = "H1_batch_dependent"
    elif max_k + max_p >= t:
        c = "H2_long_finite_compatible"
    else:
        c = "undetermined"
    d.update({"class": c, "smallest_failing_batch": b_min, "T": t, "max_new_tokens": max_k, "max_prompt_tokens": max_p})
    return d


def seed_report(work, rows, step_log_text, slot_log_text, out_name, count_tokens):
    keys = [str(k) for k, _ in work]
    if [str(r["key"]) for r in rows] != keys:
        raise SystemExit(f"{out_name}: output keys do not match the sorted work list (rows {len(rows)}, work {len(work)})")
    lines = oom_lines(step_log_text)
    deltas = progress_deltas(slot_log_text, out_name)
    n_batches = (len(work) + BATCH - 1) // BATCH
    if len(deltas) != n_batches or sum(deltas) != len(lines):
        raise SystemExit(f"{out_name}: {len(deltas)} progress lines for {n_batches} batches, OOM lines {sum(deltas)} vs {len(lines)}")
    cascades, pos = [], 0
    for b, n in enumerate(deltas):
        mine, pos = lines[pos:pos + n], pos + n
        if not n:
            continue
        sl = slice(b * BATCH, (b + 1) * BATCH)
        brows, bwork = rows[sl], work[sl]
        if sum(1 for r in brows if r["oom"]) != sum(1 for x in mine if x["oom_batch"] == 1):
            raise SystemExit(f"{out_name}: batch {b}: OOM rows and batch-1 OOM lines disagree")
        d = classify(mine, brows, [count_tokens(p) for _, p in bwork])
        d["top_level_batch"] = b
        cascades.append(d)
    classes = {}
    for d in cascades:
        classes[d["class"]] = classes.get(d["class"], 0) + 1
    return {"rows": len(rows), "top_level_batches": n_batches, "oom_lines": len(lines), "cascades": len(cascades),
            "classes": dict(sorted(classes.items())), "cascade_list": cascades}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 4:
        raise SystemExit(__doc__)
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(str(Path(argv[0]) / "tokenizer.json"))

    def count_tokens(text):
        return len(tok.encode(text, add_special_tokens=False).ids)

    kit, run = Path(argv[1]), Path(argv[2])
    work = sorted_work([kit / i for i in V_ITEMS])
    slot_log = (run / "slot_z18v_a1.log").read_text(encoding="utf-8")
    res = {"label": "post hoc, descriptive, exploratory (not preregistered)", "template_margin": TEMPLATE_MARGIN, "seeds": {}}
    for s in SEEDS:
        name = f"vocab_V_s{s}"
        rows = [json.loads(x) for x in (run / "out" / f"{name}.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
        step_log = (run / "logs" / f"{name}.log").read_text(encoding="utf-8")
        res["seeds"][f"s{s}"] = seed_report(work, rows, step_log, slot_log, f"{name}.jsonl", count_tokens)
    Path(argv[3]).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({s: v["classes"] for s, v in res["seeds"].items()}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
