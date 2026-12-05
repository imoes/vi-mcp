"""Kit 31 (draft 18.11.2026, PLAN30.md): the findings of run 30 folded into one kit — no new run per finding.

  H1 (met in 30ag): worlds of up to 10 statements and programs of 7–12 rules in training close the length gap → kept from kit 30a.
  H5 (30ag lost short worlds: judge_more 158 → 144, −14/+0): kit 30 spread the same row count over 1–10 statements, so 1–3-statement
      worlds lost 30 % of their rows and rare duties up to 53 %. Fix: stage B = ALL rows of kit 27 (replay of the short worlds at their
      old volume) + kit 30a's worlds of 7–10 statements ON TOP — added, never redistributed.
  Prose fix: the generator wrote "X hosts Y some Y" (doubled object); every such phrase in prompts and answers becomes "X hosts some Y"
      (vi-mcp 0.69.9 fixed the generator itself).
  H4 (runs of near-identical rules): no longer an effect once lengths are covered → no run-shaped rows (no measured need).
  H7 (18.11.2026, hypothesis; option h7): 30ag skipped the adopt line in 34 % of short-world statements (run 27: 7 %), always as the
      last line of the statement's block — the trace made the model decide whether a line exists. With h7 every statement's block
      ends with its ask line and its adopt line, "→ not met" when neither conjunct holds (absence named, logic rule 3). The added
      lines name no duty, so the duties stay those of the solver (checked: the Duties line is untouched).
  Statement line: STMT = "copy" (kit30a, "Statements: s1, …, sN") or "count" (kit 27/30b, "… (N)") — decided by H2 (30ag vs 30bg on x2b).
Every evaluation world (eval.jsonl, judge_long/xlong/x2/x2b) is dropped from training, verbatim and up to renaming. The diagnostic
sets (language_runs, language_twins, language_long) are checked by rule normal form.
usage: build_kit31.py copy|count [h7]   → kit31<stmt>[h7]/ (scripts, eval and run.json from kit30a; training_runtime from vi-mcp 0.69.9)"""
import json, re, shutil, sys
from pathlib import Path
FT = Path(__file__).parent
STMT = sys.argv[1] if len(sys.argv) > 1 else "copy"
H7 = "h7" in sys.argv[2:]
assert STMT in ("copy", "count")
sys.path.insert(0, "/home/<user>/Dev/code/vi-mcp-router")  # 0.69.9: fixed prose generator, efficient fp32 attention in training_runtime
from clingo_object.clingo_prose import normal_rule  # noqa: E402
OUT = FT / (f"kit31{STMT}" + ("h7" if H7 else ""))
A27, A30 = FT / "kit27c", FT / "kit30a"
DOUBLED = re.compile(r"\b([A-Z]) ((?:[a-z]+ )+?)([A-Z]) some \3\b")


def fix_prose(text):
    return DOUBLED.sub(lambda m: f"{m.group(1)} {m.group(2)}some {m.group(3)}", text)


def anon(lines):
    names = {}
    def sub(m):
        names.setdefault(m.group(0), f"v{len(names)}"); return names[m.group(0)]
    return frozenset(re.sub(r"\b(?:s\d+|fam_[a-z]|doc_[a-z]|url_[a-z]|[a-z])\b(?=[,)])", sub, x) for x in sorted(lines))


def fset(text):
    return frozenset(x.replace(" ", "") for x in (text or "").splitlines() if x.strip())


def statements_line(ans, facts):
    """the line in the requested form: copy = without the count, count = "(N)" after the last id"""
    if STMT == "copy":
        return re.sub(r"^(Statements: [^\n]*?) \(\d+\)$", r"\1", ans, flags=re.M)
    def addn(m):
        ids = [x.strip() for x in m.group(1).split(",") if x.strip()]
        return f"Statements: {m.group(1)} ({len(ids)})"
    return re.sub(r"^Statements: ([^\n(]*?)$", addn, ans, flags=re.M)


def full_trace(ans, counts):
    """H7: every statement block of the Duty check ends with an ask line and an adopt line (written "→ not met" when they did not
    exist); the value for the ask line comes from the answer's own Value check ("sX: … → V; acceptance")."""
    if "Duty check:\n" not in ans:
        return ans
    head, rest = ans.split("Duty check:\n", 1)
    block, sep, tail = rest.partition("\n\n")
    vc = ans.split("Value check:", 1)[1] if "Value check:" in ans else ""
    vals = dict(re.findall(r"^(s\d+): [^\n]*?→ ([tfbn]);", vc, re.M))
    vals.update({sx: "none" for sx in re.findall(r"^(s\d+): [^\n]*?→ no value", vc, re.M)})  # duty_trace.py writes "value none"
    out, order = [], []
    groups = {}
    for line in block.split("\n"):
        m = re.match(r"(s\d+):", line)
        if not m:
            counts["h7 unparsed line"] = counts.get("h7 unparsed line", 0) + 1
            return ans
        if m.group(1) not in groups:
            order.append(m.group(1)); groups[m.group(1)] = []
        groups[m.group(1)].append(line)
    for sx in order:
        g = groups[sx]
        has_ask = any(re.match(rf"{sx}: value [^\n]*peer offers", l) for l in g)
        adopt = [l for l in g if l.startswith(f"{sx}: foreign")]
        body = [l for l in g if l not in adopt]
        if not has_ask:
            if sx not in vals:
                counts["h7 no value"] = counts.get("h7 no value", 0) + 1
                return ans
            body.append(f"{sx}: value {vals[sx]}, peer offers no → not met, no ask")
            counts["h7 ask lines added"] = counts.get("h7 ask lines added", 0) + 1
        if not adopt:
            adopt = [f"{sx}: foreign no, unreviewed no → not met, no adopt rule"]
            counts["h7 adopt lines added"] = counts.get("h7 adopt lines added", 0) + 1
        out += body + adopt
    return head + "Duty check:\n" + "\n".join(out) + sep + tail


# ---- evaluation worlds and held-out rules (never in training)
evw = set()
for f in ["eval_judge_long.jsonl", "eval_judge_xlong.jsonl", "eval_judge_x2.jsonl", "eval_judge_x2b.jsonl"]:
    for l in open(FT / f):
        s = fset(json.loads(l)["meta"]["facts"]); evw |= {s, anon(s)}
for l in open(A30 / "eval/eval.jsonl"):
    m = json.loads(l).get("meta") or {}
    if m.get("facts"):
        s = fset(m["facts"]); evw |= {s, anon(s)}
held_rules = set()
# language_long is NOT filtered: 98 of its 169 rules already occur in kit 30a's training (build_kit30 kept them out of the new rows
# only), so filtering now would make kit 31's stage A differ from kit 30's — it stays "unseen programs, partly seen rules", named.
for f in ["language_runs.jsonl", "language_twins.jsonl"]:
    for l in open(FT / f):
        e = json.loads(l)
        code = e["gold_text"] if e["meta"]["task"] == "write_rules" else e["messages"][-1]["content"].split("\n", 1)[1]
        # only "<=" rules: the diagnostic sets were checked against training for those; their never(…) base lines are common in the
        # training data (both arms of a pair share them, so the comparison is not biased) — filtering them dropped 509 stage-A rows
        held_rules |= {normal_rule(x) for x in code.splitlines() if "<=" in x}


def leaks(r):
    m = r.get("meta") or {}
    if m.get("facts"):
        s = fset(m["facts"])
        if s in evw or anon(s) in evw:
            return "eval world"
    for msg in r["messages"]:
        for x in msg["content"].splitlines():
            if "<=" in x and len(x) < 200:
                try:
                    if normal_rule(x) in held_rules:
                        return "held-out rule"
                except Exception:  # noqa: BLE001
                    pass
    return None


def clean(rows, counts):
    out = []
    for r in rows:
        why = leaks(r)
        if why:
            counts[why] = counts.get(why, 0) + 1
            continue
        for msg in r["messages"]:
            new = fix_prose(msg["content"])
            counts["prose fixed"] = counts.get("prose fixed", 0) + (new != msg["content"])
            msg["content"] = new
        out.append(r)
    return out


if OUT.exists():
    shutil.rmtree(OUT)
shutil.copytree(A30, OUT, ignore=shutil.ignore_patterns("out", "split", "*.log", "preparation-*.json", "__pycache__"))
(OUT / "split").mkdir()
shutil.copy("/home/<user>/Dev/code/vi-mcp-router/vi_mcp/training_runtime.py", OUT / "training_runtime.py")
for f in ["eval_judge_x2b.jsonl", "language_runs.jsonl", "language_twins.jsonl"]:
    shutil.copy(FT / f, OUT / "eval" / f)
report = {"stmt": STMT, "h7": H7}
# ---- stage A: kit 30a (kit 24 rows + 600 rows of 5–12 rules), prose fixed
ca = {}
rows_a = clean([json.loads(l) for l in open(A30 / "split/train.jsonl")], ca)
(OUT / "split/train.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows_a), encoding="utf-8")
report["stage_a"] = {"rows": len(rows_a), **ca}
# ---- stage B: every row of kit 27 + kit 30a's worlds of 7–10 statements
cb = {}
rows27 = [json.loads(l) for l in open(A27 / "split/logic.train.jsonl")]
long30 = [r for r in (json.loads(l) for l in open(A30 / "split/logic.train.jsonl"))
          if ((r.get("meta") or {}).get("gold") or {}).get("subjects") and len(r["meta"]["gold"]["subjects"]) >= 7]
rows_b = clean(rows27 + long30, cb)
for r in rows_b:
    r["messages"][-1]["content"] = statements_line(r["messages"][-1]["content"], (r.get("meta") or {}).get("facts"))
    if H7:
        before = r["messages"][-1]["content"]
        r["messages"][-1]["content"] = full_trace(before, cb)
        duties = lambda t: t.rsplit("Duties:", 1)[-1] if "Duties:" in t else ""
        assert duties(before) == duties(r["messages"][-1]["content"]), r["messages"][-1]["content"][:300]
(OUT / "split/logic.train.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows_b), encoding="utf-8")
for f in ("test.jsonl", "logic.test.jsonl"):
    shutil.copy(A30 / "split" / f, OUT / "split" / f)
by_n = {}
for r in rows_b:
    g = (r.get("meta") or {}).get("gold") or {}
    if g.get("subjects"):
        by_n[len(g["subjects"])] = by_n.get(len(g["subjects"]), 0) + 1
report["stage_b"] = {"rows": len(rows_b), "from_kit27": len(rows27), "long_from_kit30a": len(long30), "worlds_by_statements": dict(sorted(by_n.items())), **cb}
lines = [re.search(r"^Statements:.*$", r["messages"][-1]["content"], re.M) for r in rows_b]
report["statement_line_example"] = next(m.group(0) for m in lines if m)
report["doubled_left"] = sum(bool(DOUBLED.search(m["content"])) for r in rows_a + rows_b for m in r["messages"])
(OUT / "BUILD31.json").write_text(json.dumps(report, indent=1, ensure_ascii=False))
print(json.dumps(report, indent=1, ensure_ascii=False))
