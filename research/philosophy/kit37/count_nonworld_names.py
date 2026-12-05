r"""POST HOC (28.11.2026, after the frozen scoring; no decision): statement names in the Facts block that are not statements of the
item's world. Two definitions, reported side by side so that they can be checked against each other.

usage: count_nonworld_names.py EVAL_KIT37.jsonl NAME=ANSWERS.jsonl [...]

Common: the Facts block is the answer text before "Statements:"; a Facts line is a line matching ^\[(\d+)\]\s*(.*)$ in that block.
The world's statements are the s-names (s followed by digits) in meta.world_facts.

D1 (Z4, used for the numbers in DIARY_Z4 (c) at 18:43Z):
  denominator = Facts lines whose atom has a FIRST argument matching s\w* ; bad = that first argument is not a world statement.
  ("s" alone and "sB" count; a statement name in a later argument, e.g. verified(url_a, s9), is not looked at.)
D2 (coordinator's definition, as relayed 28.11.2026):
  denominator = all Facts lines; bad = some argument (any position) matches s[0-9A-Za-z]+ and is not a world statement.
D2s (D2 plus the bare name "s"): as D2, but an argument equal to "s" also counts as a statement name."""
import json
import re
import sys
from collections import defaultdict

LINE = re.compile(r"^\[(\d+)\]\s*(.*)$", re.M)
ATOM = re.compile(r"^\s*(\w+)\((.*)\)")


def args_of(line):
    m = ATOM.match(line)
    return [a.strip() for a in m.group(2).split(",")] if m else []


def main():
    items = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
    out = {}
    for name, path in (a.split("=", 1) for a in sys.argv[2:]):
        ans = {json.loads(l)["id"]: json.loads(l) for l in open(path) if l.strip()}
        cnt = defaultdict(lambda: {"D1": [0, 0], "D2": [0, 0], "D2s": [0, 0]})
        for x in items:
            sub = x["meta"]["subset"]
            world = set(re.findall(r"\b(s\d+)\b", x["meta"]["world_facts"]))
            block = ans.get(x["id"], {}).get("tuned", "").split("Statements:")[0]
            for _n, line in LINE.findall(block):
                a = args_of(line)
                c = cnt[sub]
                if a and re.fullmatch(r"s\w*", a[0]):
                    c["D1"][1] += 1
                    c["D1"][0] += a[0] not in world
                c["D2"][1] += 1
                c["D2"][0] += any(re.fullmatch(r"s[0-9A-Za-z]+", v) and v not in world for v in a)
                c["D2s"][1] += 1
                c["D2s"][0] += any((re.fullmatch(r"s[0-9A-Za-z]+", v) or v == "s") and v not in world for v in a)
        out[name] = {sub: {k: f"{v[0]}/{v[1]}" for k, v in d.items()} for sub, d in sorted(cnt.items())}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
