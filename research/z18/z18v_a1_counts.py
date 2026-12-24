"""PREREG_Z18V Amendment 1, counted before the freeze: how long, in tokens, is a correct V line? These counts set the threshold T that
separates a batch-1 OOM after a long generation (`long`: counted as wrong, like a runaway) from a batch-1 OOM early in a generation
(`infra`: an infrastructure failure). They read only the training targets and the gold inventories, not any model output.

usage: z18v_a1_counts.py TOKDIR V_BUILD B_BUILD
  TOKDIR   directory with the pinned Qwen3-1.7B tokenizer.json
  V_BUILD  this stage's build (v_train.jsonl)
  B_BUILD  Z18 B's build (items_inv_{proverh,folio}.jsonl: gold inventories of the test items)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import z18inv_score as IS      # noqa: E402
import z18v_items as VI        # noqa: E402


def stats(xs):
    xs = sorted(xs)
    return {"n": len(xs), "median": xs[len(xs) // 2], "p99": xs[min(len(xs) - 1, int(len(xs) * 0.99))], "max": xs[-1]}


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 3:
        raise SystemExit(__doc__)
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(str(Path(argv[0]) / "tokenizer.json"))

    def n(text):
        return len(tok.encode(text, add_special_tokens=False).ids)

    train = [json.loads(x)["messages"][-1]["content"] for x in (Path(argv[1]) / "v_train.jsonl").read_text(encoding="utf-8").splitlines()
             if x.strip()]
    res = {"v_train_target_tokens": stats([n(t) for t in train])}
    for bench in ("proverh", "folio"):
        items = [json.loads(x) for x in (Path(argv[2]) / f"items_inv_{bench}.jsonl").read_text(encoding="utf-8").splitlines()
                 if x.strip()]
        lines = [VI.v_line(*IS.parse_inv(it["inv"])) for it in items if it["testable"]]
        res[f"gold_v_line_tokens_{bench}"] = stats([n(t) for t in lines])
    print(json.dumps(res, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
