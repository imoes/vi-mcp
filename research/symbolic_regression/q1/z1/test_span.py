"""tests for the span chooser (PLAN_Z1_span.md): spans and candidates, positives, token mapping, the gate mode's gold-freedom,
the arms, the median seed, the bars, McNemar, and an end-to-end run of span_score.main on synthetic files"""
import inspect
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import span_data as D  # noqa: E402
import span_score as S  # noqa: E402

# 1. spans: edge punctuation stripped, no run over a sentence end, balanced brackets; initials do not end a sentence
ctx = D.context([("Battle Taxi", "Battle Taxi is a 1955 film directed by Herbert L. Strock."),
                 ("Herbert L. Strock", "Herbert L. Strock (1918 – 2005) died in Moreno Valley, California.")])
texts = {t for _s, _e, t in D.spans(ctx)}
assert "Herbert L. Strock" in texts and "Moreno Valley, California" in texts
assert not any("Strock. Herbert" in t for t in texts), "a span ran over a sentence end"
assert not any(t.count("(") != t.count(")") for t in texts)
assert all(t == t.strip(D.EDGE) for t in texts)
assert D.ends_sentence("Strock.") and not D.ends_sentence("L.") and not D.ends_sentence("St.")

# 2. candidates: supersets with at most 3 more tokens, subsets without repeats, no stop-word or single-letter spans
c = {t for _s, _e, t in D.candidates(ctx, "Moreno Valley")}
assert c == {"died in Moreno Valley", "died in Moreno Valley, California", "in Moreno Valley", "in Moreno Valley, California",
             "Moreno", "Moreno Valley", "Moreno Valley, California", "Valley"}, c
c2 = {t for _s, _e, t in D.candidates(D.context([("Sofía of Spain", "Queen Sofía of Spain (born 1938) is the wife of King Juan Carlos.")]), "Sofía")}
assert {"Queen Sofía of Spain", "Sofía of Spain", "Sofía"} <= c2 and "King Juan Carlos" not in c2
assert "of" not in {t for _s, _e, t in D.candidates("Anne of Cleves.", "Anne of Cleves")}
assert D.candidates(ctx, "") == []
c3 = {t for _s, _e, t in D.candidates("Herbert L. Strock and Herbert L. Strock.", "Herbert L. Strock")}
assert "Herbert L. Strock and Herbert L. Strock" not in c3, "repeated tokens are not a superset with few extra tokens"


# 3. token mapping and positives with a stand-in character tokenizer (one token per word, offsets of the words)
class Enc:
    def __init__(self, q, c):
        import re
        qw = [(m.start(), m.end()) for m in re.finditer(r"\S+", q)]
        cw = [(m.start(), m.end()) for m in re.finditer(r"\S+", c)]
        self.offsets = [(0, 0)] + qw + [(0, 0)] + cw + [(0, 0)]
        self.sequence_ids = [None] + [0] * len(qw) + [None] + [1] * len(cw) + [None]
        self.ids = list(range(len(self.offsets)))


class Tok:
    encode = staticmethod(lambda q, c: Enc(q, c))


ids, offs, sid = D.encode(Tok, "Where did he die?", ctx)
pos = D.positives(ctx, ["the Moreno Valley", "Moreno valley"], offs, sid)
assert len(pos) == 1 and [ctx[offs[k][0]:offs[k][1]] for k in pos[0]] == ["Moreno", "Valley,"]
r = D.row("q", ids, sid, pos)
assert r["ctx"][0] == 6 and r["starts"] == [pos[0][0]] and r["ends"] == [pos[0][1]]
assert D.tok_span(offs, sid, 0, 3) is None or offs[D.tok_span(offs, sid, 0, 3)[0]][0] >= 0

# 4. the gate mode reads no gold: its code names no gold field or file
src = inspect.getsource(D.gate) + inspect.getsource(D.candidates) + inspect.getsource(D.spans)
for bad in ("golds", "alias", "evidences", "dev.json", "answer_id", "id_aliases", "positives", 'x["answer"]', "supporting"):
    assert bad not in src, bad

# 5. the arms on one question
q = {"a": "Moreno Valley", "context": ctx, "offsets": offs, "seq": sid,
     "cands": [{"text": t, "ts": D.tok_span(offs, sid, s, e)[0], "te": D.tok_span(offs, sid, s, e)[1]} for s, e, t in D.candidates(ctx, "Moreno Valley")]}
n = len(offs)
start, end = [0.0] * n, [0.0] * n
k0, k1 = pos[0]
tgt = next(x for x in q["cands"] if x["text"] == "in Moreno Valley")
start[tgt["ts"]], end[tgt["te"]] = 5.0, 5.0
assert S.pick_scored(q["cands"], start, end) == "in Moreno Valley"
start2 = [0.0] * n; end2 = [0.0] * n
assert S.pick_scored(q["cands"], start2, end2) == q["cands"][0]["text"], "ties: first in the text"
assert S.pick_longest(q["cands"]) == "died in Moreno Valley, California"
assert S.pick_random("q1", q["cands"]) == S.pick_random("q1", q["cands"]) and S.pick_random("q1", q["cands"]) in S.distinct(q["cands"])
assert S.answer({"a": "", "cands": q["cands"]}, "x") == "" and S.answer({"a": "y", "cands": []}, "x") == "y"
start3 = [0.0] * n; end3 = [0.0] * n; start3[k0], end3[k1] = 3.0, 3.0
assert S.free_span(q, start3, end3) == "Moreno Valley"
assert S.shape("Moreno Valley", "Moreno") == "subset" and S.shape("Moreno Valley", "in Moreno Valley") == "superset"
assert S.shape("Moreno Valley", "the Moreno Valley") == "same set"

# 6. median seed, bars, McNemar
assert S.median_seed({"T1": 30, "T2": 10, "T3": 20}) == "T3" and S.median_seed({"T1": 5, "T2": 5, "T3": 9}) == "T2"
assert S.outcome(20, 10, 10, 3) == "PASS"
assert S.outcome(20, 11, 10, 3) == "INCONCLUSIVE"
assert S.outcome(20, 0, 15, 3) == "FALSIFIED" and S.outcome(5, 0, -9, 3) == "FALSIFIED"
assert S.outcome(19, 0, 0, 3) == "INCONCLUSIVE" and S.outcome(40, 0, 25, 2) == "UNDETERMINED"
assert S.mcnemar(5, 4) is None and S.mcnemar(10, 0) == 2 / 2 ** 10 and abs(S.mcnemar(7, 3) - 0.34375) < 1e-12

# 7. end to end on synthetic files: base must be the frozen 658, so the check fires on a small set
with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    C = {"q1": q | {"a": "in Moreno Valley"}}
    json.dump(C, open(t / "c.json", "w"))
    json.dump({"q1": {"question": "Where?", "answer": "in Moreno Valley"}}, open(t / "a.json", "w"))
    json.dump([{"_id": "q1", "answer": "Moreno Valley"}], open(t / "dev.json", "w"))
    json.dump([{"_id": "q1", "answer_id": "Q1"}], open(t / "ids.json", "w"))
    open(t / "al.json", "w").write(json.dumps({"Q_id": "Q1", "aliases": [], "demonyms": []}) + "\n")
    for arm in ("T1", "T2", "T3", "U"):
        (t / "L" / arm).mkdir(parents=True)
        open(t / "L" / arm / "gate_logits.jsonl", "w").write(json.dumps({"id": "q1", "start": start3, "end": end3}) + "\n")
    try:
        S.main(t / "c.json", t / "L", t / "a.json", t / "dev.json", t / "ids.json", t / "al.json", t / "out.json")
        raise SystemExit("the 658 check did not fire")
    except AssertionError as e:
        assert "658" in str(e)
    S.BASE = 0
    S.main(t / "c.json", t / "L", t / "a.json", t / "dev.json", t / "ids.json", t / "al.json", t / "out.json")
    o = json.load(open(t / "out.json"))
    assert o["T1"]["gains"] == 1 and o["T1"]["net"] == 1 and o["T_median_seed"] == "T2" and o["outcome"] == "FALSIFIED"
    assert o["median_seed_changed_by_shape"] == {"subset": 1} and o["F_beside"]["T1"]["right"] == 1 and o["controls_best"] == "U"
    S.BASE = 658
print("test_span: all passed")
