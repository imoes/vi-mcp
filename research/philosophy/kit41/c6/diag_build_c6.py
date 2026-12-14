"""kit41 C6 build diagnostic (after the frozen build stopped on its own assert, 03.12.2026): runs build_c6's selection and mutation
unchanged and records, by mutation kind, which changed answers trace120 cannot write. Writes nothing into a kit.

usage: diag_build_c6.py CLINGO_OBJECT_ROOT KIT35_DIR   -> JSON on stdout"""
import json, random, sys
from collections import Counter
sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2], "/nonexistent"]
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
import build_c6 as B
from pathlib import Path
pkg = B.pk.PACKAGE
answer = B.trace120.build(B.ph, B.pt)
src = Path(sys.argv[2])
rows = [json.loads(l) for l in open(src / "split/logic.train.jsonl", encoding="utf-8")]
judge = [k for k, r in enumerate(rows) if (r.get("meta") or {}).get("task") == "judge" and r["messages"][0]["content"].startswith("You are a member of an AI collective")]
chosen = sorted(random.Random(B.SEED).sample(judge, len(judge) // 2))
ok, fail, kinds, ex = Counter(), Counter(), Counter(), {}
nocand = 0
for k in chosen:
    r = rows[k]; facts = B.tuples(r["meta"]["facts"])
    got = B.mutate(pkg, facts, random.Random(B.SEED + k))
    if got is None:
        nocand += 1; continue
    kind, before, after, mut = got
    want = r["messages"][-1]["content"]
    reading = "Facts:\n" if want.startswith("Facts:\n\n\n") else want.split("\n\n", 1)[0]
    assert answer(pkg, r["meta"]["facts"], reading, facts) == want
    try:
        answer(pkg, "\n".join(B.text_of(t) for t in mut), B.changed_reading(reading, before, after), mut)
        ok[kind] += 1
    except AssertionError as e:
        fail[kind] += 1
        ex.setdefault(kind, []).append({"row": k, "before": B.text_of(before), "after": B.text_of(after) if after else None})
print(json.dumps({"judge": len(judge), "chosen": len(chosen), "no_candidate": nocand, "ok": dict(ok), "fail": dict(fail), "fails": ex}, indent=1))
