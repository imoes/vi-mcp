"""Strip Z13-2 search rows down to what the goal step reads (z13_2_goal.py: place(ranked, plan)), for a downstream study that must
not see references. Keeps id, ranked, plan and valid (the goal step drops rows without it); drops gold (reference page ids), groups, note, s and instance.

  python3 -I scripts/z13_2_strip_search.py IN.jsonl OUT.jsonl     # prints counts and both sha256
"""
import hashlib
import json
import sys

KEEP = ("id", "ranked", "plan", "valid")   # the goal step keeps only rows with valid (z13_2_goal.py line 166)


def sha(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main(src: str, dst: str) -> dict:
    n = 0
    with open(src) as fi, open(dst, "x") as fo:
        for line in fi:
            row = json.loads(line)
            fo.write(json.dumps({k: row[k] for k in KEEP}, ensure_ascii=False) + "\n")
            n += 1
    return {"rows": n, "kept": list(KEEP), "in_sha256": sha(src), "out_sha256": sha(dst)}


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1], sys.argv[2])))
