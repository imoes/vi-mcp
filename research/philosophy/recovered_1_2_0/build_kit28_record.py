"""Run 28 kit (17.11.2026): run 23 + ONE change — a statement list line before the count.

Why: on judge_long (4–5 statements, training 1–3) run 20b read every statement (Facts and Count name s4/s5) but its "Totals:" block
stopped after s3 in 36 of 40 worlds — the per-statement enumeration learned a length, not a loop (Anil et al. 2207.04901). An index
hint makes the loop's range explicit (Zhou et al. 2310.16028, RASP-L): the model first copies the statement ids from its own Facts
block ("Statements: s1, s2, s3 (3)"), and every later per-statement block runs over that list. Training worlds stay 1–3 statements,
so judge_long remains a length-extrapolation test; same rows, same order, same seeds as kit 23 — 28 vs 23 measures this line only.
The line is checked: its ids are exactly the subjects of the gold facts. usage: build_kit28.py"""
import json, re, shutil
from pathlib import Path

FT = Path(__file__).parent
K23, K28 = FT / "kit23", FT / "kit28"
SUBJ = re.compile(r"^(?:\[\d+\]\s*)?(?:author|line|source|closed|peer_offers|foreign|unreviewed)\((s\d+)")


def statements(facts_block: str) -> list[str]:
    ids = set()
    for line in facts_block.splitlines():
        for part in line.split(";"):
            m = SUBJ.match(re.sub(r"^\s*\[\d+\]\s*", "", part.strip()))
            if m:
                ids.add(m.group(1))
    return sorted(ids, key=lambda s: int(s[1:]))


def add_line(answer: str, gold_facts: str | None) -> tuple[str, bool]:
    if "\n\nCount:\n" not in answer or not answer.startswith("Facts:"):
        return answer, False
    facts_block, rest = answer.split("\n\nCount:\n", 1)
    ids = statements(facts_block)
    if gold_facts is not None:  # the list must be exactly the subjects of the gold facts
        assert ids == statements(gold_facts), (ids, gold_facts[:200])
    line = f"Statements: {', '.join(ids)} ({len(ids)})" if ids else "Statements: none (0)"
    return f"{facts_block}\n\n{line}\n\nCount:\n{rest}", True


if K28.exists():
    shutil.rmtree(K28)
shutil.copytree(K23, K28, ignore=shutil.ignore_patterns("out", "__pycache__", "*.log", "READY"))
changed = {}
for f in ("split/logic.train.jsonl", "split/logic.test.jsonl"):
    rows, n = [], 0
    for l in open(K23 / f, encoding="utf-8"):
        r = json.loads(l)
        gold = (r.get("meta") or {}).get("facts")
        a, did = add_line(r["messages"][-1]["content"], gold)
        r["messages"][-1]["content"] = a
        n += did
        rows.append(r)
    with open(K28 / f, "w", encoding="utf-8") as out:
        out.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    changed[f] = {"rows": len(rows), "with_statement_line": n}
run = json.load(open(K28 / "run.json", encoding="utf-8"))
run["kit"] += " | run 28: statement list line before the count (index hint; training worlds still 1–3 statements)"
run["run28"] = changed
json.dump(run, open(K28 / "run.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(json.dumps(changed))
