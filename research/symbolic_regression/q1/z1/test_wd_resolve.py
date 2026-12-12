"""python test_wd_resolve.py: PLAN_Z1_wdlabel.md's rules on made-up data; no network"""
import ast
import io
import json
from pathlib import Path

import wd_resolve as W
import wd_stage0 as S

HERE = Path(__file__).resolve().parent

# 1. the resolver is gold-free by construction: only standard-library imports, no gold/alias/id file names in its source
src = (HERE / "wd_resolve.py").read_text()
mods = set()
for node in ast.walk(ast.parse(src)):
    if isinstance(node, ast.Import):
        mods |= {a.name.split(".")[0] for a in node.names}
    elif isinstance(node, ast.ImportFrom):
        mods.add(node.module.split(".")[0])
assert mods <= {"json", "re", "string", "sys", "time", "urllib", "datetime", "pathlib", "collections"}, mods
for bad in ("id_aliases", "answer_id", "golds", "evidences", "dev.json", "Runtime()", "qread_", "z1_levers", "ask_pipeline", "miss_", "fresh"):
    assert bad not in src, bad

# 2. question types (frozen table)
assert W.qtype("When did the director of film X die?") == W.DATE
assert W.qtype("What is the date of birth of X's father?") == W.DATE
assert W.qtype("Who is the maternal grandfather of X?") == W.HUMAN
assert W.qtype("Where was the director of film X born?") == W.NONHUMAN
assert W.qtype("Which country is the composer of X from?") == W.NONHUMAN

# 3. skip rules: empty, dates, date questions
assert W.skip("", "Who is X?") and W.skip("26 December 1904", "Who is X?") and W.skip("1904", "Who is X?")
assert W.skip("Paris", "When was X born?") and not W.skip("Paris", "Where was X born?")

# 4. candidates: exact match of label or alias after normalisation, in search order
resp = {"search": [{"id": "Q1", "match": {"type": "alias", "text": "Sofía of Spain"}}, {"id": "Q2", "match": {"type": "label", "text": "Sofia of Spain (ship)"}},
                   {"id": "Q3", "match": {"type": "label", "text": "the Sofía of Spain"}}]}
assert W.candidates(resp, "Sofía of Spain") == ["Q1", "Q3"]

# 5. choose: constraint by question type, disambiguation and missing labels dropped, tie and no hit keep the answer
ent = {"Q1": {"label": "Queen Sofía of Spain", "p31": ["Q5"]}, "Q3": {"label": "Sofía of Spain (disambiguation)", "p31": ["Q4167410"]},
       "Q4": {"label": "Sofía", "p31": ["Q515"]}, "Q5": {"label": "Sofía of Greece", "p31": ["Q5"]}, "Q6": {"label": None, "p31": ["Q5"]}}
assert W.choose("Sofía of Spain", "Who is the mother of X?", ["Q1", "Q3", "Q6"], ent) == ("Queen Sofía of Spain", "replaced")
assert W.choose("Sofía of Spain", "Where was X born?", ["Q1"], ent) == ("Sofía of Spain", "no candidate")      # human for a place question
assert W.choose("Sofía", "Where was X born?", ["Q4", "Q1"], ent) == ("Sofía", "same label")
assert W.choose("Sofía", "Who is the mother of X?", ["Q1", "Q5"], ent) == ("Sofía", "tie")
ent["Q7"] = {"label": "Sofía of Spain", "p31": ["Q5"]}
assert W.choose("Sofía of Spain", "Who is the mother of X?", ["Q1", "Q7"], ent) == ("Sofía of Spain", "same label")   # a label already: keep
assert W.choose("Sofía", "Who is the mother of X?", [], ent) == ("Sofía", "no candidate")

# 6. parse_entities: English label and P31 ids
r = {"entities": {"Q1": {"labels": {"en": {"value": "Queen Sofía of Spain"}}, "claims": {"P31": [{"mainsnak": {"datavalue": {"value": {"id": "Q5"}}}}]}}}}
assert W.parse_entities(r) == {"Q1": {"label": "Queen Sofía of Spain", "p31": ["Q5"]}}

# 7. the client: cache hit asks nothing; pause between requests; every request logged
calls, slept = [], []


class Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def opener(req):
    calls.append(req.full_url)
    assert req.headers.get("User-agent") == W.AGENT
    return Resp(json.dumps({"search": []}).encode())


import tempfile
tmp = Path(tempfile.mkdtemp(prefix="test_wd_"))              # a fresh empty directory of the test's own
t = iter([0.0, 0.2, 0.3, 5.0])
c = W.Client(tmp / "cache.jsonl", tmp / "log.txt", opener=opener, sleep=slept.append, clock=lambda: next(t))
W.search(c, "A"); W.search(c, "B"); W.search(c, "A")
assert len(calls) == 2 and abs(slept[0] - (W.PAUSE - 0.2)) < 1e-9 and W.PAUSE == 2.0
c.log.close(); c.out.close()
assert len(open(tmp / "log.txt").read().splitlines()) == 2
c2 = W.Client(tmp / "cache.jsonl", tmp / "log.txt", opener=opener, sleep=slept.append)
W.search(c2, "B")
assert len(calls) == 2                                   # from the cache file
c2.log.close(); c2.out.close()
(tmp / "cache.jsonl").unlink(); (tmp / "log.txt").unlink(); tmp.rmdir()

# 7b. amendment 1: transient API error codes back off with a cap; an error response is never cached
assert W.RETRY_CODES == {"maxlag", "cirrussearch-too-busy-error"} and W.RETRIES == 6 and W.TRIES == 7
tmp = Path(tempfile.mkdtemp(prefix="test_wd_"))
busy = {"error": {"code": "cirrussearch-too-busy-error", "info": "Search is currently too busy."}}
seq = [busy, busy, {"search": [{"id": "Q1", "match": {"text": "A"}}]}]
slept = []
def flaky(req):
    return Resp(json.dumps(seq.pop(0)).encode())
c = W.Client(tmp / "cache.jsonl", tmp / "log.txt", opener=flaky, sleep=slept.append, clock=lambda: 0.0)
r = W.search(c, "A")
assert r["search"][0]["id"] == "Q1" and [x for x in slept if x >= W.BACKOFF] == [30.0, 60.0]
c.log.close(); c.out.close()
lines = [json.loads(l) for l in open(tmp / "cache.jsonl")]
assert len(lines) == 1 and "error" not in lines[0]["resp"]      # only the successful response is cached
assert len(open(tmp / "log.txt").read().splitlines()) == 3      # every try logged
slept = []
c = W.Client(tmp / "cache.jsonl", tmp / "log.txt", opener=lambda req: Resp(json.dumps(busy).encode()),
             sleep=slept.append, clock=lambda: 0.0)
try:
    W.search(c, "B"); raise AssertionError("a lasting overload must stop the run")
except RuntimeError as e:
    assert "cirrussearch-too-busy-error" in str(e)
assert [x for x in slept if x >= W.BACKOFF] == [30.0, 60.0, 120.0, 240.0, 480.0, 960.0]
c.log.close(); c.out.close()
assert len(open(tmp / "cache.jsonl").read().splitlines()) == 1  # the failed request left nothing in the cache
c = W.Client(tmp / "cache.jsonl", tmp / "log.txt", opener=lambda req: Resp(json.dumps({"error": {"code": "badvalue"}}).encode()),
             sleep=slept.append, clock=lambda: 0.0)
try:
    W.search(c, "C"); raise AssertionError("other API errors stop at once")
except RuntimeError as e:
    assert "badvalue" in str(e)
c.log.close(); c.out.close()
assert len(open(tmp / "cache.jsonl").read().splitlines()) == 1
for f in ("cache.jsonl", "log.txt"):
    (tmp / f).unlink()
tmp.rmdir()

# 8. stage-0 bars and the mechanism check
assert S.outcome(26, 6) == "PASS" and S.outcome(30, 7) == "INCONCLUSIVE" and S.outcome(10, 5) == "FALSIFIED" and S.outcome(12, 4) == "INCONCLUSIVE"
res = {f"q{k}": {"reason": "replaced"} for k in range(12)} | {"z": {"reason": "tie"}}
right = {f"q{k}": k < 6 for k in range(12)} | {"z": True}
assert S.mechanism(list(res), res, right) == {"replaced": 12, "right_after": 6, "supported": True}
right = {f"q{k}": k < 5 for k in range(12)} | {"z": True}
assert S.mechanism(list(res), res, right)["supported"] is False
assert S.mechanism(["q1"], res, right)["supported"] is None
print("ok")
