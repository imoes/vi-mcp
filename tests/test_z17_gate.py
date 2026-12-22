"""The Z17 go/no-go rule (docs/Z17_GATE.md) at and beside each of its numbers."""
import os
import sys

import pytest

pytest.importorskip("clingo")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import z17_gate as Q  # noqa: E402

IDS = [f"d{i:03d}" for i in range(51, 301)]


def reader_row(part, i, lang, ok):
    return {"part": part, "id": i, "lang": lang, "bt_text": "holds(x(a)).", "extra": [], "missing": [] if ok else ["holds(y(a))."]}


def rows(g_fail=0, c1_fail=0, m1_miss=0, m2_miss=0, n_miss=0, jg_flag=0, lang_bad="de", types=("agreement",)):
    out = []
    for lang in Q.LANGS:
        b = lang == lang_bad
        out += [reader_row("g", x, lang, not (b and k < g_fail)) for k, x in enumerate(IDS)]
        out += [reader_row("c1", x, lang, not (b and k < c1_fail)) for k, x in enumerate(IDS[:50])]
        out += [{"part": "m1", "id": x, "lang": lang, "detected": not (b and k < m1_miss)} for k, x in enumerate(IDS[:100])]
        out += [{"part": "m2", "id": x, "lang": lang, "recovered": not (b and k < m2_miss)} for k, x in enumerate(IDS[:60])]
        out += [{"part": "jn", "id": x, "lang": lang, "grammatical": b and k < n_miss, "error_type": types[k % len(types)]}
                for k, x in enumerate(IDS[:200])]
        out += [{"part": "jg", "id": x, "lang": lang, "grammatical": not (b and k < jg_flag)} for k, x in enumerate(IDS)]
    return out


def verdict(rs):
    return Q.gate(rs, set(IDS), set(IDS[:50]))["verdict"]


def test_perfect_instruments_go():
    v = verdict(rows())
    assert v["open_test_set"] and all(v["judge_runs"].values()) and all(v["measurable"].values())


@pytest.mark.parametrize("kw,last_go", [("g_fail", 6), ("c1_fail", 2), ("m1_miss", 5), ("m2_miss", 3)])
def test_the_reader_keeps_the_set_closed(kw, last_go):
    assert verdict(rows(**{kw: last_go}))["open_test_set"]
    for lang, h in (("de", "H1"), ("en", "H2")):
        v = verdict(rows(**{kw: last_go + 1}, lang_bad=lang))
        assert not v["open_test_set"] and not any(v["judge_runs"].values())
        assert not v["measurable"][h] and v["measurable"]["H3"] and v["measurable"]["H4"]


@pytest.mark.parametrize("kw,last_go", [("n_miss", 16), ("jg_flag", 6)])
def test_a_failing_judge_only_stays_out_of_its_language(kw, last_go):
    assert all(verdict(rows(**{kw: last_go}))["judge_runs"].values())
    v = verdict(rows(**{kw: last_go + 1}))
    assert v["open_test_set"] and v["judge_runs"] == {"de": False, "en": True}
    assert not v["measurable"]["H4"] and not v["measurable"]["H5"]
    v = verdict(rows(**{kw: last_go + 1}, lang_bad="en"))
    assert v["open_test_set"] and not v["measurable"]["H4"] and v["measurable"]["H5"]


def test_a_judge_blind_to_one_error_type_fails():
    rs = rows(types=("agreement",) * 9 + ("separable_prefix",))  # 180 + 20
    for r in [r for r in rs if r["part"] == "jn" and r["lang"] == "de" and r["error_type"] == "separable_prefix"][:5]:
        r["grammatical"] = True  # 195 of 200 found, but 15 of 20 of this type
    assert not verdict(rs)["measurable"]["H4"]


def test_what_is_not_measured_is_a_no_go():
    assert not verdict([r for r in rows() if r["part"] != "c1"])["open_test_set"]
    assert not verdict(rows()[1:])["open_test_set"]
    assert not verdict([])["open_test_set"]


def test_errors_count_against_the_instrument_and_foreign_items_do_not_count():
    rs = rows(g_fail=6)
    rs[10] = {"part": "g", "id": IDS[10], "lang": "de", "error": "TimeoutError"}
    assert not verdict(rs)["open_test_set"]
    assert verdict(rows() + [reader_row("g", "d001", "de", False)])["open_test_set"]  # d001 shaped the prompts, it is not a gate item
    with pytest.raises(SystemExit):
        verdict(rows() + [reader_row("g", IDS[0], "de", True)])
