import json

import z12_l1br_a2 as S


def test_easy():
    assert S.easy("An {R} link, or a {B} Connection.") == {"or", "link", "connection"}
    assert not S.easy("Wherever {A}-linked things connect, {R} orders them; a linked pair.")


def c(f):
    return {(s, i): [f(s, i), 10] for s in ("union", "filter") for i in range(20)}


def test_reading():
    pr = c(lambda s, i: 9)
    bad = c(lambda s, i: 7 if s == "union" else 10)
    o = S.reading({"GR-P+": bad, "GR-Pr": pr, "GR-P": pr, "GR-P2": c(lambda s, i: 8)})
    assert o["GR-P+"]["slots broken"] == ["union"] and "too" in o["GR-P+"]["reading"] and "no harm" in o["GR-P2"]["if it passes"]
    o = S.reading({"GR-P+": pr, "GR-Pr": pr, "GR-P": pr, "GR-P2": bad})
    assert "not shown" in o["GR-P+"]["reading"] and "outside the easy" in o["GR-P2"]["if it passes"]
    assert "GR-P2" not in S.reading({"GR-P+": pr, "GR-Pr": pr, "GR-P": pr})


def test_filter_drops_easy_words_and_known_sentences(tmp_path, monkeypatch, capsys):
    for k in ("SLOTS", "MIN_SLOTS", "author_prompt", "seed", "format_ok", "random"):
        monkeypatch.setattr(S.T, k, getattr(S.T, k))
    w = tmp_path / "w"; w.mkdir()
    good, known = "Once {A} reaches a thing from a source, {R} does so as well; {B} has the same effect.", "Both {A} facts and {B} facts turn into {R} facts too."
    (tmp_path / "k.json").write_text(json.dumps({"slots": {"union": [known]}}))
    (w / "author_r1.json").write_text(json.dumps({"union": {"sentences": [good, known, "{A} or {B} makes {R}."]}, "filter": {"sentences": []}}))
    monkeypatch.setenv("L1BR_KEPT", str(tmp_path / "k.json"))
    S.cmd_test(["filter", str(w), "1"])
    d = json.loads((w / "filtered_r1.json").read_text())["union"]
    assert set(d["dropped"]) >= {known, "{A} or {B} makes {R}."} and good in d["passed_filters"] + list(d["dropped"])
    assert S.T.author_prompt("union").endswith(S.ADDED) and "wherever" not in S.T.author_prompt("union").lower()
