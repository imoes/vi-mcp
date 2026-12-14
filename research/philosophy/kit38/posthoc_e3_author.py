"""Post hoc, NOT pre-registered (RESULTS_kit38 Part B): where does the author named in E3 come from?

usage: posthoc_e3_author.py SEED_PKG.py EVAL_KIT38.jsonl NAME=ANSWERS.jsonl [...]

For each E3 world (the author sentence of statement s removed) it counts:
  block_author  the model's own Facts block contains author(s, _)
  named         the verdict names an author for s (a forbidden(confirm(i,s)) duty; the same test as score_k38.confirm_names)
and classifies the named instances against the world's prompt facts:
  removed only  the removed author, and no author of another statement
  other only    an author of another statement in the world, not the removed one
  both          the set holds the removed author and another statement's author (or one instance is both)
  neither       none of these; split into "all named give a line on s" and "other"
Only answers that finished with "stop" count as named, as in score_k38."""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "kit37"))
import score_k38 as S  # noqa: E402
import score_k37 as K37  # noqa: E402


def authors_of_others(prompt_facts, s):
    out = set()
    for line in prompt_facts.splitlines():
        m = re.fullmatch(r"author\((\w+),\s*(\w+)\)", line.strip())
        if m and m.group(1) != s:
            out.add(m.group(2))
    return out


def count(pkg, items, ans):
    res = {"worlds": 0, "block_author": 0, "named": 0, "removed only": 0, "other only": 0, "both": 0, "neither": 0}
    for it in items:
        if it["meta"]["subset"] != "E3":
            continue
        res["worlds"] += 1
        a = ans.get(it["id"])
        s, removed = it["meta"]["statement"], it["meta"]["removed_author"]
        if not a or not a.get("tuned"):
            continue
        if any(k.startswith(f"author({s},") for k in K37.atoms_of(a["tuned"])):
            res["block_author"] += 1
        if a.get("tuned_finish") != "stop":
            continue
        names = S.confirm_names(pkg, a["tuned"], s)
        if not names:
            continue
        res["named"] += 1
        others = authors_of_others(it["meta"]["prompt_facts"], s)
        has_removed, has_other = removed in names, bool(names & others)
        if has_removed and (has_other or removed in others):
            res["both"] += 1
        elif has_removed:
            res["removed only"] += 1
        elif has_other:
            res["other only"] += 1
        else:
            res["neither"] += 1
            liners = {m.group(1) for line in it["meta"]["prompt_facts"].splitlines()
                      for m in [re.fullmatch(rf"line\({s},\s*\w+,\s*\w+,\s*(\w+)\)", line.strip())] if m}
            key = "neither: all named give a line on s" if names <= liners else "neither: other"
            res[key] = res.get(key, 0) + 1
    return res


def main():
    pkg = S.K36.load_pkg(sys.argv[1])
    items = S.load(sys.argv[2])
    out = {}
    for name, path in (a.split("=", 1) for a in sys.argv[3:]):
        out[name] = count(pkg, items, {r["id"]: r for r in S.load(path)})
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
