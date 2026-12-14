"""kit41 C11, for the prereg draft only (descriptive, decides nothing): every training sentence with a form of "deny".

usage: deny_c11.py TRAIN_A.jsonl TRAIN_B.jsonl      -> JSON on stdout, no timings

numbered    numbered situation sentences with a form of deny, by the label on their Facts line and by masked wording
            (diag_c8_wordings.tpl), with one unmasked example each
elsewhere   other lines of user messages with a form of deny, by task (the rows of task "find" ask for one kind of fact and are
            answered with the numbers of the sentences that state it), and whether the answer lists the line's number"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "c8" / "posthoc"))
import diag_c8_wordings as W  # noqa: E402

DENY = re.compile(r"\bden(?:y|ie|ial)", re.I)
NUM = re.compile(r"^\[(\d+)\] (.*)$")


def main():
    numbered, example, elsewhere = {}, {}, Counter()
    for stage, path in zip("AB", sys.argv[1:3]):
        for raw in open(path, encoding="utf-8"):
            x = json.loads(raw)
            a = [m["content"] for m in x["messages"] if m["role"] == "assistant"][-1]
            labels = dict(m.groups() for m in map(NUM.match, a.split("Statements:")[0].splitlines()) if m) if "Facts:" in a else {}
            for m in x["messages"]:
                if m["role"] != "user":
                    continue
                for line in m["content"].splitlines():
                    if not DENY.search(line):
                        continue
                    n = NUM.match(line)
                    if n and n.group(1) in labels:
                        lab = labels[n.group(1)].strip()
                        key = lab if lab == "unknown" else W.pred_pol(re.sub(r"\s", "", lab))
                        t = W.tpl(n.group(2))
                        numbered.setdefault(key, Counter())[t] += 1
                        example.setdefault(t, n.group(2))
                    else:
                        n = n.group(1) if n else None
                        listed = n is not None and re.search(rf"^\[{n}\]", a, re.M) is not None
                        elsewhere[f"{stage}|{x['meta'].get('task')}|listed as a fact: {listed}"] += 1
    print(json.dumps({"numbered": {k: {"sentences": sum(c.values()), "wordings": len(c),
                                       "list": [[t, n, example[t]] for t, n in sorted(c.items(), key=lambda z: (-z[1], z[0]))]}
                                   for k, c in sorted(numbered.items())},
                      "elsewhere": [[k, n] for k, n in sorted(elsewhere.items(), key=lambda z: (-z[1], z[0]))]}, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
