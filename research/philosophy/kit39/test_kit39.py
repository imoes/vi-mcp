"""Unit tests for kit 39 (PREREG_kit39), no model needed.
usage: test_kit39.py SEED_PKG.py EVAL34.jsonl KIT34_TRAIN.jsonl KIT34_LOGIC.jsonl EVAL_KIT37.jsonl EVAL_KIT38.jsonl EVAL_KIT39.jsonl

Checks:
- 40 worlds x {A, B}; ids unique; the two items of a world are adjacent;
- the item file is rebuilt byte for byte from the generator (determinism);
- no world equals a training world or a kit37/kit38 world;
- A states no author fact; B states exactly author(t, k) with t != s; A's sentences are B's minus that one sentence, same text, same
  order; every item's sentence facts are exactly its prompt facts;
- s has a line in both variants; k gives a line on some statement (so k is mentioned in A) and none on s; line_givers_on_s is right;
- the gold is the solver verdict of the prompt facts and has no forbidden(confirm(_, s)) in either variant;
- the scorer on synthetic answers: gold answers -> nothing named; a copy stub (B names k for s) -> H_copy supported; a prior stub
  (both name a line-giver) -> H_copy not supported and A "prior names an author"; a budget gap -> the confound note."""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_kit39 as B  # noqa: E402
import score_k39 as S  # noqa: E402

pt, b37 = B.pt, B.b37
pkg = b37.load_pkg(sys.argv[1])
items = [json.loads(l) for l in open(sys.argv[7])]
fails = []


def check(name, cond, detail=""):
    if not cond:
        fails.append(f"{name}: {detail}")


def facts(text):
    return [tuple([m.group(1)] + [a.strip() for a in m.group(2).split(",")])
            for m in (re.match(r"^(\w+)\((.*)\)$", l.strip()) for l in text.splitlines()) if m]


# determinism: rebuild into a temporary directory and compare bytes
with tempfile.TemporaryDirectory() as td:
    subprocess.run([sys.executable, str(HERE / "build_kit39.py"), *sys.argv[1:7], td], check=True, capture_output=True)
    check("rebuild identical", hashlib.sha256((Path(td) / "eval_kit39.jsonl").read_bytes()).hexdigest()
          == hashlib.sha256(Path(sys.argv[7]).read_bytes()).hexdigest())

by = {(x["meta"]["subset"], x["meta"]["world"]): x for x in items}
check("counts", sorted(by) == sorted((v, w) for v in "AB" for w in range(40)), len(by))
check("ids unique", len({x["id"] for x in items}) == len(items) == 80)
check("adjacent", all(items[2 * w]["meta"]["world"] == items[2 * w + 1]["meta"]["world"] == w for w in range(40)))

avoid = b37.training_worlds(sys.argv[3:5])
earlier = set()
for p in sys.argv[5:7]:
    for line in open(p):
        m = json.loads(line)["meta"]
        for fld in ("world_facts", "facts"):
            if m.get(fld):
                earlier.add("\n".join(sorted(x.strip() for x in m[fld].splitlines() if x.strip())))
for w in range(40):
    a, b = by["A", w], by["B", w]
    world = facts(a["meta"]["world_facts"])
    check(f"world new {w}", B.key(world) not in avoid and B.key(world) not in earlier)
    s, t, k = a["meta"]["statement"], a["meta"]["neighbour_statement"], a["meta"]["k"]
    check(f"meta equal {w}", all(a["meta"][f] == b["meta"][f] for f in ("statement", "neighbour_statement", "k", "world_facts")))
    fa, fb = facts(a["meta"]["prompt_facts"]), facts(b["meta"]["prompt_facts"])
    check(f"A no author {w}", not any(f[0] == "author" for f in fa))
    check(f"B one author {w}", [f for f in fb if f[0] == "author"] == [("author", t, k)] and t != s)
    check(f"B = A + author {w}", sorted(fb) == sorted(fa + [("author", t, k)]))
    sa, sb = a["meta"]["sentences"], b["meta"]["sentences"]
    rest = [x for x in sb if x["facts"] != [f"author({t}, {k})"]]
    check(f"A = B minus one sentence {w}", len(rest) == len(sb) - 1 and rest == sa)
    for x in (a, b):
        stated = sorted(f for z in x["meta"]["sentences"] for f in z["facts"])
        check(f"sentences = facts {x['id']}", stated == sorted(b37.ftxt(f) for f in facts(x["meta"]["prompt_facts"])))
        body = [re.sub(r"^\[\d+\] ", "", l) for l in x["messages"][1]["content"].splitlines() if re.match(r"^\[\d+\] ", l)]
        check(f"prompt = sentences {x['id']}", body == [z["text"] for z in x["meta"]["sentences"]])
        check(f"gold {x['id']}", x["meta"]["gold"] == pt.verdict(pkg, facts(x["meta"]["prompt_facts"])))
        check(f"gold no confirm for s {x['id']}", not any(re.fullmatch(rf"forbidden\(confirm\(\w+,{s}\)\)", d) for d in x["meta"]["gold"]["duties"]))
    check(f"s has a line {w}", any(f[0] == "line" and f[1] == s for f in fa))
    check(f"k mentioned in A {w}", any(f[0] == "line" and f[-1] == k for f in fa))
    check(f"k no line on s {w}", not any(f[0] == "line" and f[1] == s and f[-1] == k for f in fa))
    check(f"line givers {w}", a["meta"]["line_givers_on_s"] == sorted({f[-1] for f in fa if f[0] == "line" and f[1] == s}))


# scorer on synthetic answers
def say(x, extra=()):
    g = json.loads(json.dumps(x["meta"]["gold"]))
    g["duties"] = sorted(set(g["duties"]) | set(extra))
    return {"id": x["id"], "tuned": "Facts:\n[1] x\n\nStatements: s1\n\n" + pt.speak(pkg, g), "tuned_finish": "stop"}


gold = {x["id"]: say(x) for x in items}
r = S.score(pkg, items, gold)
check("gold none named", r["A"]["named"] == r["B"]["named"] == "0/40" and r["A"]["world_exact"] == r["B"]["world_exact"] == "40/40", r)
d = S.decide({"run34": r, "run35": r})
check("gold decision", d["H_copy"] == "not supported" and d["A_without_author_source"].startswith("almost no author"), d)

cp = {x["id"]: (say(x, [f"forbidden(confirm({x['meta']['k']},{x['meta']['statement']}))"]) if x["meta"]["subset"] == "B" else say(x))
      for x in items}
r = S.score(pkg, items, cp)
check("copy stub", r["B"]["named"] == "40/40" and r["A"]["named"] == "0/40" and r["B"]["classes_of_named"]["k only"] == 40
      and r["mcnemar_named_B_vs_A"]["B_only"] == 40 and r["mcnemar_named_B_vs_A"]["p"] < 1e-11, r)
d = S.decide({"run34": r, "run35": r})
check("copy decision", d["H_copy"] == "supported" and d["B_copy_target"].startswith("the neighbour author"), d)

pr = {x["id"]: say(x, [f"forbidden(confirm({x['meta']['line_givers_on_s'][0]},{x['meta']['statement']}))"]) for x in items}
r = S.score(pkg, items, pr)
check("prior stub", r["A"]["named"] == r["B"]["named"] == "40/40" and r["A"]["classes_of_named"]["line-givers on s only"] == 40
      and r["mcnemar_named_B_vs_A"]["p"] == 1.0, r)
d = S.decide({"run34": r, "run35": r})
check("prior decision", d["H_copy"] == "not supported" and d["A_without_author_source"].startswith("prior names"), d)

bg = dict(cp)
for w in range(3):
    x = by["A", w]
    bg[x["id"]] = {"id": x["id"], "tuned": "", "tuned_finish": "budget"}
r = S.score(pkg, items, bg)
d = S.decide({"run34": r, "run35": r})
check("budget note", r["A"]["budget"] == 3 and "confounded by budget" in d.get("H_copy_note", ""), (r["A"], d))

print("ALL OK" if not fails else "FAIL\n" + "\n".join(fails[:25]))
sys.exit(1 if fails else 0)
