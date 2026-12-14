"""Post-hoc on spent stage-2 data: per-sentence exactness of the small readers by relative position in the item, and line shifts.
usage: posfx.py DATA_DIR"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

d = Path(sys.argv[1])
ATOM = re.compile(r"(\w+)\(([^()]*)\)")


def norm(s):
    return Counter(f"{a.group(1)}({re.sub(r'\s', '', a.group(2))})" for a in ATOM.finditer(s))


def lines(text):
    block = text.split("Statements:")[0]
    return {int(m.group(1)): norm(m.group(2)) for m in re.finditer(r"^\[(\d+)\]\s*(.*)$", block, re.M)}


for reader in ("d4_1p7b", "d4_4b"):
    for b in ("T", "W"):
        texts = {t["id"]: t for t in map(json.loads, (d / "texts" / f"texts_{b}.jsonl").read_text().splitlines())}
        ans = {r["id"]: r for r in map(json.loads, (d / reader / f"{b}.1.jsonl").read_text().splitlines()) if r.get("kind") == "answer"}
        for rung in ("L10", "L20", "L40"):
            pos = Counter()
            tot = Counter()
            elsewhere = 0
            wrong = 0
            for wid, t in texts.items():
                if wid.split(":")[1] != rung:
                    continue
                got = lines(ans[wid]["tuned"])
                n = len(t["sentences"])
                allgot = [g for g in got.values()]
                for i, s in enumerate(t["sentences"], 1):
                    g = Counter(re.sub(r"\s", "", f) for f in s["facts"])
                    q = min(3, int(4 * (i - 1) / n))
                    tot[q] += 1
                    ok = got.get(i, Counter()) == g
                    pos[q] += ok
                    if not ok:
                        wrong += 1
                        elsewhere += any(x == g for j, x in got.items() if j != i)
            print(reader, b, rung, "by position quarter (exact/total):", " ".join(f"Q{q + 1} {pos[q]}/{tot[q]}" for q in range(4)),
                  f"| wrong lines {wrong}, of these the right line appears at another number: {elsewhere}")
