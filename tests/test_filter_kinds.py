"""0.81.2: recall(kinds=…) without a list of every object of these kinds (memory._filter_sql). The rows and their order are those of the
list form; only the way to them differs. Before, every action listed all insights — imported documentation too — to check its
candidates: 706 ms with 312,490 insights on a copy of production (08.12.2026)."""
import itertools
import random
import re
import sqlite3

import pytest

from vi_mcp import memory as g

KINDS = ("insight", "rule", "skill", "image", "page")


def _fill(n=240):
    rnd = random.Random(3)
    ts = [f"2026-12-0{d}T10:00:0{s}.000+00:00" for d in range(1, 8) for s in (0, 5)]
    for i in range(n):
        kind = rnd.choice(("insight", "insight", "insight", "rule", "skill", "experience", "experience", "experience", "search", "image"))
        tags = rnd.sample(["tool:Bash", "skill:Bash", "topic:git", "topic:nginx", "host:web1.example", "topic:rare"], rnd.randint(0, 3))
        o = g.new_object(kind, f"{kind} number {i} about nginx", tags, {"source": "t"}, instance=rnd.choice(("a", "b")),
                         visibility=rnd.choice(("shared", "internal", "private")), index=rnd.choice(("global", "proj", "ext")), link=False)
        o.mode = rnd.choice(("active", "active", "active", "archived", "disputed", "merged", "quarantine", "refuted"))
        o.last_at = rnd.choice(ts)  # many ties: the order among equal times must stay too
        g.save(o)
    # an object whose id does not tell its kind (production: two images with an insight's id) and one without any hashtags
    o = g.new_object("image", "an image stored as an insight first", ["topic:git"], {"source": "t"}, instance="a", oid="erkenntnis:abc", link=False)
    with g.lock:
        g.db().execute("INSERT INTO object (id, kind, ts, last_at, text) VALUES ('insight:notags', 'insight', '2026', '2026', 'no tags')")
        g.db().execute("UPDATE vi_index SET explicit = 2 WHERE name = 'ext'")
        g.db().commit()
    g._scopes_cache.clear() if hasattr(g, "_scopes_cache") and hasattr(g._scopes_cache, "clear") else None
    return o


def _both(monkeypatch, f):
    real = g._kinds_only
    monkeypatch.setattr(g, "_kinds_only", lambda group: False)  # the list form, as before 0.81.2
    old = f()
    monkeypatch.setattr(g, "_kinds_only", real)
    return old, f()


FILTERS = ["(tool:Bash OR skill:Bash OR topic:git)", "topic:nginx", "topic:rare !host:web1.example", "(topic:git OR topic:nginx) nginx",
           "kind:insight topic:git", "kind:insight", "tool:Ba*", "(kind:insight OR kind:experience) topic:git", "topic:git mode:archived", "number"]


@pytest.mark.parametrize("few", [0, 500])
def test_the_same_objects_in_the_same_order(gd, monkeypatch, few):
    """Every filter × kinds × viewer, for both ways (few objects of a kind, or many), ties in time included."""
    _fill()
    monkeypatch.setattr(g, "FEW_OF_A_KIND", few)
    n = hits = 0
    for f, kinds, viewer in itertools.product(FILTERS, (KINDS, ("experience",), ("search",), ("image",), KINDS + ("experience",), (), ("insight", "search")),
                                              ("a", "b", None)):
        def ids():
            groups, remove, _w = g.parse_filter(f, g.known_kinds())
            gr = groups + ([[f"kind:{k}" for k in kinds]] if kinds else [])
            sql, par = g._filter_sql(gr, remove, viewer)
            with g.reading() as con:
                return [r[0] for r in con.execute(sql + " ORDER BY last_at DESC LIMIT 400", par)]
        old, new = _both(monkeypatch, ids)
        assert old == new, (f, kinds, viewer)
        a, b = _both(monkeypatch, lambda: [o.id for _s, o, _w in g.recall(f, limit=28, kinds=kinds, viewer=viewer)])
        assert a == b, (f, kinds, viewer)
        n, hits = n + 1, hits + bool(old)
    assert n == 210 and hits > 100


def test_an_object_whose_id_does_not_tell_its_kind_is_still_found(gd, monkeypatch):
    o = _fill(60)
    monkeypatch.setattr(g, "FEW_OF_A_KIND", 0)
    for kinds in (("image",), KINDS):
        assert o.id in [x.id for _s, x, _w in g.recall("topic:git", limit=200, kinds=kinds, viewer="a")]
    assert "insight:notags" not in [x.id for _s, x, _w in g.recall("topic:git", limit=200, kinds=KINDS, viewer=None)]


def test_an_experiences_id_starts_with_its_kind(gd):
    """The one thing told by the id (experiences are left out of the lists by it)."""
    o = g.new_object("experience", "x", ["tool:Bash"], {}, instance="a")
    assert o.id.split(":")[0] in ("experience", "erfahrung")


@pytest.mark.parametrize("few", [0, 500])
def test_no_list_of_every_object_of_a_kind(gd, monkeypatch, few):
    """The statement an action's hint search runs: no subquery over the hashtags of kinds, no scan of the object table."""
    if not isinstance(g.db(), sqlite3.Connection):
        pytest.skip("PostgreSQL plans the lists itself")
    _fill(60)
    monkeypatch.setattr(g, "FEW_OF_A_KIND", few)
    sql, par = g._filter_sql([["tool:Bash", "topic:git"], [f"kind:{k}" for k in KINDS]], [], "a")
    assert "kind:insight" not in par and "insight" in par
    plan = " | ".join(r[3] for r in g.db().execute("EXPLAIN QUERY PLAN " + sql + " ORDER BY last_at DESC LIMIT 400", par))
    assert not re.search(r"\bSCAN object\b", plan) and ("object_kind_ts" in plan) == (few == 500), plan
    alone, _p = g._filter_sql([["kind:insight"]], [], "a")
    assert "kind ||" not in alone  # nothing else finds the candidates: the list, as before
