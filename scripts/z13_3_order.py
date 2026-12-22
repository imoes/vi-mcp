"""Z13-3 test order (PREREG_Z13_3 §8): Z13-2's 490 frozen test items in one seeded random order, the same for both arms, so that a
binding call cap leaves a seeded random subset missing, never a whole type. Deterministic; standard library only.

  python3 z13_3_order.py TEST_ITEMS.jsonl OUT.jsonl
"""
import json
import random
import sys

SEED = "z13-3-order"


def order(rows):
    rows = sorted(rows, key=lambda r: r["id"])
    random.Random(SEED).shuffle(rows)
    return rows


def main(src, out):
    rows = [json.loads(x) for x in open(src)]
    assert len({r["id"] for r in rows}) == len(rows)
    with open(out, "w") as f:
        for r in order(rows):
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:3])
