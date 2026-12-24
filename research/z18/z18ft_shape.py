"""Template skeleton of provergen-5000.json: item text masked; only shapes seen >= 50 times are printed (template, not item text)."""
import json, re, sys
from collections import Counter
recs = json.load(open(sys.argv[1], encoding="utf-8"))
ins, out, tail, keys = Counter(), Counter(), Counter(), Counter()
for r in recs:
    keys[tuple(sorted(r))] += 1
    t = r["instruction"]
    m = re.fullmatch(r"(?s)(.*?Context:\n)(.*?)(\n\nQuestion: )(.*?)(\?)( .*?)(\n\nOptions:\n)(.*)", t)
    if not m:
        ins["NOMATCH"] += 1
        continue
    q = m.group(4)
    stem = q[:q.find(",")] if "," in q else "<noComma>"
    ins[(m.group(1), m.group(3), stem, m.group(7), m.group(8))] += 1
    o = r["output"]
    i = o.rfind("correct option is")
    tail["none" if i < 0 else re.sub(r"[A-Za-z]{2,}", "w", o[i:i+40]) ] += 1
for k, v in keys.items(): print("keys", v, k)
for k, v in ins.most_common():
    if v >= 50 or k == "NOMATCH": print("ins", v, repr(k))
print("ins shapes total", len(ins), "items in shapes<50:", sum(v for v in ins.values() if v < 50))
for k, v in tail.most_common():
    if v >= 50: print("tail", v, repr(k))
print("tail shapes", len(tail), "in shapes<50:", sum(v for v in tail.values() if v < 50))
print("system", Counter(r["system"] for r in recs).most_common(1)[0][1], "input distinct", len({r["input"] for r in recs}))
