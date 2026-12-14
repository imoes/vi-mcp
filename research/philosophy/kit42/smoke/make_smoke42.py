"""Synthetic reader answers for score_kit42's smoke runs, written from gold (no model answer is read).

usage: make_smoke42.py EVAL_T.jsonl EVAL_KIT40.jsonl OUT_DIR
Writes, for T and for the kit40 H items: perfect_{T,H}.jsonl (every gold fact on a numbered line, then a Statements line) and
drop1_{T,H}.jsonl (the same with the first fact line removed). The answer format is phil_answers_k40.py's (id, tuned,
tuned_finish)."""
import json
import sys
from pathlib import Path


def block(x, drop):
    facts = [f for f in x["meta"]["facts"].splitlines() if f.strip()]
    if drop and facts:
        facts = facts[1:]
    subjects = sorted({f.split("(", 1)[1].split(",")[0].strip().rstrip(")") for f in x["meta"]["facts"].splitlines()
                       if f.strip() and f.split("(", 1)[0] in ("author", "line", "closed", "source", "foreign", "unreviewed",
                                                               "peer_offers")})
    lines = [f"[{i + 1}] {f}" for i, f in enumerate(facts)]
    return "Facts:\n" + "\n".join(lines) + f"\nStatements: {', '.join(subjects)}\n"


def main():
    T = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
    H = [x for x in (json.loads(l) for l in open(sys.argv[2], encoding="utf-8")) if x["meta"]["subset"] == "H"]
    out = Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=False)
    for tag, items in (("T", T), ("H", H)):
        for kind, drop in (("perfect", False), ("drop1", True)):
            with open(out / f"{kind}_{tag}.jsonl", "w", encoding="utf-8", newline="\n") as f:
                for x in items:
                    f.write(json.dumps({"id": x["id"], "tuned": block(x, drop), "tuned_finish": "stop"}) + "\n")


if __name__ == "__main__":
    main()
