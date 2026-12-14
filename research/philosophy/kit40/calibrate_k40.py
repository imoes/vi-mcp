"""Pre-freeze calibration for PREREG_kit40 (30.11.2026), on stored data only.
usage:
  calibrate_k40.py share ANSWERS.jsonl [...]   character share of the reader block (start to end of the Statements line) in full
                                                answers: n, answers without a block, median, 95th percentile, max
  calibrate_k40.py rows SPLIT.jsonl [...]       characters of all messages per training row: rows, max, 99th percentile, median"""
import json
import statistics
import sys


def share(paths):
    for path in paths:
        fr, nob = [], 0
        for line in open(path, encoding="utf-8"):
            t = json.loads(line)["tuned"]
            k = t.find("Statements:")
            if k < 0:
                nob += 1
                continue
            e = t.find("\n", k)
            fr.append((len(t) if e < 0 else e + 1) / len(t))
        q = statistics.quantiles(fr, n=20)
        print(path, "n", len(fr), "no_block", nob, "median", round(statistics.median(fr), 3), "p95", round(q[18], 3),
              "max", round(max(fr), 3))


def rows(paths):
    for path in paths:
        ls = sorted(sum(len(m["content"]) for m in json.loads(line)["messages"]) for line in open(path, encoding="utf-8") if line.strip())
        print(path, "rows", len(ls), "max", ls[-1], "p99", ls[int(.99 * len(ls))], "median", ls[len(ls) // 2])


if __name__ == "__main__":
    {"share": share, "rows": rows}[sys.argv[1]](sys.argv[2:])
