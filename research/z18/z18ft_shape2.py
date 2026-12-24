import json, re, sys
from collections import Counter
recs = json.load(open(sys.argv[1], encoding="utf-8"))
c = Counter()
STEM = "Based on the above information, is the following statement true, false, or uncertain?"
for r in recs:
    t = r["instruction"]
    three = t.endswith("\n\nOptions:\nA) True\nB) False\nC) Uncertain\n")
    try:
        j = json.loads(r["output"]); c[("json_ok", three, tuple(sorted(j)))] += 1
        ans = j.get("answer")
    except Exception:
        c[("json_fail", three)] += 1; ans = None
    m = re.findall(r"correct option is: ([ABC])\.", r["output"])
    c[("phrase_eq_answer", three, bool(m) and m[-1] == ans)] += 1
    q = t.split("\n\nQuestion: ", 1)[1].split("\n\nOptions:\n", 1)[0]
    c[("stem", three, q.startswith(STEM + " "), q.count("?"))] += 1
    c[("ctx_has_blankline", three, "\n\n" in t.split("Context:\n", 1)[1].split("\n\nQuestion: ", 1)[0])] += 1
    c[("starts_Context", t.startswith("Context:\n"))] += 1
for k, v in sorted(c.items(), key=str): print(v, k)
d = json.load(open(sys.argv[2], encoding="utf-8"))
dc = Counter()
for r in d:
    dc[("keys", tuple(sorted(r)))] += 1
    dc[("stem", r["question"].startswith(STEM + " "), r["question"].count("?"))] += 1
    dc[("opts", tuple(r["options"]))] += 1
    dc[("ans_type", type(r["answer"]).__name__, len(r["answer"].strip()))] += 1
    dc[("id_type", type(r["id"]).__name__)] += 1
for k, v in sorted(dc.items(), key=str): print("dev", v, k)
