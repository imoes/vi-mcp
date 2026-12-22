"""Classify the first invalid step of every invalid A2-cal2 trace (results/ct-s2a-cal2-3060/D_k20_s90, vi-ft-kits 4c92bca).
For a step rejected as "the premises are not an instance of a rule for X" it asks which of these holds:
  other_rule   the premise predicates (with polarity) equal the body of a clause of ANOTHER derived predicate of the same problem
               (the model took the body of a different rule);
  right_preds  they equal the body predicates of a clause of X itself (so only the argument binding is wrong);
  none         neither.
Everything else keeps check_step's reason. Also counts invalid traces whose first bad step comes after the gold trace's length
(the model went on deriving past where the gold trace stops). Pure analysis, UNSCORED.
usage: classify_a2cal2_errors.py REPO OUT.json   (REPO = a clone of the exchange repo)"""
import collections
import gzip
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s2_score as SC  # noqa: E402

repo, out = Path(sys.argv[1]), Path(sys.argv[2])
ev = json.load(gzip.open(repo / "results" / "ct-s2a-cal2-3060" / "D_k20_s90" / "D_k20_s90.eval.json.gz"))
res = {"source": "vi-ft-kits 4c92bca results/ct-s2a-cal2-3060/D_k20_s90/D_k20_s90.eval.json.gz", "sets": {}}
for s in ("calI", "calT7"):
    items = {it["id"]: it for it in map(json.loads, gzip.open(repo / "ct-s2a-cal2" / "data" / f"{s}.jsonl.gz", "rt", encoding="utf-8"))}
    cls, past_gold, n_invalid = collections.Counter(), 0, 0
    for r in ev["sets"][s]["items"]:
        it = items[r["id"]]
        if SC.check_trace(it, r["gen"])["valid"]:
            continue
        n_invalid += 1
        clauses = SC.gold_clauses(it["G"])
        facts = {(p, a) for _n, p, a in (SC.lits(f)[0] for f in it["facts"])}
        known, k = set(facts), 0
        gold_steps = sum(1 for ln in it["D"].splitlines() if SC.STEP.match(ln.strip()))
        for line in r["gen"].splitlines():
            m = SC.STEP.match(line.strip())
            if not m:
                continue
            k += 1
            ok, why, c = SC.check_step(clauses, facts, known, line)
            if ok:
                known.add(c)
                continue
            if why.startswith("the premises are not an instance"):
                name, prem = m.group(1), SC.lits(m.group(2))
                sig = sorted((n, p) for n, p, _a in prem)
                own = any(sorted((b[0], b[1]) for b in body) == sig for _h, body in clauses.get(name, []))
                other = any(sorted((b[0], b[1]) for b in body) == sig
                            for nm, cl in clauses.items() if nm != name for _h, body in cl)
                why = "not instance: right_preds" if own else ("not instance: other_rule" if other else "not instance: none")
            else:
                why = re.sub(r"\b[a-z]\w*\([^()]*\)", "X", why)
                why = re.sub(r"\bs\d{2}\b", "N", why)
            cls[why] += 1
            past_gold += k > gold_steps
            break
        else:
            cls["no invalid step (answer or final line wrong)"] += 1
    res["sets"][s] = {"invalid": n_invalid, "first_bad_class": cls.most_common(), "first_bad_after_gold_length": past_gold}
    print(s, json.dumps(res["sets"][s]))
out.write_text(json.dumps(res, indent=1), encoding="utf-8")
