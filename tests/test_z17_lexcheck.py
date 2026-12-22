"""The Z17 lexicon form check finds a wrong form (no network: the pages are fixtures in the wiki's own table syntax)."""
import copy
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import z17_lexcheck as L  # noqa: E402

PAGES = {"Schrank": """== Schrank ({{Sprache|Deutsch}}) ==
{{Deutsch Substantiv Übersicht
|Genus=m
|Nominativ Singular=Schrank
|Nominativ Plural=Schränke
|Genitiv Singular 1=Schranks
|Genitiv Singular 2=Schrankes
|Dativ Singular=Schrank
|Dativ Singular*=Schranke
|Dativ Plural=Schränken
|Akkusativ Singular=Schrank
|Akkusativ Plural=Schränke
|Bild=Schrank.jpg|mini|1|ein ''Schrank''
}}
""", "Kunde": """{{Deutsch Substantiv Übersicht
|Genus=f
|Nominativ Singular=Kunde
|Nominativ Plural=Kunden
|Genitiv Singular=Kunde
|Dativ Plural=Kunden
|Akkusativ Singular=Kunde
}}
{{Deutsch Substantiv Übersicht
|Genus=m
|Nominativ Singular=Kunde
|Nominativ Plural=Kunden
|Genitiv Singular=Kunden
|Dativ Plural=Kunden
|Akkusativ Singular=Kunden
}}
""", "teuer": """{{Deutsch Adjektiv Übersicht
|Positiv=teuer
|Komparativ=teurer
}}
""", "abhängen": """{{Deutsch Verb Übersicht
|Präsens_ich=hänge ab
|Präsens_er, sie, es=hängt ab
|Partizip II=abgehangen
}}
"""}
ENTRIES = [
    {"kind": "noun", "de": {"lemma": "Schrank", "gender": "m", "decl": "strong", "gen_sg": "Schrankes", "nom_pl": "Schränke", "dat_pl": "Schränken"}},
    {"kind": "noun", "de": {"lemma": "Kunde", "gender": "m", "decl": "weak", "gen_sg": "Kunden", "nom_pl": "Kunden", "dat_pl": "Kunden"}},
    {"kind": "adjective", "de": {"lemma": "teuer", "attr_stem": "teur"}},
    {"kind": "verb", "de": {"inf": "abhängen", "prefix": "ab", "pres_3sg": "hängt", "pres_3pl": "hängen", "prep": "von", "case": "dat"}}]
CHECKED = {"noun": ["lemma", "gender", "decl", "gen_sg", "nom_pl", "dat_pl"], "adjective": ["lemma"], "verb": ["inf", "prefix", "pres_3sg", "pres_3pl"]}


def name(e):
    return e["de"].get("lemma") or e["de"]["inf"]


@pytest.mark.parametrize("e", ENTRIES, ids=name)
def test_right_forms_pass_and_every_wrong_form_is_found(e):
    page = (name(e), PAGES[name(e)])
    assert all(L.check_entry(e, page).values())
    for f in CHECKED[e["kind"]]:
        m = copy.deepcopy(e)
        m["de"][f] = {"gender": "n", "decl": "weak" if e["de"].get("decl") == "strong" else "strong"}.get(f, e["de"][f] + "x")
        assert not all(L.check_entry(m, page).values()), f


def test_a_missing_revision_page_or_table_is_a_fault():
    e = ENTRIES[0]
    assert not all(L.check_entry(e, None).values())
    assert not all(L.check_entry(e, ("Kasten", PAGES["Schrank"])).values())
    assert not all(L.check_entry(e, ("Schrank", "kein Eintrag")).values())


def test_forms_of_two_homonyms_are_not_mixed():
    e = copy.deepcopy(ENTRIES[1])
    e["de"]["gender"] = "f"  # feminine Kunde has the genitive Kunde
    assert not all(L.check_entry(e, ("Kunde", PAGES["Kunde"])).values())
