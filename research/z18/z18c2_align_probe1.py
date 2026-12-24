"""Gold-to-gold alignment feasibility: FOLIO v0.0 validation rows vs the corrected release. Reads no reader output."""
import json, sys, re, collections
def norm(s): return re.sub(r"\s+", " ", s).strip()
old = [json.loads(l) for l in open(sys.argv[1])]
new = [json.loads(l) for l in open(sys.argv[2])]
stories = {r["id"]: r for r in new if r["id"].startswith("story_")}
concl = [r for r in new if r["id"].startswith("concl_")]
by_text = collections.defaultdict(list)
for r in concl: by_text[norm(r["NL_sentence"])].append(r)
print("v0.0 rows", len(old), "keys", sorted(old[0]))
stat = collections.Counter(); prem_same = collections.Counter(); nprem = collections.Counter()
for o in old:
    hits = by_text.get(norm(o["conclusion"]), [])
    if not hits: stat["no conclusion text match"] += 1; continue
    ok = []
    for h in hits:
        sid = "story_" + h["id"].split("_")[1]
        st = stories.get(sid)
        prem_old = norm(" ".join(o["premises"])) if isinstance(o["premises"], list) else norm(o["premises"])
        if st and norm(st["NL_sentence"]) == prem_old: ok.append((h, st))
    if len(ok) == 1:
        stat["unique match, premise text equal"] += 1
        h, st = ok[0]
        n_old = len(o["premises-FOL"]) if isinstance(o["premises-FOL"], list) else len(o["premises-FOL"].split("\n"))
        n_oldrel = len([x for x in st["FOL_sentence_old"].split("\n") if x.strip()])
        nprem["old FOL lines equal count" if n_old == n_oldrel else "old FOL line count differs"] += 1
        prem_same[("story corrected=" + st["corrected"], "concl corrected=" + h["corrected"])] += 1
    elif len(ok) > 1: stat["ambiguous match"] += 1
    else: stat["conclusion matches, premise text differs"] += 1
print(dict(stat)); print(dict(nprem)); print(dict(prem_same))
