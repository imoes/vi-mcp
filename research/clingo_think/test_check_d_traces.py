"""Validates check_d_traces.py on the part-B test files: every gold derivation (field D, plus its answer line) must be valid,
and a gold derivation whose second step gets a premise that is not a fact or an earlier conclusion must be invalid.
usage: python test_check_d_traces.py DATA_DIR   (exit 0 = pass)"""
import json
import sys
from pathlib import Path

import check_d_traces as c


def main():
    data = Path(sys.argv[1])
    tot = gold_invalid = corrupted = corrupted_valid = 0
    for t in ("testI", "testD5", "testD7"):
        for line in (data / f"{t}.jsonl").read_text(encoding="utf-8").splitlines():
            it = json.loads(line)
            g = it["D"] if "answer" in it["D"] else it["D"] + f"\nanswer: {it['answer']}"
            tot += 1
            gold_invalid += not c.check(it, g)["valid"]
            lines = g.splitlines()
            if len(lines) > 2:
                first_premise = lines[1].split(":", 1)[1].split(",")[0]
                lines[1] = lines[1].replace(first_premise, " p9(e1,e1)", 1)
                corrupted += 1
                corrupted_valid += c.check(it, "\n".join(lines))["valid"]
    print(f"gold traces {tot}, invalid {gold_invalid}; corrupted {corrupted}, still valid {corrupted_valid}")
    sys.exit(0 if gold_invalid == 0 and corrupted_valid == 0 and corrupted > 0 else 1)


if __name__ == "__main__":
    main()
