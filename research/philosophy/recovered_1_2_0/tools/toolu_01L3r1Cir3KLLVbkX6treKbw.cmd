cd <old-session-scratchpad>/ft && python3 - <<'EOF'
p="build_kit31.py"; s=open(p).read()
old='''    vals = dict(re.findall(r"^(s\\d+): [^\\n]*?→ ([tfbn]);", ans.split("Value check:", 1)[1] if "Value check:" in ans else "", re.M))'''
new='''    vc = ans.split("Value check:", 1)[1] if "Value check:" in ans else ""
    vals = dict(re.findall(r"^(s\\d+): [^\\n]*?→ ([tfbn]);", vc, re.M))
    vals.update({sx: "none" for sx in re.findall(r"^(s\\d+): [^\\n]*?→ no value", vc, re.M)})  # duty_trace.py writes "value none"'''
assert old in s; s=s.replace(old,new); open(p,"w").write(s)
EOF
python3 -m py_compile build_kit31.py && python3 - <<'EOF'
import sys, re, json
src=open("build_kit31.py").read()
fn=src[src.index("def full_trace"):src.index("# ---- evaluation worlds")]
G={"re":re}; exec(fn,G); ft=G["full_trace"]
for kit in ["kit27c/split/logic.train.jsonl","kit30a/split/logic.train.jsonl"]:
    c={}; n=0; ch=0
    for l in open(kit):
        r=json.loads(l); a=r["messages"][-1]["content"]; b=ft(a,c); n+=1; ch+=a!=b
        assert ft(b,{})==b
        d=lambda t: t.rsplit("Duties:",1)[-1]
        assert d(a)==d(b)
    print(kit, "rows",n,"changed",ch,c)
EOF