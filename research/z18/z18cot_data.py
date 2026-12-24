"""Z18COT items (PREREG_Z18COT.md §5), CPU: the official ProverQA chain-of-thought prompts for the dev medium and hard items.

usage: z18cot_data.py DATA_DIR OUT
  DATA_DIR  the Z18 data directory: src/ProverQA/dev/{medium,hard}.json (pinned in z18_data.PINS),
            src/ProverGen/logic_data/icl_examples/ProverGen.json (templates pinned in TEMPLATE_PINS),
            step3/gold_{medium,proverh}.jsonl (the Z18 gold files; the gold read here must equal them)
  OUT       -> cot_items_medium.jsonl, cot_items_hard.jsonl ({"id", "messages"}: no gold; these go to the GPU host)
             -> cot_items_report.json (counts, template hashes, the gold check, the overlap check)

The prompt is built as in ProverGen evaluation.py (commit 1d8abd2), Evaluator.create_prompt and the CoT branch of evaluate:
the level's template with [[CONTEXT]], [[QUESTION]], [[OPTIONS]] replaced by context.strip(), question.strip() and the stripped
options joined by newlines; the CoT system message; the user message. Only the fields id, context, question, options are read for
the prompt; answer is read only for the gold check and never written to the item files.
"""
import json
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18_data as D       # noqa: E402

SYSTEM = ("Given a problem statement as contexts, the task is to answer a logical reasoning question. Your answer should be in JSON "
          "format with keys: reasoning, answer.")
TEMPLATE_FILE = "ProverGen/logic_data/icl_examples/ProverGen.json"
TEMPLATE_PINS = {"medium_CoT": "155481acd805fa1a560e2528bd9a2983c65a637f9015a715448539fba1d54cb3",
                 "hard_CoT": "620da489421eb9ef36010e60c2cfb2303f4e12b1865b8574c9664f031bb64b24"}
LEVELS = {"medium": {"src": "ProverQA/dev/medium.json", "template": "medium_CoT", "gold": "medium"},
          "hard": {"src": "ProverQA/dev/hard.json", "template": "hard_CoT", "gold": "proverh"}}
GOLD_PATH = "step3/gold_{b}.jsonl"


def templates(src):
    d = json.loads((Path(src) / TEMPLATE_FILE).read_text(encoding="utf-8"))
    out = {}
    for key, pin in TEMPLATE_PINS.items():
        got = sha256(d[key].encode("utf-8")).hexdigest()
        if got != pin:
            raise SystemExit(f"template pin mismatch: {key}")
        out[key] = d[key]
    return out


def create_prompt(template, record):
    """ProverGen evaluation.py create_prompt, verbatim in effect."""
    options = "\n".join(o.strip() for o in record["options"])
    return (template.replace("[[CONTEXT]]", record["context"].strip()).replace("[[QUESTION]]", record["question"].strip())
            .replace("[[OPTIONS]]", options))


def messages(template, record):
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": create_prompt(template, record)}]


def build(data, out):
    data, out = Path(data), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    tpl = templates(data / "src")
    report = {"system_sha256": sha256(SYSTEM.encode("utf-8")).hexdigest(), "template_sha256": dict(TEMPLATE_PINS), "levels": {}}
    for level, cfg in LEVELS.items():
        records = D.load_records(D.checked(data / "src", cfg["src"]))
        gold_text = (data / GOLD_PATH.format(b=cfg["gold"])).read_text(encoding="utf-8")
        z_gold = {str(g["id"]): g["gold"] for g in (json.loads(x) for x in gold_text.splitlines() if x.strip())}
        template = tpl[cfg["template"]]
        rows, mismatch, options, overlap = [], 0, Counter(), 0
        for r in records:
            gold = D.option_words(r["options"])[r["answer"].strip()]
            if z_gold.get(str(r["id"])) != gold:
                mismatch += 1
            options[tuple(o.strip() for o in r["options"])] += 1
            if r["context"].strip() and r["context"].strip() in template:
                overlap += 1
            rows.append({"id": r["id"], "messages": messages(template, r)})
        if mismatch or len(z_gold) != len(records):
            raise SystemExit(f"{level}: gold differs from the Z18 gold file on {mismatch} items "
                             f"(records {len(records)}, gold rows {len(z_gold)})")
        path = out / f"cot_items_{level}.jsonl"
        path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
        report["levels"][level] = {"n": len(rows), "src_sha256": D.PINS[cfg["src"]], "gold_check": "equal",
                                   "options": {" | ".join(k): v for k, v in options.items()},
                                   "template_examples_in_dev_contexts": overlap,
                                   "items_sha256": sha256(path.read_bytes()).hexdigest(),
                                   "max_prompt_chars": max(len(x["messages"][1]["content"]) for x in rows)}
    (out / "cot_items_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        raise SystemExit(__doc__)
    rep = build(*argv)
    for level, r in rep["levels"].items():
        print(f"{level}: {r['n']} items, gold {r['gold_check']}, options {r['options']}, "
              f"template examples in dev contexts {r['template_examples_in_dev_contexts']}, items {r['items_sha256'][:16]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
