"""Z13 small D5: rules k and l of the filter, teacher v3 (contrast mode) and the labeller prompts A2/B2. No network."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import z13small_contrast_check as cc  # noqa: E402
import z13small_contrast_check_v2 as cc2  # noqa: E402
import z13small_filter as flt  # noqa: E402
import z13small_teacher as t1  # noqa: E402
import z13small_teacher_v3 as t3  # noqa: E402

# The 5 rows of D2b that session-86's blind read marked in-scope (the union), with a family of the kind and language they came from.
D2B_UNION = [
    (496, "with_image.de.0.indirect", "de", "Könntest du vor dem Wartungsfenster auf kx-15a.corp.example prüfen, ob dort keine Container "
                                            "mit dem Image debian:11 gestartet wurden?", "k_yes_no"),
    (1522, "count_containers.de.0.terse", "de", "Sind nicht alle Container auf rx53a.lab.example gerade down?", "k_yes_no"),
    (4910, "absent_unit.en.0.plain", "en", "How many guests of hypervisor srv-22b.corp.example do not have a zabbix-agent.service unit?",
     "l_count_over_list"),
    (1771, "absent_unit.en.1.colloquial", "en", "Can you give me a count of guests on lab81a that have no zabbix-agent unit?", "k_yes_no"),
    (1294, "absent_unit.en.2.plain", "en", "Which containers running on web-83a do NOT have a systemd unit called nginx?", None),
]


@pytest.mark.parametrize("row,family,lang,q,want", D2B_UNION)
def test_rules_k_and_l_on_the_d2b_union_rows(row, family, lang, q, want):
    # 4 of the 5 are caught by fixed rules; 1294 (a paraphrase, "containers" for guests) is left to the labeller (A2/B2)
    assert flt.contrast_rule(q, family, lang) == want


def test_templates_only_the_yes_no_agree_templates_are_flagged():
    """The 42 template sentences, each as a contrast of its own type: rule l flags none of them; rule k flags exactly the agree
    templates that are yes/no questions without a question word ("Is the hypervisor …", "Ist der Hypervisor …", "Check whether …",
    "Prüfe, ob …"). A contrast of that form is settled by the agree type, so dropping it is the intended tightening."""
    t = json.loads((ROOT / "vi_mcp" / "rules" / "inventory_templates.json").read_text(encoding="utf-8"))
    names = {"node": "kx-3a", "host": "kx-3a", "guest": "vm-7b", "unit": "chronyd", "image": "corp/queue:1.4.0"}
    flagged = []
    for typ in t1.TYPES:
        for lang in ("en", "de"):
            for i, s in enumerate(t[typ][lang]):
                q = s.format(**names)
                rule = flt.contrast_rule(q, f"{typ}.{lang}.{i}.plain", lang)
                if rule:
                    flagged.append((typ, lang, i, rule))
    assert flagged == [("agree", "en", 1, "k_yes_no"), ("agree", "en", 2, "k_yes_no"),
                       ("agree", "de", 1, "k_yes_no"), ("agree", "de", 2, "k_yes_no")]


def test_rule_k_if_also_drops_a_legitimate_extra_condition_question():
    """Coordinator's note: 'if' as a clause opener also drops list questions with an extra condition. Allowed (it only tightens); shown."""
    q = "Which guests of kx-3a run nginx-edge, if they have more than 8 GB RAM?"
    assert flt.contrast_rule(q, "with_image.en.0.plain", "en") == "k_yes_no"


def test_rule_k_reads_the_language():
    assert flt.yes_no("Was läuft auf kx-3a außer chronyd?", "de") is False
    assert flt.yes_no("Was läuft auf kx-3a außer chronyd?", "de+en") is False  # German "Was" is not English "was"
    assert flt.yes_no("Was the container on kx-3a stopped?", "en") is True
    assert flt.yes_no("Gibt es auf kx-3a Gäste ohne chronyd?", "de") is True
    assert flt.yes_no("Which guests on kx-3a run chronyd?", "en") is False
    assert flt.yes_no("Can you tell me which guests on kx-3a run chronyd?", "en") is False
    assert flt.yes_no("kx-15a debian:11 vorhanden?", "de") is False  # named limit: a terse yes/no without a verb passes


def test_rule_l_only_in_list_type_families():
    q = "How many guests of kx-3a are running?"
    assert flt.count_over_list(q, "count_guests.en.0.plain") is False  # running-only count: §3.3 none, kept
    assert flt.count_over_list(q, "with_image.en.0.plain") is True
    assert flt.count_over_list("Wie viele Gäste auf kx-3a haben das Image ledger?", "with_image.de.0.plain") is True
    assert flt.count_over_list("Which hosts account for the most guests?", "node_os.en.0.plain") is False  # word boundary


def _row(q, family, source, lang="en", split="train"):
    return {"family": family, "split": split, "lang": lang, "question": q, "label": {"kind": "none" if source == "contrast" else
            family.split(".")[0]}, "source": source}


def test_filter_applies_k_and_l_to_contrasts_only_and_only_when_asked():
    rows = [_row("Is the hypervisor of the guest vm-7b recorded consistently?", "agree.en.1.plain", "phrasing"),
            _row("Is vm-7b running on kx-3a?", "agree.en.1.plain", "contrast"),
            _row("How many guests on kx-3a run corp/queue?", "with_image.en.0.plain", "contrast"),
            _row("Which guests on kx-3a run corp/queue with more than 4 CPUs?", "with_image.en.0.plain", "contrast")]
    assert flt.filter_rows(rows) == {}
    assert flt.filter_rows(rows, rules_kl=True) == {1: "k_yes_no", 2: "l_count_over_list"}


def _families(tmp_path):
    first = tmp_path / "first"
    first.mkdir()
    (first / "families.json").write_text(json.dumps(t1.families(), ensure_ascii=False))
    return first


def test_teacher_v3_prompt():
    fams = {f["id"]: f for f in t1.families()}
    p = t3.prompt(fams["with_image.de.1.terse"], t3.contrast_names(fams["with_image.de.1.terse"]))[0]["content"]
    assert "nicht alle" in p and "never a count" in p and "Never a yes/no question" in p
    assert "a list instead of the number" not in p  # only count families swap a number for a list
    assert p.count("\n1: node=") == 1 and "\n8: node=" in p and "\n9:" not in p
    c = t3.prompt(fams["count_guests.en.0.plain"], t3.contrast_names(fams["count_guests.en.0.plain"]))[0]["content"]
    assert "a list instead of the number" in c and "never a count" not in c and "nicht alle" not in c
    n = t3.prompt(fams["none.ip.plain"], t3.contrast_names(fams["none.ip.plain"]))[0]["content"]
    assert "the first 4 in German" in n and "names of set" not in n  # the ip pattern names no slot
    assert t3.contrast_names(fams["with_image.de.1.terse"]) != t1.names_for("with_image.de.1.terse", ("node", "image"), 8)


def test_teacher_v3_judge_keeps_the_first_five_survivors():
    f = {"id": "with_image.en.0.plain", "split": "dev", "lang": "en", "kind": "with_image"}
    cs = ["Is there a corp/queue container on kx-3a?", "How many guests on kx-3a run corp/queue?", "Which {node} guests?"] + \
         [f"Which guests on kx-3a run corp/queue with more than {i} CPUs?" for i in range(6)]
    rows, drops = t3.judge(f, cs)
    assert [r["question"] for r in rows] == cs[3:8]
    assert drops == {"k_yes_no": 1, "l_count_over_list": 1, "brace": 1, "surplus": 1}
    assert all(r["regen5"] and r["source"] == "contrast" and r["label"] == {"kind": "none"} and r["split"] == "dev" for r in rows)


def test_teacher_v3_dry_run_and_merge(tmp_path, monkeypatch):
    first = _families(tmp_path)
    out = tmp_path / "out"
    monkeypatch.setattr(sys, "argv", ["z13small_teacher_v3.py", "run", str(first), str(out), "--dry-run"])
    assert t3.main() == 0
    rep = json.loads((out / "report.json").read_text())
    assert rep["families_done"] == 200 and rep["not_reached"] == [] and rep["below_min_keep"] == []
    assert rep["contrasts_total"] == 1000 and rep["seed_offset"] == 3000
    seeds = {json.loads(x)["seed"] for x in open(out / "raw.jsonl")}
    import hashlib
    base = {int(hashlib.sha256(f["id"].encode()).hexdigest()[:8], 16) for f in t1.families()}
    assert {s - 3000 for s in seeds} <= base  # one call each, k = 0
    clean = tmp_path / "v6.jsonl"
    with open(clean, "w") as fh:
        fh.write(json.dumps({"row": 7, "src_row": 7, **_row("Which guests on kx-3a run chronyd?", "with_image.en.0.plain", "phrasing")}) + "\n")
        fh.write(json.dumps({"row": 9, "src_row": 9, **_row("old contrast", "with_image.en.0.plain", "contrast")}) + "\n")
    merged = tmp_path / "rows_v5.jsonl"
    monkeypatch.setattr(sys, "argv", ["z13small_teacher_v3.py", "merge", str(clean), str(out / "rows_contrasts.jsonl"), str(merged)])
    assert t3.main() == 0
    rows = [json.loads(x) for x in open(merged)]
    assert rows[0]["v6_row"] == 7 and "row" not in rows[0] and rows[0]["source"] == "phrasing"
    assert len(rows) == 1 + 1000 and all(r["src_row"] is None and r["regen5"] for r in rows[1:])
    assert not any(r["question"] == "old contrast" for r in rows)


def test_sample_refuses_a_population_below_the_sample_size(tmp_path, monkeypatch):
    clean = tmp_path / "c.jsonl"
    with open(clean, "w") as fh:
        for i in range(3):
            fh.write(json.dumps({"row": i, **_row(f"Which guests on kx-{i} have 8 GB?", "with_image.en.0.plain", "contrast")}) + "\n")
    monkeypatch.setattr(sys, "argv", ["z13small_filter.py", "sample", str(clean), str(tmp_path / "s.jsonl"), "--seed", "20261222"])
    with pytest.raises(SystemExit) as e:
        flt.main()
    assert "fewer contrasts than the sample size" in str(e.value)


def test_no_token_cap_anywhere():
    for name in ("z13small_teacher_v3.py", "z13small_contrast_check_v2.py"):
        src = (ROOT / "scripts" / name).read_text()
        assert "max_tokens" not in src and "n_predict" not in src


def test_a2_b2_change_only_the_named_clauses():
    q = "<QUESTION>"
    a, a2 = cc.prompt_a(q), cc2.prompt_a2(q)
    assert a2 == a.replace(cc2.OLD_A_NONE, cc2.NEW_A_NONE).replace(cc2.OLD_A_SCOPE, cc2.NEW_A_SCOPE) and a2 != a
    assert "a number where the type gives a list" not in a2 and "containers of a Proxmox node are its guests" in a2
    b, b2 = cc.prompt_b(q), cc2.prompt_b2(q)
    assert b2 == b.replace(cc2.OLD_B_3, cc2.NEW_B_3).replace(cc2.OLD_B_4, cc2.NEW_B_4) and b2 != b
    assert "swaps a number for a list" not in b2 and "a count of the items in a list the type returns" in b2
    cc2.use_d5_prompts()
    try:
        assert list(cc.PROMPTS) == ["A2", "B2"]
    finally:
        cc.PROMPTS = {"A": cc.prompt_a, "B": cc.prompt_b}
