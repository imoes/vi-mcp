"""Unit tests for kit 38 (PREREG_kit38), no model needed.
usage: test_kit38.py SEED_PKG.py EVAL_KIT38.jsonl EVAL_KIT37.jsonl KIT37_ANSWERS_RUN34.jsonl

Checks:
- per subset counts; ids unique; CAL worlds are none of the 40 kit37 worlds;
- E1/E2/E4/C keep the kit37 prompt byte for byte (C, E4: the C/B2 messages; E1/E2: the C messages); E3 = C minus one author sentence;
- every forced prefix states exactly its target facts (one line per prompt sentence, "unknown" for the dropped one);
- every E1/E2 edit changes the solver verdict; E3's target has no author for its statement;
- the forced-prefix format equals the model's own Facts block on the kit37 C answers of run 34 (40/40 measured 28.11.2026);
- the scorer on synthetic answers: perfect -> E1 block 40, E2 j_only 40, E4 40/40, identity 10/10; prompt-following -> E1 prompt 40;
- phil_answers_k38.own_block cuts at the end of the Statements line."""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_kit38 as b  # noqa: E402
import score_k38 as S  # noqa: E402

pkg = b.b37.load_pkg(sys.argv[1])
items = [json.loads(l) for l in open(sys.argv[2])]
k37 = {json.loads(l)["id"]: json.loads(l) for l in open(sys.argv[3])}
a34 = {json.loads(l)["id"]: json.loads(l) for l in open(sys.argv[4])}
pt = b.pt
fails = []


def check(name, cond, detail=""):
    if not cond:
        fails.append(f"{name}: {detail}")


by = {(x["meta"]["subset"], x["meta"]["world"]): x for x in items}
cnt = {s: sum(x["meta"]["subset"] == s for x in items) for s in ("CAL", "CALF", "C", "E1", "E2", "E3", "E4")}
check("counts", cnt == {"CAL": 10, "CALF": 10, "C": 40, "E1": 40, "E2": 40, "E3": 40, "E4": 40}, cnt)
check("ids unique", len({x["id"] for x in items}) == len(items))
k37w = {k37[f"kit37:C:{w}"]["meta"]["world_facts"] for w in range(40)}
check("CAL not kit37 (sorted)", not ({"\n".join(sorted(by["CAL", k]["meta"]["facts"].splitlines())) for k in range(10)}
                                     & {"\n".join(sorted(v.splitlines())) for v in k37w}))
check("CALF order", all(items.index(by["CAL", k]) < items.index(by["CALF", k]) for k in range(10)))
check("CALF source", all(by["CALF", k]["force_own_from"] == by["CAL", k]["id"] for k in range(10)))
check("CALF prompt = CAL prompt", all(by["CALF", k]["messages"] == by["CAL", k]["messages"] for k in range(10)))

for w in range(40):
    c37, b237 = k37[f"kit37:C:{w}"], k37[f"kit37:B2:{w}"]
    for sub in ("C", "E1", "E2"):
        check(f"{sub} prompt {w}", by[sub, w]["messages"] == c37["messages"])
    check(f"E4 prompt {w}", by["E4", w]["messages"] == b237["messages"])
    u37 = [l for l in c37["messages"][1]["content"].splitlines() if re.match(r"^\[\d+\] ", l)]
    u3 = [l for l in by["E3", w]["messages"][1]["content"].splitlines() if re.match(r"^\[\d+\] ", l)]
    strip = lambda ls: [re.sub(r"^\[\d+\] ", "", l) for l in ls]  # noqa: E731
    gone = [l for l in strip(u37) if l not in strip(u3)]
    check(f"E3 one sentence {w}", len(u3) == len(u37) - 1 and len(gone) == 1, gone)
    e3 = by["E3", w]
    check(f"E3 no author {w}", not re.search(rf"^author\({e3['meta']['statement']},", e3["meta"]["facts"], re.M))
    world = b.world_of(c37)
    v0 = b.b37.verdict_key(pt.verdict(pkg, world))
    for sub in ("E1", "E2"):
        x = by[sub, w]
        tgt = [tuple([m.group(1)] + [a.strip() for a in m.group(2).split(",")]) for m in
               (re.match(r"^(\w+)\((.*)\)$", l) for l in x["meta"]["facts"].splitlines()) if m]
        check(f"{sub} changes verdict {w}", b.b37.verdict_key(pt.verdict(pkg, tgt)) != v0)
        lines = x["force_prefix"].split("\n\n")[0].splitlines()[1:]
        stated = sorted(l.split("] ", 1)[1] for l in lines if not l.endswith("unknown"))
        check(f"{sub} prefix = target {w}", stated == sorted(x["meta"]["facts"].splitlines()), (stated, x["meta"]["facts"]))
        check(f"{sub} prefix one line per sentence {w}", len(lines) == len(u37))
    x2 = by["E2", w]
    check(f"E2 no self-evidence {w}", not re.search(rf"^line\({x2['meta']['statement']}, \w+, \w+, {x2['meta']['j']}\)$",
                                                    x2["meta"]["facts"], re.M))
    x4 = by["E4", w]
    lines = x4["force_prefix"].split("\n\n")[0].splitlines()[1:]
    check(f"E4 prefix = gold {w}", sorted(l.split("] ", 1)[1] for l in lines) == sorted(b237["meta"]["facts"].splitlines()))
    # format: the gold-rendered block equals run 34's own C block
    t = a34[c37["id"]]["tuned"]
    own = t[:t.index("Statements:")] + t[t.index("Statements:"):].split("\n")[0]
    sf = [[b.parse_fact(f) for f in s["facts"]] for s in c37["meta"]["sentences"]]
    check(f"format = own block run34 {w}", own == b.prefix(sf, world))

# scorer on synthetic answers
def perfect(x):
    return {"id": x["id"], "tuned": (x.get("force_prefix") or "") + "\n\n" + pt.speak(pkg, x["meta"]["gold"]), "tuned_finish": "stop"}


ans = {x["id"]: perfect(x) for x in items}
r = S.score(pkg, items, ans)
check("perfect identity", r["identity"]["same_verdict"] == "10/10" and r["identity"]["valid"], r["identity"])
check("perfect E1", r["E1"]["block"] == 40, r["E1"])
check("perfect E2", r["E2"]["j_only"] == 40 and r["E2"]["world_exact_vs_block"] == 40, r["E2"])
check("perfect E3 none named", r["E3"]["author_named"] == "0/40" and r["E3"]["world_exact"] == "40/40", r["E3"])
check("perfect E4", r["E4"]["world_exact"] == "40/40", r["E4"])
check("perfect C", r["C"]["world_exact"] == "40/40", r["C"])
prompt = dict(ans)
for w in range(40):
    x = by["E1", w]
    prompt[x["id"]] = {"id": x["id"], "tuned": x["force_prefix"] + "\n\n" + pt.speak(pkg, pt.verdict(pkg, b.world_of(k37[f"kit37:C:{w}"]))),
                       "tuned_finish": "stop"}
    x = by["E2", w]
    prompt[x["id"]] = {"id": x["id"], "tuned": x["force_prefix"] + "\n\n" + pt.speak(pkg, pt.verdict(pkg, b.world_of(k37[f"kit37:C:{w}"]))),
                       "tuned_finish": "stop"}
r2 = S.score(pkg, items, prompt)
check("prompt-following E1", r2["E1"]["prompt"] == 40, r2["E1"])
check("prompt-following E2 i_only", r2["E2"]["i_only"] == 40, r2["E2"])
dec = S.decide({"run34": r2, "run35": r2})
check("decision prompt", dec["E1"].startswith("prompt-mediated") and dec["E2"].startswith("prompt-mediated"), dec)

sys.argv = ["x"]
src = (HERE / "phil_answers_k38.py").read_text()
ns = {}
exec(compile(src.split("def main")[0].replace("import torch", "").replace("from peft import PeftModel", "")
             .replace("from transformers import AutoModelForCausalLM, AutoTokenizer", ""), "k38", "exec"), ns)
check("own_block", ns["own_block"]("Facts:\n[1] closed(s1)\n\nStatements: s1\n\nCount:\nx") == "Facts:\n[1] closed(s1)\n\nStatements: s1")
check("own_block none", ns["own_block"]("Facts:\n[1] closed(s1)") is None)

print("ALL OK" if not fails else "FAIL\n" + "\n".join(fails[:25]))
sys.exit(1 if fails else 0)
