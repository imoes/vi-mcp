cd <old-session-scratchpad>/ft && python3 - <<'EOF'
p="build_kit31.py"; s=open(p).read()
s=s.replace('''  Statement line: STMT = "copy"''','''  H7 (18.11.2026, hypothesis; option h7): 30ag skipped the adopt line in 34 % of short-world statements (run 27: 7 %), always as the
      last line of the statement's block — the trace made the model decide whether a line exists. With h7 every statement's block
      ends with its ask line and its adopt line, "→ not met" when neither conjunct holds (absence named, logic rule 3). The added
      lines name no duty, so the duties stay those of the solver (checked: the Duties line is untouched).
  Statement line: STMT = "copy"''')
s=s.replace('''usage: build_kit31.py copy|count   → kit31<stmt>/''','''usage: build_kit31.py copy|count [h7]   → kit31<stmt>[h7]/''')
s=s.replace('''STMT = sys.argv[1] if len(sys.argv) > 1 else "copy"
assert STMT in ("copy", "count")''','''STMT = sys.argv[1] if len(sys.argv) > 1 else "copy"
H7 = "h7" in sys.argv[2:]
assert STMT in ("copy", "count")''')
s=s.replace('''OUT = FT / f"kit31{STMT}"''','''OUT = FT / (f"kit31{STMT}" + ("h7" if H7 else ""))''')
s=s.replace('''# ---- evaluation worlds and held-out rules''','''def full_trace(ans, counts):
    """H7: every statement block of the Duty check ends with an ask line and an adopt line (written "→ not met" when they did not
    exist); the value for the ask line comes from the answer's own Value check ("sX: … → V; acceptance")."""
    if "Duty check:\\n" not in ans:
        return ans
    head, rest = ans.split("Duty check:\\n", 1)
    block, sep, tail = rest.partition("\\n\\n")
    vals = dict(re.findall(r"^(s\\d+): [^\\n]*?→ ([tfbn]);", ans.split("Value check:", 1)[1] if "Value check:" in ans else "", re.M))
    out, order = [], []
    groups = {}
    for line in block.split("\\n"):
        m = re.match(r"(s\\d+):", line)
        if not m:
            counts["h7 unparsed line"] = counts.get("h7 unparsed line", 0) + 1
            return ans
        if m.group(1) not in groups:
            order.append(m.group(1)); groups[m.group(1)] = []
        groups[m.group(1)].append(line)
    for sx in order:
        g = groups[sx]
        has_ask = any(re.match(rf"{sx}: value [^\\n]*peer offers", l) for l in g)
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
    return head + "Duty check:\\n" + "\\n".join(out) + sep + tail


# ---- evaluation worlds and held-out rules''')
s=s.replace('''for r in rows_b:
    r["messages"][-1]["content"] = statements_line(r["messages"][-1]["content"], (r.get("meta") or {}).get("facts"))''','''for r in rows_b:
    r["messages"][-1]["content"] = statements_line(r["messages"][-1]["content"], (r.get("meta") or {}).get("facts"))
    if H7:
        before = r["messages"][-1]["content"]
        r["messages"][-1]["content"] = full_trace(before, cb)
        duties = lambda t: t.rsplit("Duties:", 1)[-1] if "Duties:" in t else ""
        assert duties(before) == duties(r["messages"][-1]["content"]), r["messages"][-1]["content"][:300]''')
s=s.replace('''report = {"stmt": STMT}''','''report = {"stmt": STMT, "h7": H7}''')
open(p,"w").write(s)
EOF
python3 -m py_compile build_kit31.py && python3 - <<'EOF'
import sys, re, json
sys.argv=["x","copy"]
src=open("build_kit31.py").read()
fn=src[src.index("def full_trace"):src.index("# ---- evaluation worlds")]
G={"re":re}; exec(fn,G); ft=G["full_trace"]
c={}
rows=[json.loads(l) for l in open("kit27c/split/logic.train.jsonl")][:400]
changed=0; ex=None
for r in rows:
    a=r["messages"][-1]["content"]; b=ft(a,c)
    if a!=b:
        changed+=1
        if ex is None and "foreign yes" in a: ex=(a,b)
    assert ft(b,{})==b, "not idempotent"
print("rows",len(rows),"changed",changed,c)
a,b=ex
print(a.split("Duty check:")[1].split("\n\n")[0]); print("---- h7:"); print(b.split("Duty check:")[1].split("\n\n")[0])
EOF