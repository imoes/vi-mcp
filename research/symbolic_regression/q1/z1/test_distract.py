"""Offline tests for the distractor-training kit (DRAFT_PREREG_Z1_distract.md). Synthetic data only: no 2Wiki file, no model.
usage: python test_distract.py   (plain self-test; no pytest needed)"""
import contextlib
import copy
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import distract_score as S  # noqa: E402
import qread_ctl_distract as C  # noqa: E402
import qread_distract as D  # noqa: E402
from qread_rows import SYSTEM, lines, prompt  # noqa: E402


@contextlib.contextmanager
def raises(exc):
    try:
        yield
    except exc:
        return
    raise AssertionError(f"{exc.__name__} not raised")


def q(i, film, person, born, place):
    ctx = [[film, [f"{film} is a film directed by {person}."]], [person, [f"{person} was born in {place} in {born}."]]]
    return {"_id": i, "type": "compositional", "question": f"Where was the director of film {film} born?", "context": ctx,
            "supporting_facts": [[film, 0], [person, 0]], "evidences": [[film, "director", person], [person, "place of birth", place]], "answer": place}


def row(x, task="qread_read"):
    paras = [(t, " ".join(s)) for t, s in x["context"]]
    tr = [[x["evidences"][0][0], "director", x["evidences"][0][2]], [x["evidences"][1][0], "place of birth", x["answer"]]]
    return {"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt(x["question"], paras)},
                         {"role": "assistant", "content": lines(tr)}], "meta": {"task": task, "id": x["_id"], "type": x["type"]}}


QS = [q("q1", "Red Sky", "Anna Berg", 1950, "Oslo"), q("q2", "Blue Sea", "Carl Berg", 1960, "Bergen"),
      q("q3", "Green Hill", "Dora Lind", 1970, "Malmo"), q("q4", "Grey Road", "Emil Holm", 1980, "Turku")]


def test_surname_skips_regnal_numbers():
    assert D.surname("Ahmed III") == "" and D.surname("Pinedjem I") == ""
    assert D.surname("Augustus Thomas") == "thomas" and D.surname("Henry Edwards (actor)") == "edwards"
    assert D.surname("Simon Fraser, 13th Lord Lovat") == "lovat" and D.surname("Madonna") == ""


def test_distract_inserts_one_rival_and_check_holds():
    rows = [row(x) for x in QS] + [row(QS[0], "qread_nolink")]
    a1, rep = D.distract(rows, {x["_id"]: x for x in QS}, share=1.0)
    assert rep["eligible"] == 4 and rep["distract_rows"] == 4 and rep["left_plain"] == {}
    assert D.check(rows, a1) == 0
    assert a1[4] == rows[4]                                            # a no-link row is never touched
    for r0, r1 in zip(rows[:4], a1[:4]):
        assert r1["messages"][2] == r0["messages"][2]                  # target unchanged
        assert r1["meta"]["rival"] not in r0["messages"][1]["content"]
    by = {r["meta"]["id"]: r["meta"]["rival"] for r in a1[:4]}
    assert by["q1"] == "Carl Berg" and by["q2"] == "Anna Berg"         # same last name preferred


def test_check_catches_a_changed_target_or_text():
    rows = [row(x) for x in QS]
    a1, _ = D.distract(rows, {x["_id"]: x for x in QS}, share=1.0)
    bad = copy.deepcopy(a1); bad[0]["messages"][2]["content"] += "\nextra"
    assert D.check(rows, bad) == 1
    bad = copy.deepcopy(a1); bad[1]["messages"][1]["content"] = bad[1]["messages"][1]["content"].replace("born", "died")
    assert D.check(rows, bad) == 1


def test_distract_never_uses_a_rival_naming_the_answer_or_bridge():
    x = q("q5", "Old Town", "Fred Berg", 1990, "Oslo")                    # q1's rival paragraph says Oslo: the answer
    rows = [row(y) for y in (QS[0], x)]
    a1, rep = D.distract(rows, {y["_id"]: y for y in (QS[0], x)}, share=1.0)
    assert rep["distract_rows"] == 0 and rep["left_plain"] == {"no rival that fits": 2}


def test_alias_cut_drops_a_bridge_alias_in_paragraph_one():
    item = {"paras": [("Avril 14th", "a piece by Richard D. James under his name Brad Twin"), ("Aphex Twin", "Richard David James is ...")], "new": "Brad Twin"}
    keep = dict(item, paras=[("Other", "a piece by Brad Twin"), ("Aphex Twin", "...")])
    with tempfile.TemporaryDirectory() as d:
        t = Path(d) / "t.jsonl"
        t.write_text(json.dumps({"title": "Aphex Twin", "qid": "Q1", "label": "Aphex Twin", "aliases": ["Richard D. James", "AFX"]}) + "\n")
        assert C.alias_cut([item, keep], t) == [keep]


def test_distract_outcome_rule():
    ok = {"D1": (0.63, 0.85), "D2": (631, 611), "D3": (0.5, 0.5), "D4": (0.5, 0.4)}
    assert S.outcome(ok, True)[0] == "PASS"
    assert S.outcome(ok, False)[0] == "INCONCLUSIVE"
    assert S.outcome(ok | {"D2": (631, 600)}, True)[0] == "INCONCLUSIVE"      # D2 between its bars: no PASS, no FALSIFIED
    assert S.outcome(ok | {"D2": (631, 590)}, True)[0] == "FALSIFIED"
    assert S.outcome(ok | {"D1": (0.63, 0.67)}, True)[0] == "FALSIFIED"       # under +5 points
    assert S.outcome(ok | {"D1": (0.63, 0.80)}, True)[0] == "INCONCLUSIVE"    # +17 points but under 85 %
    assert S.outcome(ok | {"D3": (0.5, 0.66)}, True)[0] == "FALSIFIED"
    assert S.outcome(ok | {"D4": (None, 0.4)}, True)[0] == "INCONCLUSIVE"     # undefined base never passes
    assert S.rate(3, 19) is None and S.rate(10, 20) == 0.5


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok", t.__name__)
    print(len(tests), "tests passed")
