"""Z17 Amendment 3: the passive where case does not mark the subject, planted errors that are errors, the rule-form reader, the judge's
probability, the registered samples and C1 in the driver. No model."""
import json
import os
import re
import subprocess
import sys

import pytest

pytest.importorskip("clingo")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import z17_gate as Q  # noqa: E402
import z17_grammar as G  # noqa: E402
import z17_roundtrip as R  # noqa: E402
import z17_stage0 as Z  # noqa: E402

LEX, PART2 = (os.path.join(ROOT, "research", "z17", x) for x in ("lex_dev.json", "part2_dev.json"))
lex = G.load_lexicon(LEX, PART2)
ITEMS = Z.generate(lex, "z17/test-amendment3", 60, Z.NAMES["dev"])
R.CLASS_PREDS = {e["pred"] for e in lex["entries"] if e["kind"] == "noun"}
TEXT = {(i["id"], lang): G.print_text(G.solve_item(lang, G.lexicon_facts(lex) + "\n" + G.item_facts(i))[0]) for i in ITEMS for lang in ("de", "en")}


def one(target, level, lang="de", lexicon=lex):
    item = {"target": target, "level": level, "shown": list(level), "answer_set": []}
    ms = G.solve_item(lang, G.lexicon_facts(lexicon) + "\n" + G.item_facts(item))
    assert len(ms) == 1
    return G.print_text(ms[0])


def reads(x, y, neg=""):
    return one([f"holds({x}(a))", f"holds({y}(b))", f"holds({neg}reads(a,b))", "holds(active(a))", f"because({neg}reads(a,b),active(a))"],
               {f"{neg}reads(a,b)": 1})


def test_passive_only_where_neither_noun_marks_case():
    assert reads("database", "department") == "Die Abteilung b wird von der Datenbank a gelesen, weil die Datenbank a aktiv ist."
    assert reads("device", "manual") == "Das Handbuch b wird vom Gerät a gelesen, weil das Gerät a aktiv ist."
    assert reads("database", "department", "-") == "Die Abteilung b wird nicht von der Datenbank a gelesen, weil die Datenbank a aktiv ist."
    assert reads("customer", "department").startswith("Der Kunde a liest die Abteilung b, ")
    assert reads("database", "customer").startswith("Die Datenbank a liest den Kunden b, ")


def test_no_participle_no_passive_and_english_stays_active():
    args = (["holds(database(a))", "holds(department(b))", "holds(reads(a,b))", "holds(active(a))", "because(reads(a,b),active(a))"], {"reads(a,b)": 1})
    assert one(*args, lexicon=json.load(open(LEX, encoding="utf-8"))).startswith("Die Datenbank a liest die Abteilung b, ")
    assert one(*args, lang="en").startswith("The database a reads the department b ")


def test_no_main_clause_is_left_ambiguous_and_the_provenance_constraints_still_bind():
    fin = "|".join({e["de"]["pres_3sg"] for e in lex["entries"] if e["kind"] == "verb" and e["de"]["case"] == "acc" and not e["de"]["prep"]})
    for i in ITEMS:
        for s in R.sentences(TEXT[i["id"], "de"]):
            assert not re.match(rf"(Die|Das) \w+ [a-z]+ ({fin}) (die|das) ", s), s
    passive = [i for i in ITEMS if " wird " in TEXT[i["id"], "de"]]
    assert passive
    m3 = G.m3_items(lex, passive)
    assert all(v["refused_with"] == v["accepted_without"] == v["n"] for v in m3.values())


def test_a_planted_case_error_is_never_after_a_preposition_or_a_dative_plural():
    rnd, seen = R.rng("t"), 0
    preps = {e["de"]["prep"] for e in lex["entries"] if e["kind"] == "verb"} - {""}
    for i in ITEMS:
        for _ in range(8):
            got = R.inject_error(TEXT[i["id"], "de"], "de", lex, rnd)
            if got and got[1] == "case_article":
                seen += 1
                a, b = got[0].split(), TEXT[i["id"], "de"].split()
                k = [n for n, (x, y) in enumerate(zip(a, b)) if x != y]
                assert len(k) == 1 and a[k[0] - 1] not in preps | {"und"}
                assert not (a[k[0]] == "den" and a[k[0] + 1] in {e["de"]["dat_pl"] for e in lex["entries"] if e["kind"] == "noun"})
    assert seen > 20


def test_a_rule_answer_expands_to_the_target():
    for i in ITEMS:
        for it in (i, R.m2_item(i)):
            if it:
                assert R.expand(R.as_rules(R.target_set(it))) == (R.target_set(it), [])
    facts, bad = R.expand("# The lamp a is on.\nclass lamp(a).\np(a) <- -q(a), r(a,b), not s(b).\nnonsense")
    assert bad == ["nonsense"] and facts == {
        "holds(lamp(a)).", "holds(p(a)).", "holds(-q(a)).", "holds(r(a,b)).", "because(p(a),-q(a)).", "because(p(a),r(a,b)).", "because_not(p(a),s(b))."}


def test_an_endless_english_line_is_stopped_by_its_content_only():
    assert R.guard_bt3("# " + "the lamp alpha is on and " * 3) == "loop"
    assert R.guard_bt3("# The lamp alpha is on because the lamp beta is on and the lamp gamma is on.\nclass lamp(alpha).\n") is None
    assert all(R.guard_bt3("# " + TEXT[i["id"], "en"] + "\n" + R.as_rules(R.target_set(i)) + "\n") is None for i in ITEMS)


def test_the_judges_score_orders_yes_below_no():
    sure_yes, sure_no = [("ja", -0.01), ("nein", -5.0), ("x", -9.0)], [("nein", -0.01), ("ja", -5.0), ("x", -9.0)]
    assert R.judge_score(sure_yes, "de") < 0 < R.judge_score(sure_no, "de")
    assert R.judge_score([("yes", -0.1), ("x", -4.0)], "en") == pytest.approx(-3.9)
    assert R.judge_score([("x", -0.1)], "de") is None


@pytest.mark.parametrize("bt", ["v3", "v3e"])
def test_the_driver_takes_c1_the_samples_and_the_range(tmp_path, bt):
    items, c1 = tmp_path / "i.jsonl", tmp_path / "c1.jsonl"
    items.write_text("".join(json.dumps(i) + "\n" for i in ITEMS), encoding="utf-8")
    c1.write_text("".join(json.dumps({"id": i["id"], "lang": lang, "text": TEXT[i["id"], lang]}) + "\n" for i in ITEMS[:20] for lang in ("de", "en")))
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "z17_run.py"), "--lex", LEX, "--part2", PART2, "--items", str(items), "--out",
                        str(tmp_path / "o"), "--parts", "g,c1,m1,jt,jg,jn", "--c1", str(c1), "--first", "11", "--sample", "m1=5,jt=7",
                        "--bt-prompt", bt, "--judge", "v2p", "--tau", "de=0,en=0", "--dry"], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr
    rows = [json.loads(x) for x in (tmp_path / "o" / "results.jsonl").read_text().splitlines()]
    n = lambda p: len({x["id"] for x in rows if x["part"] == p and "error" not in x})
    assert (n("g"), n("c1"), n("m1"), n("jt"), n("jg")) == (50, 10, 5, 7, 50)
    assert all(x["exact"] for x in rows if x["part"] in ("g", "c1")) and not any("error" in x for x in rows)
    assert all(x["grammatical"] for x in rows if x["part"] == "jg")


def test_gate_items_serve_twice():
    led = [{"results_sha256": "a", "ids": ["d051", "d052"]}]
    assert Q.uses(led, {"d051"}, "b") == 1 and Q.uses(led, {"d051"}, "a") == 0 and Q.uses(led, {"e001"}, "b") == 0
    assert Q.uses(led + [{"results_sha256": "b", "ids": ["d052"]}], {"d052"}, "c") == Q.MAX_USES


def test_the_choice_of_instruments_follows_the_rule(tmp_path):
    import z17_select as S
    row = lambda p, i, ok: {"part": p, "id": i, "lang": "de", "bt_text": "holds(x(a)).", "extra": [], "missing": [] if ok else ["holds(y(a))."]}
    run = lambda k: [row("g", f"d{i:03d}", i <= k) for i in range(1, 11)]
    assert S.reader({"v2": run(4), "v3": run(7), "v3e": run(7)})["chosen"] == "v3"
    assert S.reader({"v2": run(4), "v3": run(7), "v3e": run(8)})["chosen"] == "v3e"
    with pytest.raises(SystemExit):
        S.reader({"v2": run(4), "v3": run(7)[1:]})
    rows = [{"part": p, "id": f"d{i:03d}", "lang": lang, "scores": [-9.0, x]} for lang in ("de", "en")
            for p, xs in (("jg", [-5, -4, -3, 2]), ("jn", [-3.5, -2, 1, 3])) for i, x in enumerate(xs)]
    got = S.judge(rows)["de"]
    near = got.pop("neighbours")
    assert got == {"tau": -2.5, "n_found": 3, "n": 4, "g_flagged": 1, "g": 4}  # one G flag allowed, not two
    assert [(x["g_flagged"], x["n_found"]) for x in near] == [(0, 1), (1, 3), (2, 4), (3, 4), (4, 4)]
    (tmp_path / "r").write_text(json.dumps(row("g", "d051", True)))
    with pytest.raises(SystemExit):
        S.read(str(tmp_path / "r"))


def test_the_comparison_counts_only_outputs_of_the_same_input():
    import z17_compare as C
    a = {("s0", "d1", "de"): {"arm_text": "x", "bt_text": "p"}, ("jg", "d1", "de"): {"text": "T", "verdict": ["ja"]}, ("jg", "d2", "de"): {"text": "T", "verdict": ["ja"]}}
    b = {("s0", "d1", "de"): {"arm_text": "y", "bt_text": "q"}, ("jg", "d1", "de"): {"text": "T", "verdict": ["ja"]}, ("jg", "d2", "de"): {"text": "U", "verdict": ["nein"]}}
    r = C.compare(a, b)
    assert (r["compared"], r["same"]) == (2, 1) and r["by"]["arm:s0:de"]["differ"] == ["d1"]
    assert r["by"]["reader:s0:de"]["other_input"] == 1 and r["by"]["judge:jg:de"]["other_input"] == 1


@pytest.mark.parametrize("stream", [True, False])
def test_a_null_logprob_in_a_scored_call_is_an_error(stream):
    import http.server
    import threading

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def send(self, data):
            self.send_response(200)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            self.send(b"[]")

        def do_POST(self):
            b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            lp = {"logprobs": {"content": [{"token": "x", "logprob": None, "top_logprobs": []}]}} if b.get("logprobs") else {}
            ch = {"delta": {"content": "x"}, "message": {"content": "x"}, **lp}
            d = json.dumps({"choices": [ch]})
            self.send((f"data: {d}\n\ndata: [DONE]\n\n" if b.get("stream") else d).encode())

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url, guard = f"http://127.0.0.1:{srv.server_port}", R.guard_bt if stream else None
    assert R.client(url, guard=guard)([], "g")["text"] == "x"
    with pytest.raises(RuntimeError):
        R.client(url, guard=guard, logprobs=1)([], "g")
    srv.shutdown()
