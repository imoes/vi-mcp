"""Hand batches to subagents and assemble their reply files into the JSONL that texts_s2.py reads.

hand:     assemble_replies_s2.py hand BATCH.jsonl SUBAGENT_DIR
          writes SUBAGENT_DIR/batch.jsonl with only {"prompt"} per line (no id, no key: the writer
          of an audited text stays hidden from the auditor) and an empty SUBAGENT_DIR/replies/.
assemble: assemble_replies_s2.py id|key OUT.jsonl BATCH.jsonl=REPLIES_DIR [...]
          line n of BATCH.jsonl is answered by REPLIES_DIR/<n>.txt; every line without a file is
          reported as missing, nothing is dropped silently.
"""
import json
import pathlib
import sys


def hand(batch, target):
    target.mkdir(parents=True, exist_ok=False)
    (target / "replies").mkdir()
    lines = batch.read_text().splitlines()
    with (target / "batch.jsonl").open("w") as f:
        for line in lines:
            f.write(json.dumps({"prompt": json.loads(line)["prompt"]}) + "\n")
    print(json.dumps({"handed": len(lines), "dir": str(target)}))


def assemble(field, out, pairs):
    if field not in ("id", "key"):
        sys.exit("field must be id or key")
    written, missing = 0, []
    with out.open("w") as f:
        for pair in pairs:
            batch, replies = (pathlib.Path(p) for p in pair.split("=", 1))
            for n, line in enumerate(batch.read_text().splitlines()):
                ident = json.loads(line)[field]
                reply = replies / f"{n}.txt"
                if not reply.exists():
                    missing.append(ident)
                    continue
                f.write(json.dumps({field: ident, "reply": reply.read_text()}) + "\n")
                written += 1
    print(json.dumps({"written": written, "missing": missing}))


def main():
    if sys.argv[1] == "hand":
        hand(pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]))
    else:
        assemble(sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3:])


if __name__ == "__main__":
    main()
