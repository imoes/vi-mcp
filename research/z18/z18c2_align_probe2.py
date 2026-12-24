"""Looser gold-to-gold alignment: premise sentence sets and fuzzy conclusion text. Reads no reader output."""
import json, sys, re, collections, difflib
def norm(s): return re.sub(r"\s+", " ", s).strip().rstrip(".").lower()
def sents(text): return [norm(x) for x in re.split(r"(?<=[.!?])\s+", text.strip()) if x.strip()]
old = [json.loads(l) for l in open(sys.argv[1])]
new = [json.loads(l) for l in open(sys.argv[2])]
stories = {r["id"]: r for r in new if r["id"].startswith("story_")}
concl = [r for r in new if r["id"].startswith("concl_")]
st_sets = {sid: set(sents(st["NL_sentence"])) for sid, st in stories.items()}
stat = collections.Counter(); shown = 0
for i, o in enumerate(old):
    ps = set(s for p in o["premises"] for s in sents(p))
    best = max(st_sets, key=lambda s: len(ps & st_sets[s]) / max(1, len(ps | st_sets[s])))
    j = len(ps & st_sets[best]) / max(1, len(ps | st_sets[best]))
    sid = best.split("_")[1]
    cands = [c for c in concl if c["id"].split("_")[1] == sid]
    cr = max((difflib.SequenceMatcher(None, norm(o["conclusion"]), norm(c["NL_sentence"])).ratio(), c["id"]) for c in cands) if cands else (0, None)
    stat[("story jaccard=1" if j == 1 else "story jaccard>=.5" if j >= .5 else "story jaccard<.5",
          "concl exact" if cr[0] == 1 else "concl>=.9" if cr[0] >= .9 else "concl<.9")] += 1
    if j < .5 and shown < 3:
        shown += 1
        print("ROW", i, best, round(j, 2)); print(" only old:", sorted(ps - st_sets[best])[:3]); print(" only new:", sorted(st_sets[best] - ps)[:3])
for k, v in sorted(stat.items()): print(k, v)
