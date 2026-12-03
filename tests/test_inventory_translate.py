"""The VI logic path's translator (inventory_translate): the template parser ported from parser M, the pluggable choice, the output
contract. The frozen Z13-2 test set itself is never in this repository (production inventory pages); its gate runs from a local
pinned path (scripts/logic_gate.py)."""
import hashlib
import json
from pathlib import Path

import pytest

from vi_mcp import inventory_facts as F
from vi_mcp import inventory_rules as R
from vi_mcp import inventory_translate as T

FIXTURE = json.loads((Path(__file__).resolve().parent / "fixtures" / "inventory_pages.json").read_text())


@pytest.fixture()
def kb():
    F.forget()
    return F.build(FIXTURE["pages"])[0]


def test_the_templates_are_the_frozen_z13_2_file():
    """PREREG_Z13_2 §3.4 froze the templates by sha256; the port must use that file unchanged (parser M's 490/490 depends on it)."""
    assert hashlib.sha256(T.TEMPLATES.read_bytes()).hexdigest() == "18bf5d1aca74eac0a6ed82ba4593193acc7ee3da4a37f523f74a33920c53a4f6"
    t = json.loads(T.TEMPLATES.read_text(encoding="utf-8"))
    assert set(T.SLOTS) == set(R.TYPES) and all(len(t[k]["en"]) == 3 and len(t[k]["de"]) == 3 for k in R.TYPES)


def _fill(form, values):
    for k, v in values.items():
        form = form.replace("{" + k + "}", v)
    return form


VALUES = {"count_guests": {"node": "node1"}, "count_stopped": {"node": "node2"}, "count_containers": {"host": "vm1"},
          "agree": {"guest": "vm2"}, "absent_unit": {"node": "node1", "unit": "ssh"}, "with_image": {"node": "node1", "image": "pg:16"},
          "node_os": {"image": "nginx:1"}}


@pytest.mark.parametrize("typ", R.TYPES)
def test_every_template_form_parses_to_its_goal(kb, typ):
    t = json.loads(T.TEMPLATES.read_text(encoding="utf-8"))[typ]
    vals = VALUES[typ]
    want = (typ, vals[T.SLOTS[typ][0]], vals[T.SLOTS[typ][1]] if len(T.SLOTS[typ]) > 1 else None)
    for lang in ("en", "de"):
        for form in t[lang]:
            r = T.translate("parser", _fill(form, vals), kb, None, [])
            assert r["state"] == "goal" and r["goal"] == want, (lang, form, r)
            assert R.parse_goal(r["atom"]) == (want, None)  # the output contract


def test_free_phrasing_and_unlisted_names_are_refused_by_name(kb):
    r = T.translate("parser", "how many vms does node1 have right now?", kb, None, [])
    assert r == {**r, "state": "no_goal", "goal": None, "atom": "goal(none).", "reason": "no_template_match"}
    r = T.translate("parser", "How many guests does the Proxmox node frontend list?", kb, None, [])  # not host-like, not known: not offered
    assert r["state"] == "no_goal" and r["reason"] == "no_template_match"
    # a host-like name the inventory does not know IS offered (inventory_rules.question_names); the solver names it unknown_entity
    r = T.translate("parser", "How many guests does the Proxmox node node9 list?", kb, None, [])
    assert r["goal"] == ("count_guests", "node9", None)
    assert R.answer(kb, F.Pages(FIXTURE["pages"]), [], r["goal"])["state"] == "unknown_entity"


def test_the_small_model_and_unknown_translators_are_unavailable_never_a_fallback(kb):
    q = "How many guests does the Proxmox node node1 list?"
    for name in ("small", "tiny"):
        r = T.translate(name, q, kb, None, [])
        assert r["state"] == "translator_unavailable" and r["goal"] is None and r["reason"]
    r = T.translate("large", q, kb, None, [], call=None)  # no model configured: refused, not answered by the parser
    assert r["state"] == "translator_unavailable"


def test_the_large_translator_goes_through_the_contract(kb):
    q = "How many guests does the Proxmox node node1 list?"
    r = T.translate("large", q, kb, F.Pages(FIXTURE["pages"]), [], call=lambda msgs, grammar: {"text": 'goal(count_guests,"node1",none).'})
    assert r["state"] == "goal" and r["goal"] == ("count_guests", "node1", None) and len(r["rounds"]) == 1
    r = T.translate("large", q, kb, F.Pages(FIXTURE["pages"]), [], call=lambda msgs, grammar: {"text": "goal(none)."})
    assert r["state"] == "no_goal" and r["reason"] == "model_wrote_none"
