"""Z18 stage 1 (PREREG_Z18V.md §2): V's one-line inventory format, its parser, and the W / W-other reader items. Standard library
only, so it runs on the GPU host inside the slot.

V writes ONE line (generation stops at a newline, as in z18_infer):
  "Predicates: name/arity, ... | Constants: c1, ..."      ("(none)" for no constants)
A line that is not exactly this format is `writer_unparsed`: no repair (PREREG §2). Names are passed to the reader as written.

usage (in the slot): z18v_items.py build VOCAB_OUT.jsonl SEED OUT_DIR V_ITEMS.jsonl [V_ITEMS.jsonl ...]
  writes OUT_DIR/w_s<SEED>_<bench>.jsonl and OUT_DIR/wother_s<SEED>_<bench>.jsonl (bench from the V items file name) and
  OUT_DIR/w_s<SEED>_report.json (parsed / unparsed counts). W items carry the item's own written inventory; W-other items carry
  the written inventory of the item's frozen partner (B-shuf's derangement). An item whose inventory did not parse is left out
  of the reader work list and scored as wrong.
"""
import json
import re
import sys
from pathlib import Path

SEP = " | "
NO_CONSTANTS = "(none)"
_NAME = r"[A-Za-z0-9_]+"
_PRED = re.compile(rf"^({_NAME})/([0-9]+)$")
_CONST = re.compile(rf"^{_NAME}$")


def v_line(preds, consts):
    """({(name, arity)}, {constant}) -> V's one-line target (sorted)."""
    p = ", ".join(f"{n}/{a}" for n, a in sorted(preds))
    c = ", ".join(sorted(consts)) or NO_CONSTANTS
    return f"Predicates: {p}{SEP}Constants: {c}"


def parse_v_line(text):
    """V's raw line -> (frozenset {(name, arity)}, frozenset {constant}), or None if it is not exactly the format."""
    if not isinstance(text, str) or text.count(SEP) != 1:
        return None
    left, right = text.strip().split(SEP)
    if not left.startswith("Predicates: ") or not right.startswith("Constants: "):
        return None
    p_part, c_part = left[len("Predicates: "):].strip(), right[len("Constants: "):].strip()
    preds = set()
    for tok in (x.strip() for x in p_part.split(",")):
        m = _PRED.match(tok)
        if not m:
            return None
        preds.add((m.group(1), int(m.group(2))))
    consts = set()
    if c_part != NO_CONSTANTS:
        for tok in (x.strip() for x in c_part.split(",")):
            if not _CONST.match(tok):
                return None
            consts.add(tok)
    return frozenset(preds), frozenset(consts)


def inv_text(preds, consts):
    """B's two-line inventory (identical to z18inv_data.inv_text; tested)."""
    p = ", ".join(f"{n}/{a}" for n, a in sorted(preds))
    c = ", ".join(sorted(consts)) or NO_CONSTANTS
    return f"Predicates: {p}\nConstants: {c}"


def read_jsonl(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


def bench_of(path):
    name = Path(path).name
    return name.removeprefix("v_items_").removesuffix(".jsonl")


def build(vocab_out, seed, out_dir, item_files):
    """-> report. vocab_out: rows {key: item id, raw, end} from the V inference (mode vocab)."""
    out_dir = Path(out_dir)
    raw = {r["key"]: r for r in read_jsonl(vocab_out)} if Path(vocab_out).exists() else {}
    report = {"seed": int(seed), "benches": {}}
    for path in item_files:
        bench = bench_of(path)
        items = [it for it in read_jsonl(path) if it["testable"]]
        parsed = {}
        for it in items:
            r = raw.get(it["id"])
            parsed[it["id"]] = parse_v_line(r["raw"]) if r is not None and r["end"] != "runaway" else None
        w, wo = [], []
        for it in items:
            base = {"id": it["id"], "sentences": it["sentences"], "statement": it["statement"], "testable": True}
            if parsed[it["id"]] is not None:
                w.append(dict(base, inv=inv_text(*parsed[it["id"]])))
            if parsed[it["partner"]] is not None:
                wo.append(dict(base, inv=inv_text(*parsed[it["partner"]])))
        for name, rows in ((f"w_s{seed}_{bench}.jsonl", w), (f"wother_s{seed}_{bench}.jsonl", wo)):
            (out_dir / name).write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
        report["benches"][bench] = {"items": len(items), "v_output_missing": sum(1 for it in items if it["id"] not in raw),
                                    "v_runaway": sum(1 for it in items if it["id"] in raw and raw[it["id"]]["end"] == "runaway"),
                                    "parsed": sum(1 for v in parsed.values() if v is not None),
                                    "writer_unparsed": sum(1 for v in parsed.values() if v is None),
                                    "w_items": len(w), "wother_items": len(wo)}
    (out_dir / f"w_s{seed}_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) < 5 or argv[0] != "build":
        raise SystemExit(__doc__)
    print(json.dumps(build(argv[1], argv[2], argv[3], argv[4:])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
