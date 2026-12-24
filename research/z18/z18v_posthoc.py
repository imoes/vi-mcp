"""Z18 stage 1, EXPLORATORY and POST HOC (outside the verdict of PREREG_Z18V.md; approved by the coordinator 2026-12-17 after its
recount): why did V's inventory lines not parse? Counts only: no raw text is printed or written.

usage: z18v_posthoc.py SLOT_OUT B_BUILD V_BUILD OUT.json
  SLOT_OUT  the slot's out/ (vocab_V_s{1,2,3}.jsonl: rows {key, raw, end, new_tokens, oom})
  B_BUILD   Z18 B's build (items_inv_{proverh,folio}.jsonl: testable items and their gold inventories)
  V_BUILD   this stage's build (v_train.jsonl: V's training targets, for the length comparison)

Classes per testable item (exactly one each, in this order):
  missing            no V output row
  runaway_oom        end == runaway and the row says oom
  runaway_repeat     end == runaway (no newline or EOS before the context limit) and some predicate entry repeats
  runaway_no_repeat  end == runaway and no predicate entry repeats
  stop_no_sep        stopped (newline/EOS) but no " | " separator
  stop_multi_sep     stopped but more than one separator
  stop_bad_prefix    stopped, one separator, but not "Predicates: " / "Constants: "
  stop_bad_pred      stopped, prefixes right, a predicate entry is not name/arity
  stop_bad_const     stopped, predicates right, a constant entry is not a bare name
  parsed             z18v_items.parse_v_line accepts it (and end != runaway): what the frozen scorer used
Beside the classes: parse rate by the item's gold predicate count, V's training-target predicate counts against the test items',
and inventory precision/recall on the parsed items only (the frozen §5 numbers put unparsed items into the recall denominator).
"""
import json
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18inv_score as IS      # noqa: E402
import z18v_items as VI        # noqa: E402
import z18v_score as VS        # noqa: E402

SEEDS = (1, 2, 3)
BENCHES = ("proverh", "folio")
BINS = ((0, 8), (9, 16), (17, 24), (25, 10 ** 6))
_PRED = re.compile(r"^[A-Za-z0-9_]+/[0-9]+$")
_CONST = re.compile(r"^[A-Za-z0-9_]+$")


def pred_entries(raw):
    """Predicate entries of a (possibly cut) V line: the text after 'Predicates: ' up to the first separator, split at commas."""
    text = raw.split(VI.SEP, 1)[0]
    if text.startswith("Predicates: "):
        text = text[len("Predicates: "):]
    return [x.strip() for x in text.split(",") if x.strip()]


def classify(row):
    if row is None:
        return "missing"
    raw = row.get("raw") or ""
    if row.get("end") == "runaway":
        if row.get("oom"):
            return "runaway_oom"
        e = pred_entries(raw)
        return "runaway_repeat" if len(e) != len(set(e)) else "runaway_no_repeat"
    if VI.parse_v_line(raw) is not None:
        return "parsed"
    n = raw.count(VI.SEP)
    if n == 0:
        return "stop_no_sep"
    if n > 1:
        return "stop_multi_sep"
    left, right = raw.strip().split(VI.SEP)
    if not left.startswith("Predicates: ") or not right.startswith("Constants: "):
        return "stop_bad_prefix"
    if not all(_PRED.match(x.strip()) for x in left[len("Predicates: "):].split(",")):
        return "stop_bad_pred"
    return "stop_bad_const"


def median(xs):
    return statistics.median(xs) if xs else None


def bin_of(n):
    for lo, hi in BINS:
        if lo <= n <= hi:
            return f"{lo}-{hi}" if hi < 10 ** 6 else f"{lo}+"
    raise ValueError(n)


def train_pred_counts(v_build):
    out = []
    for line in (Path(v_build) / "v_train.jsonl").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        target = json.loads(line)["messages"][-1]["content"]
        parsed = VI.parse_v_line(target)
        if parsed is None:
            raise ValueError("a V training target does not parse")
        out.append(len(parsed[0]))
    return out


def bench_seed(inv_items, rows):
    raw = {r["key"]: r for r in rows}
    classes, by_bin, runaway = Counter(), {}, {"new_tokens": [], "entries": [], "distinct": [], "has_sep": 0, "n": 0}
    parsed_items = []
    for it in inv_items:
        if not it["testable"]:
            continue
        g_p, _ = IS.parse_inv(it["inv"])
        r = raw.get(it["id"])
        c = classify(r)
        classes[c] += 1
        b = by_bin.setdefault(bin_of(len(g_p)), Counter())
        b["items"] += 1
        b["parsed"] += c == "parsed"
        b["runaway"] += c.startswith("runaway")
        if c.startswith("runaway"):
            e = pred_entries(r.get("raw") or "")
            runaway["n"] += 1
            runaway["new_tokens"].append(r.get("new_tokens", 0))
            runaway["entries"].append(len(e))
            runaway["distinct"].append(len(set(e)))
            runaway["has_sep"] += VI.SEP in (r.get("raw") or "")
        if c == "parsed":
            parsed_items.append(it)
    return {"classes": dict(sorted(classes.items())),
            "by_gold_predicate_count": {k: dict(v) for k, v in sorted(by_bin.items(), key=lambda kv: int(kv[0].split("-")[0].rstrip("+")))},
            "runaway": {"n": runaway["n"], "has_separator": runaway["has_sep"],
                        "median_new_tokens": median(runaway["new_tokens"]),
                        "median_predicate_entries": median(runaway["entries"]),
                        "median_distinct_entries": median(runaway["distinct"])},
            "quality_on_parsed_only": VS.inventory_quality(parsed_items, rows) if parsed_items else None}


def run(slot_out, b_build, v_build):
    train = train_pred_counts(v_build)
    res = {"label": "EXPLORATORY, POST HOC: outside the verdict of PREREG_Z18V.md", "benches": {},
           "v_train_predicate_count": {"rows": len(train), "median": median(train), "max": max(train),
                                       "by_bin": dict(Counter(bin_of(n) for n in train))}}
    for bench in BENCHES:
        inv_items = VS.S.load_jsonl(Path(b_build) / f"items_inv_{bench}.jsonl")
        counts = [len(IS.parse_inv(it["inv"])[0]) for it in inv_items if it["testable"]]
        block = {"testable": len(counts),
                 "gold_predicate_count": {"median": median(counts), "max": max(counts),
                                          "above_train_max": sum(1 for n in counts if n > max(train)),
                                          "by_bin": dict(Counter(bin_of(n) for n in counts))},
                 "seeds": {}}
        for s in SEEDS:
            p = Path(slot_out) / f"vocab_V_s{s}.jsonl"
            rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()] if p.exists() else []
            block["seeds"][str(s)] = bench_seed(inv_items, rows)
        res["benches"][bench] = block
    return res


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 4:
        raise SystemExit(__doc__)
    res = run(*argv[:3])
    Path(argv[3]).write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    for bench, b in res["benches"].items():
        print(bench, {s: b["seeds"][s]["classes"] for s in b["seeds"]})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
