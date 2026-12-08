"""Triggers for documentation (0.26.0): imported documentation gets host: and topic: hashtags so it can appear before matching actions.

Imported documentation (Confluence company docs, vendor docs, manuals) carried only administrative hashtags (space:, seite:, area:).
Hints before an action are found through triggers (tool:, host:, topic:), so documentation hardly ever appeared unasked — measured
10.11.2026: 73 of 12,994 Confluence objects ever recalled. This sleep step adds triggers, conservatively:

- host: only hosts the memory already knows from outside the documentation (host: hashtags of experiences, insights, rules, skills), found
  in text or content as the full name or as a first label with a digit (e.g. db0137 for db0137.example.org). No new hosts are guessed.
- topic: only topics that learned knowledge already uses (insights, rules, skills outside the documentation, at least THEMA_MIN objects),
  found as a whole word in the object's text (title line) — not in the body, which mentions far too much. Experiences are not a source:
  their topic: values come from shell words (topic:for, topic:from).
- Links are removed first (the wiki's own host name is in every page link). A host found in more than HOST_DF_MAX, a topic in more than
  THEMA_DF_MAX of all documentation says nothing specific and is skipped (measured: topic:lanao would have hit every Stibo page).
- At most HOST_MAX / THEMA_MAX per object; recorded in data.derived_triggers and in the change history. No edges are created
  (edge explosion of 09.11.2026: 2.49 M edges).
"""
from __future__ import annotations

import re
import threading
import time

from . import memory as g
from .log_output import log

VERSION = 2  # 2 (0.69.1): STOPWORDS — function and filler words are never a topic trigger (an import of 17.11.2026 set topic:for,
#              topic:old, topic:error on documentation because learned knowledge carried them as topics)
#: 0.70.10: SYSTEM_TOPICS — a topic an agent assigns by meaning is never derived from a page's words (Stack Exchange pages with
#: "requirement" in the title became topic:requirement and filled the index section of the user's decisions: 13 of 111,735 pages on
#: 19.11.2026). No VERSION bump for 13 pages: run() takes the pages that carry a derived system topic along with the stale ones.
#: topics with a fixed meaning set by an agent or the server (rule 6: topic:requirement = what the user decided) — never a derived trigger
SYSTEM_TOPICS = frozenset({"requirement", "open", "offen"})
#: words that are no topic however often learned knowledge used them as one (English and German function and filler words)
STOPWORDS = frozenset("""
a an and are as at be by for from has have in into is it its new no not of old on or out so the to up use used using was were
what when where which with error errors info note notes page pages part step steps test tests example examples general other
der die das den dem des ein eine einer und oder mit von vom zu zur zum im in ist sind für fuer auf aus bei nach über ueber
unter wie was wer neu alt fehler hinweis seite teil beispiel test allgemein sonstiges
""".split())
DOC_TAGS = ("knowledge_kind:company-docs", "knowledge_kind:external-docs", "knowledge_kind:manual")
HOST_MAX, THEMA_MAX = 5, 5
THEMA_MIN = 3
BATCH = 3000
HOST_DF_MAX, THEMA_DF_MAX = 0.02, 0.05
DF_MIN_DOCS = 200  # below this, shares say nothing
_URL = re.compile(r"[a-z][a-z0-9+.-]*://\S+", re.I)
_HOST_OK = re.compile(r"^[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,10}$")
_TOKEN = re.compile(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)*")
_WORD = re.compile(r"[a-zäöüß0-9][a-zäöüß0-9._-]*[a-zäöüß0-9]|[a-zäöüß0-9]")


def _doc_ids_sql() -> str:
    return f"SELECT object_id FROM tag WHERE tag IN ({','.join('?' * len(DOC_TAGS))})"


def vocabulary() -> tuple[dict[str, str], set[str]]:
    """(name → host: value, thema words). Names: full host names and unambiguous first labels that contain a digit."""
    with g.reading() as con:  # 0.81.1: beside the writer (2.1 s under the global lock on a copy of production)
        hosts = [r[0][5:].lower() for r in con.execute(
            f"SELECT DISTINCT t.tag FROM tag t JOIN object o ON o.id = t.object_id WHERE t.tag LIKE 'host:%' "
            f"AND o.kind IN ('experience', 'insight', 'rule', 'skill') AND o.id NOT IN ({_doc_ids_sql()})", DOC_TAGS)]
        themen = {r[0][6:].lower() for r in con.execute(
            f"SELECT t.tag FROM tag t JOIN object o ON o.id = t.object_id WHERE t.tag LIKE 'topic:%' "
            f"AND o.kind IN ('insight', 'rule', 'skill') AND o.id NOT IN ({_doc_ids_sql()}) "
            f"GROUP BY t.tag HAVING COUNT(DISTINCT o.id) >= ?", (*DOC_TAGS, THEMA_MIN))}
    names: dict[str, str] = {}
    short: dict[str, set[str]] = {}
    for h in hosts:
        if not _HOST_OK.match(h):
            continue
        names[h] = h
        first = h.split(".", 1)[0]
        if len(first) >= 4 and any(ch.isdigit() for ch in first):
            short.setdefault(first, set()).add(h)
    for first, full in short.items():
        if len(full) == 1 and first not in names:
            names[first] = next(iter(full))
    return names, {t for t in themen if len(t) >= 3 and t not in STOPWORDS and t not in SYSTEM_TOPICS}


def common_sets(names: dict[str, str], themen: set[str], pause: float = 0.0) -> tuple[set[str], set[str]]:
    """Hosts and topics found in more than HOST_DF_MAX / THEMA_DF_MAX of all documentation (with at least DF_MIN_DOCS documents) —
    no specific trigger. Also used by the documentation import (0.69.1), which keeps the result.
    0.81.1: read in chunks on a read connection. Before, one query loaded every documentation page with its content under the global
    lock (211,159 rows, 502 MB, 2.2 s on a copy of production), then 38 s of Python ran in the request that happened to need it.
    pause: seconds to sleep between chunks (the background refresh), so the other threads get the interpreter."""
    with g.reading() as con:
        ids = sorted({r[0] for r in con.execute(_doc_ids_sql(), DOC_TAGS)})
    hdf: dict[str, int] = {}
    tdf: dict[str, int] = {}
    rows = 0
    for k in range(0, len(ids), CHUNK):
        part = ids[k:k + CHUNK]
        with g.reading() as con:
            got = con.execute(f"SELECT text, json_extract(data, '$.content') FROM object WHERE id IN ({','.join('?' * len(part))})",
                              part).fetchall()
        rows += len(got)
        for text, content in got:
            h, t = derive(text or "", content or "", names, themen, limit=False)
            for x in h:
                hdf[x] = hdf.get(x, 0) + 1
            for x in t:
                tdf[x] = tdf.get(x, 0) + 1
        if pause:
            time.sleep(pause)
    if rows < DF_MIN_DOCS:
        return set(), set()
    common = ({x for x, n in hdf.items() if n > HOST_DF_MAX * rows}, {x for x, n in tdf.items() if n > THEMA_DF_MAX * rows})
    _last_common[:] = sorted(common[0] | common[1])
    return common


def derive(text: str, content: str, names: dict[str, str], themen: set[str], limit: bool = True) -> tuple[list[str], list[str]]:
    tokens = set(_TOKEN.findall(_URL.sub(" ", f"{text}\n{content}").lower()))
    hosts = sorted({names[t] for t in tokens if t in names})[:HOST_MAX if limit else None]
    words = set(_WORD.findall(text.lower()))
    topics = sorted(t for t in themen if t in words and t not in STOPWORDS)[:THEMA_MAX if limit else None]
    return hosts, topics


def run(batch: int = BATCH) -> dict:
    """One sleep step: documentation objects not yet processed with this VERSION, oldest first, at most `batch`."""
    names, themen = vocabulary()
    with g.lock:
        ids = [r[0] for r in g.db().execute(
            f"SELECT id FROM object WHERE id IN ({_doc_ids_sql()}) AND mode NOT IN ('merged', 'refuted', 'withdrawn') "
            "AND COALESCE(CAST(json_extract(data, '$.derived_triggers.version') AS REAL), 0) < ? ORDER BY ts LIMIT ?", (*DOC_TAGS, VERSION, batch))]
        system = tuple(f"topic:{t}" for t in sorted(SYSTEM_TOPICS))
        carrying = [r[0] for r in g.db().execute(  # 0.70.10: pages an earlier run gave a system topic — only a derived one is taken off
            f"SELECT DISTINCT object_id FROM tag WHERE tag IN ({','.join('?' * len(system))}) AND object_id IN ({_doc_ids_sql()})",
            (*system, *DOC_TAGS)) if r[0] not in ids][:batch]
    for oid, o in g.load_many(carrying).items():
        if SYSTEM_TOPICS & set((o.data.get("derived_triggers") or {}).get("topic") or []):
            ids.append(oid)
    too_common_h: set[str] = set()
    too_common_t: set[str] = set()
    if ids:  # document frequency over all documentation: what fits too much of it is no specific trigger
        too_common_h, too_common_t = common_sets(names, themen, pause=PAUSE_S)
        names = {k: v for k, v in names.items() if v not in too_common_h}
        themen = themen - too_common_t
    report = {"geprueft": 0, "mit_host": 0, "mit_thema": 0, "hashtags_neu": 0, "bekannte_hosts": len(set(names.values())), "themen": len(themen),
              "zu_haeufig": sorted(too_common_h | too_common_t)[:20]}
    for oid in ids:
        o = g.load(oid)
        if o is None:
            continue
        report["geprueft"] += 1
        hosts, topics = derive(o.text, str(o.data.get("content") or ""), names, themen)
        # 0.69.1: topics an earlier version derived that are filler words now (topic:for, topic:old …) are taken off again
        stale = [f"topic:{t}" for t in (o.data.get("derived_triggers") or {}).get("topic") or [] if t in STOPWORDS | SYSTEM_TOPICS]
        stale = [t for t in stale if t in o.hashtags]
        if stale:
            o.hashtags = [t for t in o.hashtags if t not in stale]
            o.change("vi", "derived triggers removed: " + " ".join(stale), "sleep: filler words are no topic (doc_triggers.STOPWORDS)")
            report["entfernt"] = report.get("entfernt", 0) + len(stale)
        new = [f"host:{h}" for h in hosts] + [f"topic:{t}" for t in topics]
        new = [t for t in new if t not in o.hashtags and g.TAG.match(t)]
        o.data["derived_triggers"] = {"version": VERSION, "host": hosts, "topic": topics}
        if new:
            report["mit_host"] += bool(hosts)
            report["mit_thema"] += bool(topics)
            report["hashtags_neu"] += len(new)
            o.hashtags = sorted(set(o.hashtags) | set(new))
            o.change("vi", "derived triggers: " + " ".join(f"+{t}" for t in new), "sleep: known hosts and topics found in the documentation")
        g.save(o)  # without link_similar: no new edges
    report["offen"] = _remaining()
    return report


_cache: dict = {"at": 0.0, "db": None, "names": {}, "topics": set()}
CHUNK = 100                  # documentation pages per chunk (about 20 ms of Python)
PAUSE_S = 0.02               # between chunks in the background
VOCABULARY_AGE_S = 86400.0   # 0.81.1: a day (was an hour) — recomputing it costs about a minute of Python over all documentation
RETRY_S = 300.0              # after a failed computation, the next one starts at the earliest this much later
_background = {"on": False, "thread": None, "failed_at": None}
_background_lock = threading.Lock()


class NotReady(ValueError):
    """The vocabulary is still being computed in the background (the first time after a server start)."""


def _compute(pause: float = 0.0) -> tuple[dict[str, str], set[str]]:
    names, themen = vocabulary()
    common_h, common_t = common_sets(names, themen, pause)
    return {k: v for k, v in names.items() if v not in common_h}, themen - common_t


def _refresh_in_background() -> None:
    with _background_lock:
        th = _background["thread"]
        if th is not None and th.is_alive():
            return
        if _background.get("failed_at") is not None and time.monotonic() - _background["failed_at"] < RETRY_S:
            return  # 1f: a computation that keeps failing must not start again on every call that needs it
        db = g.db()

        def work():
            t0 = time.monotonic()
            try:
                names, topics = _compute(PAUSE_S)
                _background["failed_at"] = None
                if g.db() is db:  # still the same database
                    _cache.update(at=time.monotonic(), db=db, names=names, topics=topics)
                    log(f"documentation vocabulary: {len(set(names.values()))} hosts, {len(topics)} topics in {time.monotonic() - t0:.0f} s")
            except Exception as e:  # noqa: BLE001 — named; the old vocabulary stays in use
                _background["failed_at"] = time.monotonic()
                log(f"documentation vocabulary: failed — {type(e).__name__}: {str(e)[:200]}")
        _background["thread"] = threading.Thread(target=work, name="vi-doc-vocabulary", daemon=True)
        _background["thread"].start()


def launch() -> None:
    """Server start: from now on the vocabulary is computed in the background only, never inside a request."""
    _background["on"] = True
    _refresh_in_background()


def cached_vocabulary(max_age: float | None = None) -> tuple[dict[str, str], set[str]]:
    """vocabulary() without the hosts and topics too common in the documentation (common_sets), kept for VOCABULARY_AGE_S per database —
    for the paths that tag one object at a time: the documentation import (0.69.0) and the qualification on access (0.69.2).
    0.81.1: in a running server (launch) an old one is used while the new one is computed in the background, and NotReady is raised
    until the first is there. Without a server it is computed here, as before."""
    max_age = VOCABULARY_AGE_S if max_age is None else max_age
    db, now = g.db(), time.monotonic()
    have = _cache["db"] is db
    if not have or now - _cache["at"] > max_age:
        if not _background["on"]:
            names, topics = _compute()
            _cache.update(at=now, db=db, names=names, topics=topics)
        else:
            _refresh_in_background()
            if not have:
                raise NotReady("the documentation vocabulary is being prepared — send this again in a minute or two")
    return _cache["names"], _cache["topics"]


def is_doc(o) -> bool:
    return any(t in o.hashtags for t in DOC_TAGS)


def stale(o) -> bool:
    """A documentation object whose triggers were derived by an older version (or never)."""
    return is_doc(o) and float(((o.data.get("derived_triggers") or {}).get("version")) or 0) < VERSION


def refresh(o, who: str = "vi", why: str = "on access") -> list[str]:
    """Derive the triggers of one documentation object now (the rules of run(), the cached vocabulary): add host:/topic:, take filler
    topics an earlier version derived off again, record data.derived_triggers. Returns the hashtags added (and "-tag" for removed)."""
    try:
        names, themen = cached_vocabulary()
    except NotReady:
        return []  # the object stays stale; the next access after the vocabulary is there refreshes it
    hosts, topics = derive(o.text, str(o.data.get("content") or ""), names, themen)
    removed = [f"topic:{t}" for t in ((o.data.get("derived_triggers") or {}).get("topic") or []) if t in STOPWORDS | SYSTEM_TOPICS]
    removed = [t for t in removed if t in o.hashtags]
    new = [t for t in [f"host:{h}" for h in hosts] + [f"topic:{t}" for t in topics] if t not in o.hashtags and g.TAG.match(t)]
    o.hashtags = sorted((set(o.hashtags) - set(removed)) | set(new))
    o.data["derived_triggers"] = {"version": VERSION, "host": hosts, "topic": topics, "at": why}
    if new or removed:
        o.change(who, "derived triggers: " + " ".join([f"+{t}" for t in new] + [f"-{t}" for t in removed]), f"{why}: doc_triggers v{VERSION}")
    g.save(o)
    return new + [f"-{t}" for t in removed]


#: 0.69.0: what the last run found too common to be a specific trigger — the import (doc_import) leaves it out as well
_last_common: list[str] = []


def too_common() -> list[str]:
    """Hosts and topics the last sleep step found in too much of the documentation (empty until it ran in this process)."""
    return list(_last_common)


def _remaining() -> int:
    with g.lock:
        return g.db().execute(
            f"SELECT COUNT(*) FROM object WHERE id IN ({_doc_ids_sql()}) AND mode NOT IN ('merged', 'refuted', 'withdrawn') "
            "AND COALESCE(CAST(json_extract(data, '$.derived_triggers.version') AS REAL), 0) < ?", (*DOC_TAGS, VERSION)).fetchone()[0]
