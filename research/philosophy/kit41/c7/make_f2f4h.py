"""The kit40 F2/F4 H items for C7's descriptive reader pass (PREREG_kit41_c7, § Test: 80 items).

usage: make_f2f4h.py EVAL_KIT40.jsonl OUT.jsonl
Copies, byte for byte and in file order, every line of eval_kit40.jsonl whose item has meta.subset == "H" and meta.family in
("F2", "F4") — the same filter as score_c7.py, which reads eval_kit40.jsonl itself and pairs the answers by id. Refuses (exit 1)
unless exactly 80 items are selected. Writes nothing else."""
import json
import sys

src, out = sys.argv[1], sys.argv[2]
with open(src, "rb") as f:
    lines = f.readlines()
keep = []
for raw in lines:
    x = json.loads(raw)
    if x["meta"]["subset"] == "H" and x["meta"]["family"] in ("F2", "F4"):
        keep.append(raw if raw.endswith(b"\n") else raw + b"\n")
if len(keep) != 80:
    sys.exit(f"selected {len(keep)} items, expected 80; nothing was written")
with open(out, "wb") as f:
    f.writelines(keep)
print(f"{len(keep)} of {len(lines)} items written")
