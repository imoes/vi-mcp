"""Offline tests for the bridge-check stage 0 and control d2 (DRAFT_PREREG_Z1_bridge.md). Synthetic data only: no network, no 2Wiki file.
usage: python test_bridge.py   (plain self-test, like test_qread.py; no pytest needed)"""
import io
import json
import sys
from pathlib import Path

import contextlib
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))


@contextlib.contextmanager
def raises(exc):
    try:
        yield
    except exc:
        return
    raise AssertionError(f"{exc.__name__} not raised")
import qread_ctl_rival as R  # noqa: E402
import wikidata_aliases as W  # noqa: E402


def q(i, typ, film, person, rel2, value, other=None):
    ctx = [[film, [f"{film} is a film directed by {person}."]], [person, [f"{person} was born in {value}."]]]
    if other:
        ctx.append([other, ["Unrelated text."]])
    return {"_id": i, "type": typ, "question": f"Where was the director of film {film} born?", "context": ctx,
            "supporting_facts": [[film, 0], [person, 0]], "evidences": [[film, "director", person], [person, rel2, value]], "answer": value}


def test_parse_maps_titles_and_counts_missing():
    resp = {"entities": {"Q1": {"sitelinks": {"enwiki": {"title": "Albert, Prince Consort"}}, "labels": {"en": {"value": "Albert"}},
                                "aliases": {"en": [{"value": "Prince Albert of Saxe-Coburg and Gotha"}]}},
                         "-1": {"missing": ""}}}
    rows = W.parse(resp, ["Albert, Prince Consort", "No Such Page"])
    assert rows["Albert, Prince Consort"]["qid"] == "Q1"
    assert rows["Albert, Prince Consort"]["aliases"] == ["Prince Albert of Saxe-Coburg and Gotha"]
    assert rows["No Such Page"]["qid"] is None          # counted, not dropped


def test_request_sends_only_titles_and_a_generic_agent():
    seen = {}

    class Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def opener(req):
        seen["url"], seen["agent"] = req.full_url, req.get_header("User-agent")
        return Resp(json.dumps({"entities": {}}).encode())
    W.request(["A", "B"], opener)
    assert "titles=A%7CB" in seen["url"] and "sites=enwiki" in seen["url"]
    assert seen["agent"] == W.AGENT and "@" not in seen["agent"]


def test_request_waits_on_429_and_never_writes_an_api_error_as_missing():
    import urllib.error
    import email.message
    calls, waits = [], []

    class Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def opener(req):
        calls.append(1)
        if len(calls) == 1:
            h = email.message.Message()
            h["Retry-After"] = "7"
            raise urllib.error.HTTPError(req.full_url, 429, "Too Many Requests", h, None)
        if len(calls) == 2:
            return Resp(json.dumps({"error": {"code": "maxlag"}}).encode())
        return Resp(json.dumps({"entities": {}}).encode())
    assert W.request(["A"], opener, sleep=waits.append) == {"entities": {}}
    assert waits == [7.0, 60.0] and len(calls) == 3

    def bad(req):
        return Resp(json.dumps({"error": {"code": "toomanyvalues"}}).encode())
    with raises(RuntimeError):
        W.request(["A"], bad, sleep=waits.append)


def test_main_is_resumable_and_refuses_fresh8(tmp_path):
    s = tmp_path / "dev_fresh2_400.json"
    s.write_text(json.dumps([q("a", "compositional", "F1", "Ann Lee", "place of birth", "Rome")]))
    calls = []

    def opener(req):
        calls.append(req.full_url)

        class Resp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False
        return Resp(json.dumps({"entities": {}}).encode())
    out = tmp_path / "t.jsonl"
    W.main(str(out), [str(s)], opener, pause=0)
    W.main(str(out), [str(s)], opener, pause=0)
    assert len(calls) == 1 and len(out.read_text().splitlines()) == 2
    bad = tmp_path / "dev_fresh8_800.json"
    bad.write_text("[]")
    with raises(AssertionError):
        W.titles_of([str(bad)])


def test_rival_has_same_relation_and_never_a_gold_title(tmp_path):
    xs = [q("a", "compositional", "Film A", "Ann Lee", "place of birth", "Rome"),
          q("b", "compositional", "Film B", "Bob Lee", "place of birth", "Oslo"),
          q("c", "compositional", "Film C", "Cy Moss", "place of death", "Lima"),
          q("d", "comparison", "Film D", "Di Fox", "place of birth", "Kiev")]
    p = tmp_path / "dev_fresh3_400.json"
    p.write_text(json.dumps(xs))
    items, why = R.build([str(p)])
    by = {i["id"]: i for i in items}
    assert by["a"]["rival"] == "Bob Lee" and by["a"]["same_last_name"] is True
    assert by["b"]["rival"] == "Ann Lee"
    assert "c" not in by and why["no rival of that relation"] == 1      # place of death has no rival
    assert "d" not in by                                                # comparison questions are not chain questions
    for i in items:
        assert len(i["paras"]) == 3 and i["rival"] not in {t for t, _ in i["paras"][:0]}
        assert sum(t == i["rival"] for t, _ in i["paras"]) == 1


def test_hop2_when_the_evidence_name_is_longer_than_the_title():
    x = q("n1", "compositional", "Simon Fraser, 14th Lord Lovat", "Simon Fraser, 13th Lord Lovat", "place of death", "Beauly")
    x["question"] = "Where did Simon Fraser, 14Th Lord Lovat's father die?"
    x["evidences"][0][0] = "Brigadier Simon Joseph Fraser, 14th Lord Lovat"     # longer than the paragraph title
    t, _s, rel = R.hop2(x)
    assert t == "Simon Fraser, 13th Lord Lovat" and rel == "place of death"


def test_stage1_outcome_rule():
    import bridge_score as S
    ok = {"M1": 0.05, "M2": 0.10, "M3": 0.10, "M4": 0.90}                 # every bar exactly held
    assert S.outcome(ok, True) == "PASS"
    assert S.outcome(ok, False) == "INCONCLUSIVE"                        # a missing read never passes
    assert S.outcome(ok | {"M4": None}, True) == "INCONCLUSIVE"           # an undefined control never passes
    assert S.outcome(ok | {"M1": 0.06}, True) == "INCONCLUSIVE"           # between the bars
    assert S.outcome(ok | {"M1": 0.081}, True) == "FALSIFIED"
    assert S.outcome(ok | {"M2": 0.34, "M4": None}, False) == "FALSIFIED"  # a falsifier counts even when incomplete
    assert S.outcome(ok | {"M3": 0.51}, True) == "FALSIFIED" and S.outcome(ok | {"M4": 0.74}, True) == "FALSIFIED"
    assert S.ratio(3, 19) is None and S.ratio(2, 20) == 0.1


def test_rival_refuses_fresh8(tmp_path):
    bad = tmp_path / "dev_fresh8_800.json"
    bad.write_text("[]")
    with raises(AssertionError):
        R.build([str(bad)])


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    for n, f in tests:
        if "tmp_path" in f.__code__.co_varnames[:f.__code__.co_argcount]:
            with tempfile.TemporaryDirectory() as d:
                f(Path(d))
        else:
            f()
        print("ok", n)
    print(len(tests), "tests passed")
