"""Z17: are the German forms of a lexicon the ones on the recorded de.wiktionary revisions? (docs/Z17_STAGE2.md §5 b)

  python -I scripts/z17_lexcheck.py LEXICON.json [--show]

Fetches every recorded revid and compares each form with the inflection table of that revision. Prints counts per check; --show names
the entries and is for the dev lexicon only, never for the sealed one. Not in any table, so not checked: verb frame, case and
preposition, the plural of a verb (checked by rule: prefix + plural = infinitive), an adjective stem that differs from its lemma, all
English forms. Exit code 0 = every checked form found.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.parse
import urllib.request

API = "https://de.wiktionary.org/w/api.php"
KIND = {"noun": "Substantiv", "adjective": "Adjektiv", "verb": "Verb"}


def fetch(revids: list[int]) -> dict:
    """revid -> (page title, wikitext); a revid the wiki does not return is absent."""
    out = {}
    for i in range(0, len(revids), 20):
        q = urllib.parse.urlencode({"action": "query", "prop": "revisions", "revids": "|".join(map(str, revids[i:i + 20])),
                                    "rvprop": "ids|content", "rvslots": "main", "format": "json", "formatversion": "2"})
        req = urllib.request.Request(API + "?" + q, headers={"User-Agent": "lexicon-form-check/1.0"})
        for p in json.load(urllib.request.urlopen(req, timeout=60)).get("query", {}).get("pages", []):
            for r in p.get("revisions", []):
                out[r["revid"]] = (p["title"], r["slots"]["main"]["content"])
    return out


def tables(text: str, kind: str) -> list[dict]:
    """The German inflection tables of a page, each as {field: value}; a page may hold several (homonyms)."""
    out = []
    for m in re.finditer(r"\{\{Deutsch " + KIND[kind] + r" Übersicht(.*?)\n\}\}", text, re.S):
        out.append({k.strip(): v.strip() for k, _, v in (x.partition("=") for x in m.group(1).split("\n|")) if v.strip()})
    return out


def values(t: dict, field: str) -> set:
    """A field with its numbered and starred variants: "Genitiv Singular", "Genitiv Singular 1", "Genitiv Singular*"."""
    vs = {v for k, v in t.items() if re.fullmatch(re.escape(field) + r"[ 0-9*]*", k)}
    return {re.sub(r"^\((.*)\)$", r"\1", x.strip()) for v in vs for x in re.split(r"<br ?/?>|,", v)}


def checks(e: dict, t: dict) -> dict:
    """check name -> bool against one table."""
    d = e["de"]
    if e["kind"] == "noun":
        c = {"gender": d["gender"] in values(t, "Genus"), "lemma": d["lemma"] in values(t, "Nominativ Singular"),
             "gen_sg": d["gen_sg"] in values(t, "Genitiv Singular"), "nom_pl": d["nom_pl"] in values(t, "Nominativ Plural"),
             "dat_pl": d["dat_pl"] in values(t, "Dativ Plural")}
        acc = values(t, "Akkusativ Singular")
        # weak = the accusative singular differs from the lemma (Kunde, Kunden); strong, fem and neut = it does not
        c["decl"] = bool(acc) and (d["lemma"] not in acc if d["decl"] == "weak" else d["lemma"] in acc)
        return c
    if e["kind"] == "adjective":
        return {"lemma": d["lemma"] in values(t, "Positiv")}
    third = d["pres_3sg"] + (" " + d["prefix"] if d["prefix"] else "")
    return {"pres_3sg": third in values(t, "Präsens_er, sie, es"), "pres_3pl_rule": d["prefix"] + d["pres_3pl"] == d["inf"]}


def check_entry(e: dict, page) -> dict:
    """The checks of the table that agrees best; every form must come from the same table."""
    if page is None:
        return {"revision_found": False}
    title, text = page
    c = {"revision_found": True, "page_is_lemma": title == (e["de"].get("lemma") or e["de"].get("inf"))}
    ts = tables(text, e["kind"])
    c["table_found"] = bool(ts)
    if ts:
        c.update(max((checks(e, t) for t in ts), key=lambda x: sum(x.values())))
    return c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lexicon")
    ap.add_argument("--part2", help="also write {pred: participle} of the transitive verbs to this file (grammar: passive)")
    ap.add_argument("--show", action="store_true", help="name the entries that fail (dev lexicon only)")
    a = ap.parse_args()
    lex = json.load(open(a.lexicon, encoding="utf-8"))
    if a.show and lex.get("lexicon") != "dev":
        sys.exit("--show is for the dev lexicon only")
    ents = lex["entries"]
    pages = fetch(sorted({e["source"]["revid"] for e in ents}))
    n, bad, failed = {}, {}, 0
    for e in ents:
        c = check_entry(e, pages.get(e["source"]["revid"]))
        failed += not all(c.values())
        for k, ok in c.items():
            k = k if k in ("revision_found", "page_is_lemma", "table_found") else e["kind"] + "." + k
            n[k] = n.get(k, 0) + 1
            bad[k] = bad.get(k, 0) + (not ok)
        if a.show and not all(c.values()):
            print(e["pred"], [k for k, ok in c.items() if not ok], e["de"], file=sys.stderr)
    part2, part2_bad = {}, 0
    for e in ents:
        if e["kind"] == "verb" and e["de"]["case"] == "acc" and not e["de"]["prep"]:
            page = pages.get(e["source"]["revid"])
            vs = {v for t in (tables(page[1], "verb") if page else []) if all(checks(e, t).values()) for v in values(t, "Partizip II")}
            if len(vs) == 1:
                part2[e["pred"]] = vs.pop()
            else:
                part2_bad += 1  # none or several: no participle, so the grammar makes no passive of this verb
    if a.part2:
        with open(a.part2, "w", encoding="utf-8") as f:
            json.dump(part2, f, ensure_ascii=False, indent=1, sort_keys=True)
    skip = sum(e["kind"] == "adjective" and e["de"]["attr_stem"] != e["de"]["lemma"] for e in ents)
    print(json.dumps({"entries": len(ents), "entries_with_a_fault": failed, "not_checkable": {"attr_stem": skip},
                      "part2": {"found": len(part2), "none_or_several": part2_bad},
                      "checks": {k: {"n": n[k], "wrong": bad[k]} for k in sorted(n)}}, indent=1))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
