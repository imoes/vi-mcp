"""Z1 error count, POST HOC (after the count): how exposed are the right answers to a shortening or lengthening answer-form rule?
usage: python error_count_exposure.py W6 RT   (Python with clingo)"""
import json, sys, re
from pathlib import Path
w, rt = Path(sys.argv[1]).resolve(), sys.argv[2]
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.argv = ["z1_levers.py", "score", str(w), rt]
import z1_levers as L  # noqa: E402
dev, R, B, ids, order = L.fresh_inputs(w)
s = L.Runtime().score(L.merged(dev, R, B, None, order, set(L.FINAL)), order, set(L.FINAL))
right = [i for i in ids if s[i]["em_alias"] == 1 and dev[i]["type"] in ("compositional", "inference")]
q = [i for i in right if re.search(r",| of | in ", s[i]["pred"]) or re.match(r"(Sir|Lady|Prince|Princess|King|Queen|Duke|Duchess|Count|Emperor)\b", s[i]["pred"])]
print(json.dumps({"right compositional+inference": len(right), "with a comma, 'of', 'in' or a leading title": len(q)}))
