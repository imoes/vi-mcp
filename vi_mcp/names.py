"""Stored names: German (up to 0.66.x) → English (0.67.0). The one table of every renamed stored name.

Used by
- the migration of an existing database when it is opened (`rename_schema`): tables and columns are renamed in place, values,
  hashtags and data keys are rewritten — nothing is copied, nothing is dropped;
- the reading of old names that still arrive: tool input of clients registered before 0.67.0, files written before (index files,
  archives), and the network;
- the network boundary (`p2p`, `net_score`, `wiki`, `forum`): signed logbook entries and content hashes are the German wire form of
  every server before 0.67.0. They cannot be renamed without breaking every signature and every hash, so the wire form stays German
  and is translated here on the way out (`wire_*`) and on the way in;
- the code check `german_stored_names`, which reports a German stored name used outside this module and the wire boundary.

Every German name maps to exactly one English name, and no two German names map to the same English name within one mapping
(checked by tests/test_names.py), so the translation is reversible where the wire needs the old form.
"""
from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Any

from .log_output import log

#: tables of the memory database (and of its long-term archive, which uses objekt and gespraech_roh)
TABLES: dict[str, str] = {
    "objekt": "object", "kante": "edge", "gespraech_roh": "conversation_raw", "objekt_fts": "object_fts",
    "werkzeug_register": "tool_register", "klasse_warteschlange": "class_queue", "zentrum": "centre",
    "inhalt_gruppe": "content_cluster", "inhalt_gruppe_name": "content_cluster_name", "suche_log": "search_log",
    "beitrag_aus": "post_out", "beitrag_ein": "post_in", "bild": "image",
    "logik_gewicht": "logic_weight", "logik_bewertung": "logic_rating", "logik_frage": "logic_question",
    "p2p_inhalt": "p2p_content", "p2p_halter": "p2p_holder", "p2p_bewertung": "p2p_rating", "p2p_gesehen": "p2p_seen",
    "netz_token": "net_token", "netz_widerruf": "net_revocation", "p2p_netz": "p2p_net", "p2p_grab": "p2p_tombstone",
    "netz_stand": "net_state", "netz_schalter": "net_switch", "netz_suche": "net_search",
    "relevanz_urteil": "relevance_judgment", "selbst_version": "self_version", "nutzung": "usage", "vektor": "vector",
    "seite_rev": "page_rev", "seite_eigen": "page_own", "seite_widerruf": "page_revocation",
    "vil_gewicht": "vil_weight", "vil_gewicht_netz": "vil_weight_net",
    "p2p_stand": "p2p_state",  # a table of 0.39 that no code reads any more; renamed, not dropped (nothing disappears silently)
}

#: tables of a network logbook (the separate database of the network service vi-p2p)
LOGBOOK_TABLES: dict[str, str] = {
    "eintrag": "entry", "inhalt": "content", "grab": "tombstone", "gabelung": "fork", "verstoss": "violation", "stand": "state",
    "beitritt": "joining", "identitaet": "identity",
}

#: columns per table (English table name → {German column: English column}). Columns whose name is already English are not listed.
COLUMNS: dict[str, dict[str, str]] = {
    "object": {"art": "kind", "zeit": "ts", "zuletzt": "last_at", "daten": "data", "wichtigkeit": "importance", "bestaetigt": "confirmed",
               "widerlegt": "refuted", "zugriffe": "accesses", "modus": "mode", "aenderungen": "changes", "gespraech": "conversation",
               "instanz": "instance", "sicht": "visibility",
               # the long-term archive's objekt table (archive.py)
               "eingelagert": "archived", "modus_vorher": "mode_before", "grund": "reason", "roh": "raw"},
    "tag": {"objekt_id": "object_id"},
    "edge": {"grund": "reason", "zeit": "ts"},
    "conversation_raw": {"roh": "raw", "laenge": "length", "eingelagert": "archived"},
    "vi_index": {"art": "kind", "beschreibung": "description", "erstellt": "created", "quelle": "source"},
    "tool_register": {"zeit": "ts", "instanz": "instance"},
    "class_queue": {"zeit": "ts"},
    "centre": {"summe": "sum"},
    "content_cluster": {"gruppe": "cluster"},
    "content_cluster_name": {"gruppe": "cluster"},
    "search_log": {"zeit": "ts", "instanz": "instance", "gespraech": "conversation", "anfrage": "query", "suchart": "search_kind",
                   "treffer": "hits", "geoeffnet": "opened"},
    "post_out": {"netz": "net", "art": "kind", "faden": "thread", "eltern": "parent", "instanz": "instance", "daten": "data", "zeit": "ts"},
    "post_in": {"netz": "net", "art": "kind", "faden": "thread", "eltern": "parent", "autor": "author", "netz_id": "net_id",
                "loesch_hash": "delete_hash", "empfangen": "received", "entschieden": "decided"},
    "image": {"breite": "width", "hoehe": "height", "zeit": "ts", "roh": "raw"},
    "logic_weight": {"regel": "rule", "ja": "yes", "nein": "no", "zeit": "ts"},
    "logic_rating": {"zeit": "ts", "programm_hash": "program_hash", "schluss": "conclusion", "richtig": "correct", "instanz": "instance"},
    "logic_question": {"zeit": "ts", "instanz": "instance", "frage": "question", "programm": "program", "programm_hash": "program_hash",
                       "zustand": "state", "antworten": "answers", "runden": "rounds"},
    "p2p_content": {"inhalt_sha": "content_sha"},
    "p2p_holder": {"inhalt_sha": "content_sha", "netz": "net", "netz_id": "net_id", "zeit": "ts"},
    "p2p_rating": {"inhalt_sha": "content_sha", "netz": "net", "gezeigt": "shown", "ja": "yes", "nein": "no", "bestaetigt": "confirmed",
                   "widerlegt": "refuted", "zeit": "ts"},
    "p2p_seen": {"herausgeber": "publisher", "anzahl": "count"},
    "p2p_state": {"zuletzt": "last_at"},
    "net_token": {"instanz": "instance", "zeit": "ts"},
    "net_revocation": {"instanz": "instance", "netz_id": "net_id", "zeit": "ts", "grund": "reason"},
    "p2p_net": {"netz_id": "net_id", "loesch_hash": "delete_hash"},
    "p2p_tombstone": {"netz_id": "net_id", "zeit": "ts"},
    "net_state": {"netz": "net", "zeit": "ts", "daten": "data"},
    "net_switch": {"netz": "net", "an": "enabled", "zeit": "ts", "wer": "who", "grund": "reason"},
    "net_search": {"zeit": "ts", "netz": "net", "art": "kind", "gefragt": "asked", "antworten": "answers", "nicht_erreichbar": "unreachable",
                   "treffer": "hits"},
    "net_peer_removed": {"time": "ts"},  # 0.66.1 named it time; one word for one thing: ts like every other table
    "relevance_judgment": {"suche": "search", "zeit": "ts", "suche_zeit": "search_ts", "anfrage": "query", "suchart": "search_kind",
                           "objekt_id": "object_id", "rang": "rank", "note": "grade", "grund": "reason"},
    "self_version": {"zeit": "ts", "wer": "who", "bereich": "area", "satz": "sentence", "grund": "reason", "belege": "evidence",
                     "vorschlag": "proposal"},
    "usage": {"zeit": "ts", "instanz": "instance", "werkzeug": "tool", "ausgang": "outcome", "treffer": "hits", "suchart": "search_kind",
              "leer_grund": "empty_reason"},
    "vector": {"modell": "model", "zeit": "ts", "roh": "raw", "verglichen": "compared"},
    "page_rev": {"netz": "net", "seite": "page", "eltern": "parents", "instanz": "instance", "daten": "data", "netz_id": "net_id",
                 "loesch_hash": "delete_hash", "empfangen": "received", "geprueft": "reviewed", "entschieden": "decided", "eigen": "own"},
    "page_own": {"netz": "net", "instanz": "instance", "schluessel": "key"},
    "page_revocation": {"netz": "net", "netz_id": "net_id", "zeit": "ts", "grund": "reason"},
    "vil_weight": {"wort": "word", "frageart": "question_kind", "ja": "yes", "nein": "no", "zeit": "ts"},
    "vil_weight_net": {"netz": "net", "ja": "yes", "nein": "no", "zeit": "ts"},
    # logbook database
    "entry": {"typ": "type", "netz_id": "net_id", "loesch_hash": "delete_hash", "zeit": "ts", "kopf": "header"},
    "content": {"daten": "data"},
    "tombstone": {"netz_id": "net_id", "zeit": "ts"},
    "fork": {"zeit": "ts"},
    "peer": {"adresse": "address", "quelle": "source", "zuletzt": "last_at", "fehler": "failures", "naechster": "next_at",
             "version_zeit": "version_ts", "fehlt_hier": "missing_here", "fehlt_dort": "missing_there"},
    "joining": {"ablauf": "expiry", "benutzt": "used"},
    "segment": {"von": "first_seq", "bis": "last_seq", "datei": "file"},
    "identity": {"zeit": "ts"},
}

#: indexes of the German schema → their English names. SQLite cannot rename an index, so the migration drops the old one and the code
#: creates it again under the English name (tag_tag keeps its name)
INDEXES: dict[str, str] = {
    "objekt_art_zeit": "object_kind_ts", "objekt_idx": "object_idx", "objekt_instanz": "object_instance", "objekt_fts_tsv": "object_fts_tsv",
    "beitrag_ein_netz_id": "post_in_net_id", "eintrag_netz": "entry_net", "eintrag_typ": "entry_type", "nutzung_zeit": "usage_ts",
    "p2p_halter_netz_id": "p2p_holder_net_id", "p2p_inhalt_oid": "p2p_content_oid", "seite_rev_netz_id": "page_rev_net_id",
    "seite_rev_seite": "page_rev_page", "suche_log_zeit": "search_log_ts", "vil_gewicht_hash": "vil_weight_hash",
}


def _tables(con: Any) -> set[str]:
    from . import db as dbmod
    if dbmod.backend(con) == "postgres":
        return {r[0] for r in con.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = current_schema()")}
    return {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}


def _columns(con: Any, table: str) -> set[str]:
    return {r[1] for r in con.execute(f"PRAGMA table_info({table})")}


def rename_schema(con: Any, tables: dict[str, str]) -> list[str]:
    """Rename the German tables of `tables` (and every listed column of each) in place. Idempotent: a table or column already English
    is left alone; a database with both the German and the English table (should not exist) is refused, never merged.
    Returns what was renamed, for the log. The caller commits."""
    done: list[str] = []
    present = _tables(con)
    for old, new in tables.items():
        if old == new:  # a table whose name is already English: only its columns are renamed
            continue
        if old in present and new in present:
            raise RuntimeError(f"both {old} and {new} exist — a half-migrated database; nothing renamed, check it by hand")
        if old in present:
            con.execute(f"ALTER TABLE {old} RENAME TO {new}")
            done.append(f"{old}→{new}")
            present = (present - {old}) | {new}
    for table in {new for new in tables.values()} | (set(COLUMNS) & present):
        if table not in present or table not in COLUMNS or table.endswith("_fts"):
            continue
        cols = _columns(con, table)
        for old, new in COLUMNS[table].items():
            if old in cols and new not in cols:
                con.execute(f"ALTER TABLE {table} RENAME COLUMN {old} TO {new}")
                done.append(f"{table}.{old}→{new}")
    if done:
        for ix in INDEXES:
            con.execute(f"DROP INDEX IF EXISTS {ix}")
    if done:
        log(f"migration 0.67.0: {len(done)} stored name(s) German → English ({', '.join(done[:8])}{' …' if len(done) > 8 else ''})")
    return done


# ---------------------------------------------------------------- values (step 2)

#: object kinds (object.kind, the archive's object.kind, the value of the hashtag art:)
KINDS: dict[str, str] = {
    "erfahrung": "experience", "antwort": "answer", "erkenntnis": "insight", "regel": "rule", "reflex": "reflex", "gespraech": "conversation",
    "suche": "search", "frage": "question", "selbst": "self", "schlaf": "sleep", "modell": "model", "skill": "skill", "bewertung": "rating",
    "bild": "image", "seite": "page", "vorschlag": "proposal", "maschine": "machine",
}
#: object modes (object.mode, the archive's mode_before, the value of the hashtag modus:)
MODES: dict[str, str] = {
    "aktiv": "active", "test": "test", "aus": "off", "defekt": "broken", "strittig": "disputed", "widerlegt": "refuted",
    "zurueckgezogen": "withdrawn", "archiviert": "archived", "aufgegangen": "merged", "quarantaene": "quarantine",
}
VISIBILITIES: dict[str, str] = {"privat": "private", "geteilt": "shared", "intern": "internal"}
INDEX_KINDS: dict[str, str] = {"projekt": "project", "spezial": "special", "global": "global"}
INDEX_SOURCES: dict[str, str] = {"automatisch": "automatic", "beschrieben": "described", "system": "system"}
#: usage.outcome of a tool call; usage.empty_reason of a search without hits
OUTCOMES: dict[str, str] = {"ok": "ok", "abgelehnt": "rejected", "fehler": "error"}
EMPTY_REASONS: dict[str, str] = {"unbekannt": "unknown", "verfehlt": "missed"}
#: how a search found its candidates (usage, search_log, relevance_judgment)
SEARCH_KINDS: dict[str, str] = {"volltext": "fulltext", "oder": "or", "und": "and"}
#: net_search.kind
NET_SEARCH_KINDS: dict[str, str] = {"suche": "search", "uebernahme": "take"}
#: post_in.status and page_rev.status (what the review decided about a post or page revision from the network)
REVIEW_STATES: dict[str, str] = {"frei": "released", "ausstehend": "pending", "verworfen": "discarded", "vergessen": "forgotten"}
#: self_version.area and the vi_self/vi_self_propose parameter area
SELF_AREAS: dict[str, str] = {"werte": "values", "ziele": "goals", "stil": "style", "grenzen": "limits"}

from .api_en import TOOL_ALIASES  # noqa: E402 — usage.tool: a German alias a client called is recorded under the English tool name

#: (table, column, mapping) of every stored enum value rewritten by step 2
VALUE_COLUMNS: tuple[tuple[str, str, dict[str, str]], ...] = (
    ("object", "kind", KINDS), ("object", "mode", MODES), ("object", "visibility", VISIBILITIES),
    ("vi_index", "kind", INDEX_KINDS), ("vi_index", "source", INDEX_SOURCES),
    ("usage", "outcome", OUTCOMES), ("usage", "empty_reason", EMPTY_REASONS), ("usage", "search_kind", SEARCH_KINDS), ("usage", "tool", TOOL_ALIASES),
    ("search_log", "search_kind", SEARCH_KINDS), ("relevance_judgment", "search_kind", SEARCH_KINDS),
    ("net_search", "kind", NET_SEARCH_KINDS), ("post_out", "kind", KINDS), ("post_in", "kind", KINDS), ("post_in", "status", REVIEW_STATES),
    ("page_rev", "status", REVIEW_STATES), ("self_version", "area", SELF_AREAS),
)
#: the archive's object table (archive.py)
ARCHIVE_VALUE_COLUMNS: tuple[tuple[str, str, dict[str, str]], ...] = (
    ("object", "kind", KINDS), ("object", "visibility", VISIBILITIES), ("object", "mode_before", MODES),
)
# ---------------------------------------------------------------- hashtags (step 3)

#: hashtag kinds (the part before the colon). Kinds that are English already (host:, tool:, skill:, os:, …) are not listed. Two pairs
#: join a kind that existed in both languages: fehler: and error:, muster: and pattern: (one name for one thing).
TAG_KINDS: dict[str, str] = {
    "art": "kind", "instanz": "instance", "thema": "topic", "art_wissen": "knowledge_kind", "quelle_art": "source_kind", "bereich": "area",
    "seite": "page", "ueberraschung": "surprise", "zustand": "state", "herkunft": "origin", "ort": "location", "kritikalitaet": "criticality",
    "doku": "docs", "lizenz": "license", "fehler": "error", "abschnitt": "section", "dienst": "service", "muster": "pattern", "netz": "net",
    "modus": "mode", "feld": "field", "feldart": "field_kind", "note": "grade", "ziel": "target", "konflikt": "conflict", "regel": "rule",
    "projekt": "project", "logik": "logic", "an": "to", "von": "from", "zeigt": "shows", "kollektiv": "collective", "regelart": "rule_kind",
    "dublette": "duplicate", "zeit": "time", "pruefer": "reviewer", "datum": "date", "modell": "model", "dauer": "duration",
    "metrik": "metric", "selbst": "self", "selbstbereich": "self_area", "zeitraum": "period", "hinweis": "hint", "hinweis_n": "hint_n",
    "gespraech": "conversation", "herausgeber": "publisher", "suche": "search", "erkenntnis": "insight", "datei": "file", "frage": "question",
    "antwort": "answer", "stunde": "hour", "inhalt": "content", "funktion": "function", "konstante": "constant", "bewertung": "rating",
    "vorschlag": "proposal", "maschine": "machine", "philosophie": "philosophy", "hinweisart": "hint_kind", "modul": "module",
    "geaendert_in": "changed_in", "ruft": "calls", "ruft_gesperrt": "calls_locked", "schreibt": "writes",
    "schreibt_ungesperrt": "writes_unlocked", "wirft": "raises", "koerper": "body", "schluessel": "key", "wert": "value",
    "importiert": "imports", "importiert_spaet": "imports_late", "sprache": "language", "standort": "site", "kunde": "customer",
    "nutzer": "user", "ausgang": "outcome", "zustaendig": "responsible", "pfad": "path", "bild": "image", "sicht": "visibility",
    "direktive": "directive", "reflexart": "reflex_kind", "selbstbild": "self_image",
    # features of the router model (learning.py): the age of a hint when shown, and a feature of 0.2x no longer computed
    "alter": "age", "naehe": "proximity",
}
#: spellings of the same German kind that are not the canonical one (read, never written)
TAG_KIND_ALIASES: dict[str, str] = {"art-wissen": "knowledge_kind"}
#: step 3b: the states of a conversation and of a question (hashtag state:, data.zustand of those objects)
STATES: dict[str, str] = {"offen": "open", "beendet": "ended", "unterbrochen": "interrupted", "abgelaufen": "expired", "fertig": "done",
                          "beantwortet": "answered", "fehler": "error", "zugestellt": "delivered", "geloescht": "deleted"}
ORIGINS: dict[str, str] = {"log-ueberwachung": "log-watch", "skills-ordner": "skills-folder", "schlaf-llm": "sleep-llm", "schlaf": "sleep",
                           "gespraech": "conversation", "uebernahme": "take"}
OK_VALUES: dict[str, str] = {"ja": "yes", "nein": "no", "unbekannt": "unknown"}
SURPRISES: dict[str, str] = {"erholt": "recovered", "keine": "none", "chronisch": "chronic", "unbekannt": "unknown", "neu": "new",
                             "wiederholt": "repeated"}
KNOWLEDGE_KINDS: dict[str, str] = {"firmendoku": "company-docs", "doku-extern": "external-docs", "handbuch": "manual", "ueberblick": "overview",
                                   "loesung": "solution"}
SOURCE_KINDS: dict[str, str] = {"cs-befund": "cs-finding", "cs-konsole": "cs-console"}
GRADES: dict[str, str] = {"gut": "good", "mittel": "medium", "schlecht": "bad"}
REVIEWERS: dict[str, str] = {"ausstehend": "pending", "ausfall": "outage"}
#: values of hashtags the system sets, by English kind
TAG_VALUES: dict[str, dict[str, str]] = {
    "kind": KINDS, "mode": MODES, "state": STATES, "origin": ORIGINS, "ok": OK_VALUES, "surprise": SURPRISES,
    "knowledge_kind": KNOWLEDGE_KINDS, "source_kind": SOURCE_KINDS, "grade": GRADES, "scorer": {"modell": "model", "mensch": "human"},
    "conflict": {"offen": "open"}, "fusion": {"vorschlag": "proposal"}, "duplicate": {"moeglich": "possible"}, "reviewer": REVIEWERS,
    "rule_kind": {"wiederholter-fehler": "repeated-error"}, "collective": {"ja": "yes", "nein": "no"}, "self_area": SELF_AREAS,
    "self": {"kern": "core"}, "field_kind": {"quellfeld": "source-field"}, "to": {"alle": "all", "netz": "net"},
    "topic": {"vorgabe": "requirement", "offen": "open"},  # the two topics the rules of every session name
    "hint_kind": KINDS, "age": {"neu": "new"},  # router features
}
#: data values that mirror a hashtag value: (object kinds, data path, mapping). Rewritten with the tags in step 3b.
DATA_VALUES: tuple[tuple[tuple[str, ...], tuple[str, ...], dict[str, str]], ...] = (
    (("conversation", "question"), ("zustand",), STATES), (("question",), ("an",), {"alle": "all", "netz": "net"}),
    (("experience",), ("ueberraschung", "stufe"), SURPRISES), (("rating",), ("scorer",), {"modell": "model", "mensch": "human"}),
    (("rating",), ("sicherheit",), {"niedrig": "low", "mittel": "medium", "hoch": "high"}),
)
#: the German kind of each English hashtag kind whose value step 2 rewrote (for the migration: the tags still carry the German kind then)
_TAG_VALUES_GERMAN_KIND = {"art": "kind", "modus": "mode"}

_REVERSE: dict[int, dict[str, str]] = {}


def english(mapping: dict[str, str], value):
    """A stored value in its English form: a German name is translated, an English or unknown value passes through unchanged."""
    return mapping.get(value, value) if isinstance(value, str) else value


def wire(mapping: dict[str, str], value):
    """The German form of a value for the network (wire form of 0.66, signed by every server before 0.67.0); unknown values pass through."""
    rev = _REVERSE.get(id(mapping))
    if rev is None:
        rev = _REVERSE[id(mapping)] = {v: k for k, v in mapping.items()}
    return rev.get(value, value) if isinstance(value, str) else value


def id_prefix(kind: str) -> str:
    """The prefix of a new object id: the English kind. Since 0.87.0 (part C, the user's decision of 26.12.2026, insight:42214726,
    replacing "only new ids English" of 15.11.2026) existing ids with a German prefix are renamed too (migrate_ids, table id_alias);
    lookups by prefix still accept both (ids, id_has_kind, memory.load_keyed), because an old id is cited in commits, docs and texts."""
    return english(KINDS, kind)


def new_id(kind: str, key: str) -> str:
    """The id a new object with a known key gets (gespraech:<serial> → conversation:<serial> from 0.67.0 on)."""
    return f"{id_prefix(kind)}:{key}"


def ids(kind: str, key: str) -> tuple[str, str]:
    """Both ids an object with this kind and key may have: the English one (0.67.0 and later) and the German one (before)."""
    en = english(KINDS, kind)
    return f"{en}:{key}", f"{wire(KINDS, en)}:{key}"


def id_has_kind(oid: str, kind: str) -> bool:
    """Whether an id belongs to this kind, whatever language its prefix has."""
    en = english(KINDS, kind)
    return isinstance(oid, str) and (oid.startswith(f"{en}:") or oid.startswith(f"{wire(KINDS, en)}:"))


def id_prefixes(*kinds: str) -> tuple[str, ...]:
    """Every id prefix of these kinds in both languages, for str.startswith (("insight:", "erkenntnis:", …))."""
    return tuple(p for k in kinds for p in dict.fromkeys(f"{x.split(':', 1)[0]}:" for x in ids(k, "")))


def id_key(oid: str) -> str:
    """The part of an id after its kind prefix."""
    return oid.split(":", 1)[1] if isinstance(oid, str) and ":" in oid else oid


def canonical_target(to: str) -> str:
    """The addressee of a question (vi_ask to, data.an, hashtag to:) in its English form: alle → all, netz → net, netz:<n> → net:<n>."""
    if not isinstance(to, str):
        return to
    if to == "alle":
        return "all"
    if to == "netz":
        return "net"
    return "net:" + to[5:] if to.startswith("netz:") else to


def canonical_tag(tag: str) -> str:
    """A hashtag as stored since 0.67.0 — for tool input, search filters and imports that still carry the German form."""
    if not isinstance(tag, str) or ":" not in tag:
        return tag
    k, v = tag.split(":", 1)
    k = TAG_KINDS.get(k) or TAG_KIND_ALIASES.get(k) or k
    if k == "to":
        return f"to:{canonical_target(v)}"
    m = TAG_VALUES.get(k)
    if m and not v.endswith("*"):
        v = english(m, v)
    return f"{k}:{v}"


def wire_kind(prefix: str) -> str:
    """A hashtag kind or prefix ("topic" or "topic:") in the wire form of 0.66."""
    colon = prefix.endswith(":")
    k = prefix[:-1] if colon else prefix
    return wire(TAG_KINDS, k) + (":" if colon else "")


_FILTER_TAG = re.compile(r"(?<![\w:])([a-z][a-z0-9_-]{0,30}:[^\s()]+)")


def canonical_filter(text: str) -> str:
    """Every hashtag condition of a search filter in its English form (free text is left alone)."""
    return _FILTER_TAG.sub(lambda m: canonical_tag(m.group(1)), text) if isinstance(text, str) else text


def wire_tag(tag: str) -> str:
    """A hashtag in the wire form of 0.66 (for the network and the content hash)."""
    if not isinstance(tag, str) or ":" not in tag:
        return tag
    k, v = tag.split(":", 1)
    m = TAG_VALUES.get(k)
    if m:
        v = wire(m, v)
    return f"{wire(TAG_KINDS, k)}:{v}"


def _value_pending(con: Any, columns) -> bool:
    present = _tables(con)
    for table, col, m in columns:
        if table not in present or col not in _columns(con, table):
            continue
        old = [k for k, v in m.items() if k != v]
        if con.execute(f"SELECT 1 FROM {table} WHERE {col} IN ({','.join('?' * len(old))}) LIMIT 1", old).fetchone():
            return True
    # 0.68.2: only the memory's object table has data — the archive's object table has none, and asking it raised "no such column: data"
    # at the first archive access after every server start (17.11.2026, the first superseded page of a re-import stayed active)
    # 0.76.0: pending exactly when _self_areas would change a row. Before, a case-insensitive LIKE on the whole data of a self object
    # ("werte", "stil", "ziele", "grenzen" anywhere) fired on words the migrator never renames — e.g. in a nested earlier version or
    # a text — so migrate_db ran at every start, changed nothing and logged "backup copy … (kept from an earlier start)" (seen on a
    # working copy, 01.12.2026); and a proposal's German area (data.bereich) alone never made it pending.
    if "object" in present and "data" in _columns(con, "object") and next(_self_area_changes(con), None) is not None:
        return True
    if "tag" in present:
        for gk, ek in _TAG_VALUES_GERMAN_KIND.items():
            old = [f"{gk}:{o}" for o, n in TAG_VALUES[ek].items() if o != n]
            if con.execute(f"SELECT 1 FROM tag WHERE tag IN ({','.join('?' * len(old))}) LIMIT 1", old).fetchone():
                return True
    return False


def _self_area_changes(con: Any):
    """(id, new data) of every self object or self proposal whose stored area names are German: data.soll.<area> as a key, data.bereich
    as a value. The one definition both the pending check and the migration use (0.76.0)."""
    import json
    for oid, raw in con.execute("SELECT id, data FROM object WHERE kind IN ('self', 'selbst', 'proposal', 'vorschlag')").fetchall():
        try:
            d = json.loads(raw or "{}")
        except ValueError:
            continue
        if not isinstance(d, dict):
            continue
        changed = False
        soll = d.get("soll")
        if isinstance(soll, dict) and any(k in SELF_AREAS and SELF_AREAS[k] != k for k in soll):
            new: dict = {}
            for k, v in soll.items():
                k2 = SELF_AREAS.get(k, k)
                new[k2] = (new.get(k2) or []) + (v if isinstance(v, list) else [v]) if k2 in new else v
            d["soll"], changed = new, True
        if isinstance(d.get("bereich"), str) and d["bereich"] in SELF_AREAS and SELF_AREAS[d["bereich"]] != d["bereich"]:
            d["bereich"], changed = SELF_AREAS[d["bereich"]], True
        if changed:
            yield oid, d


def _self_areas(con: Any) -> int:
    """The areas of the self model are also keys in its data (data.soll.<area>) and a value in a self proposal (data.bereich)."""
    import json
    n = 0
    for oid, d in list(_self_area_changes(con)):
        con.execute("UPDATE object SET data = ? WHERE id = ?", (json.dumps(d, ensure_ascii=False), oid))
        n += 1
    return n


def _german_value_tags() -> list[str]:
    """Every hashtag with an English kind and a German system value (state:offen, ok:ja, …) — what step 3b rewrites."""
    return [f"{k}:{o}" for k, m in TAG_VALUES.items() for o, n in m.items() if o != n]


def _german_tag_kinds() -> list[str]:
    return [k for k in {**TAG_KINDS, **TAG_KIND_ALIASES} if (TAG_KINDS.get(k) or TAG_KIND_ALIASES.get(k)) != k]


def _tags_in_data(d: dict) -> bool:
    """Step 3: the hashtags an object keeps in its data (triggers of skills, questions and experiences, a search's filter, the kinds of
    derived_triggers) in their English form. data.fremd_hashtags is the wire form as imported and stays. True if something changed."""
    changed = False

    def tags(lst):
        nonlocal changed
        if not isinstance(lst, list):
            return lst
        new = [canonical_tag(t) for t in lst]
        changed |= new != lst
        return new
    for holder in (d, d.get("problem"), d.get("vorher")):
        if isinstance(holder, dict) and "reize" in holder:
            holder["reize"] = tags(holder["reize"])
    if isinstance(d.get("filter"), str):
        f = canonical_filter(d["filter"])
        changed |= f != d["filter"]
        d["filter"] = f
    dt = d.get("derived_triggers")
    if isinstance(dt, dict) and any(k in TAG_KINDS for k in dt):
        d["derived_triggers"] = {TAG_KINDS.get(k, k): v for k, v in dt.items()}
        changed = True
    return changed


def migrate_tags(con: Any) -> dict[str, int]:
    """Step 3: hashtags with a German kind get the English one (thema: → topic:, fehler: → error:, …), and so do the hashtags kept in
    object data, in content centres and in index tags. Portable, idempotent."""
    import json
    present = _tables(con)
    counts: dict[str, int] = {}
    if "tag" in present:
        kinds, values = _german_tag_kinds(), _german_value_tags()
        rows = con.execute(f"SELECT DISTINCT tag FROM tag WHERE substr(tag, 1, instr(tag, ':') - 1) IN ({','.join('?' * len(kinds))}) "
                           f"OR tag IN ({','.join('?' * len(values))})", kinds + values).fetchall()
        n = 0
        # 0.1.x kept its search cache as frage:<hash>; since 0.2.0 that is cache:<hash> (before, memory._migrate did it on every start)
        legacy = con.execute("SELECT COUNT(*) FROM tag WHERE tag LIKE 'frage:%'").fetchone()[0]
        if legacy:
            con.execute("INSERT OR IGNORE INTO tag (object_id, tag) SELECT object_id, 'cache:' || substr(tag, 7) FROM tag WHERE tag LIKE 'frage:%'")
            con.execute("DELETE FROM tag WHERE tag LIKE 'frage:%'")
            counts["cache hashtags of 0.1"] = legacy
            rows = [r for r in rows if not r[0].startswith("frage:")]
        for (old,) in rows:
            new = canonical_tag(old)
            if new != old:
                con.execute("INSERT OR IGNORE INTO tag (object_id, tag) SELECT object_id, ? FROM tag WHERE tag = ?", (new, old))
                n += con.execute("DELETE FROM tag WHERE tag = ?", (old,)).rowcount
        if n:
            counts["tag kinds"] = n
    if "object" in present:
        n = 0
        for oid, raw in con.execute("SELECT id, data FROM object WHERE data LIKE '%reize%' OR data LIKE '%filter%' OR data LIKE '%derived_triggers%'").fetchall():
            try:
                d = json.loads(raw or "{}")
            except ValueError:
                continue
            if _tags_in_data(d):
                con.execute("UPDATE object SET data = ? WHERE id = ?", (json.dumps(d, ensure_ascii=False), oid))
                n += 1
        if n:
            counts["hashtags in data"] = n
    if "object" in present:
        n = 0
        for oid, raw in con.execute("SELECT id, data FROM object WHERE kind IN ('model', 'modell') AND data LIKE '%gewichte%'").fetchall():
            try:
                d = json.loads(raw or "{}")
            except ValueError:
                continue
            if _model_features(d):
                con.execute("UPDATE object SET data = ? WHERE id = ?", (json.dumps(d, ensure_ascii=False), oid))
                n += 1
        if n:
            counts["model features"] = n
    if "object" in present:  # step 3b: data values that mirror a hashtag value (a question's zustand, an experience's surprise, …)
        n = 0
        for kinds, path, m in DATA_VALUES:
            all_kinds = list(kinds) + [wire(KINDS, k) for k in kinds]
            rows = con.execute(f"SELECT id, data FROM object WHERE kind IN ({','.join('?' * len(all_kinds))}) AND data LIKE ?",
                               (*all_kinds, f'%"{path[-1]}"%')).fetchall()
            for oid, raw in rows:
                try:
                    d = json.loads(raw or "{}")
                except ValueError:
                    continue
                holder = d
                for key in path[:-1]:
                    holder = holder.get(key) if isinstance(holder, dict) else None
                v = holder.get(path[-1]) if isinstance(holder, dict) else None
                new = (canonical_target(v) if path == ("an",) else m.get(v, v)) if isinstance(v, str) else v
                if new != v:
                    holder[path[-1]] = new
                    con.execute("UPDATE object SET data = ? WHERE id = ?", (json.dumps(d, ensure_ascii=False), oid))
                    n += 1
        if n:
            counts["values in data"] = n
    if "centre" in present:
        n = 0
        for (old,) in con.execute("SELECT tag FROM centre").fetchall():
            new = canonical_tag(old)
            if new != old:
                if con.execute("SELECT 1 FROM centre WHERE tag = ?", (new,)).fetchone():
                    con.execute("DELETE FROM centre WHERE tag = ?", (old,))  # the English centre exists: the content model rebuilds it
                else:
                    con.execute("UPDATE centre SET tag = ? WHERE tag = ?", (new, old))
                n += 1
        if n:
            counts["centre tags"] = n
    if "vi_index" in present:
        n = 0
        for name, raw in con.execute("SELECT name, tags FROM vi_index").fetchall():
            try:
                lst = json.loads(raw or "[]")
            except ValueError:
                continue
            new = [canonical_tag(t) for t in lst] if isinstance(lst, list) else lst
            if new != lst:
                con.execute("UPDATE vi_index SET tags = ? WHERE name = ?", (json.dumps(new, ensure_ascii=False), name))
                n += 1
        if n:
            counts["index tags"] = n
    return counts


def _model_features(d: dict) -> bool:
    """A learned model keeps its weights by feature name, and the features are hashtags (hint:<id>, hour:HH, topic:x, …): the router's
    weights and its LLM layer's deltas get the English names with the tags, so the model fits the features it sees from the first
    start on — no silent gap until it is trained again. True if something changed."""
    changed = False
    for holder, key in ((d, "gewichte"), (d.get("llm_schicht") or {}, "deltas")):
        w = holder.get(key) if isinstance(holder, dict) else None
        if isinstance(w, dict) and w:
            new = {canonical_tag(k): v for k, v in w.items()}
            if list(new) != list(w):
                holder[key], changed = new, True
    return changed


def _tags_pending(con: Any) -> bool:
    present = _tables(con)
    if "tag" not in present:
        return False
    kinds, values = _german_tag_kinds(), _german_value_tags()
    return bool(con.execute(f"SELECT 1 FROM tag WHERE substr(tag, 1, instr(tag, ':') - 1) IN ({','.join('?' * len(kinds))}) LIMIT 1", kinds).fetchone()
                or con.execute(f"SELECT 1 FROM tag WHERE tag IN ({','.join('?' * len(values))}) LIMIT 1", values).fetchone())


def migrate_values(con: Any, columns) -> dict[str, int]:
    """Step 2: rewrite every stored enum value of `columns` and the enum values of the hashtags art: and modus:. Portable UPDATEs,
    idempotent. Returns the rewritten rows per class."""
    present = _tables(con)
    counts: dict[str, int] = {}
    for table, col, m in columns:
        if table not in present or col not in _columns(con, table):
            continue
        n = 0
        for old, new in m.items():
            if old != new:
                n += con.execute(f"UPDATE {table} SET {col} = ? WHERE {col} = ?", (new, old)).rowcount
        if n:
            counts[f"{table}.{col}"] = n
    if "object" in present and "data" in _columns(con, "object"):
        n = _self_areas(con)
        if n:
            counts["self areas"] = n
    if "tag" in present:
        n = 0
        for gk, ek in _TAG_VALUES_GERMAN_KIND.items():
            for old, new in TAG_VALUES[ek].items():
                if old == new:
                    continue
                o, w = f"{gk}:{old}", f"{gk}:{new}"
                con.execute("INSERT OR IGNORE INTO tag (object_id, tag) SELECT object_id, ? FROM tag WHERE tag = ?", (w, o))
                n += con.execute("DELETE FROM tag WHERE tag = ?", (o,)).rowcount
        if n:
            counts["tag values"] = n
    return counts


# ---------------------------------------------------------------- data keys (step 4a)

#: keys inside object.data of the memory's own objects (knowledge, experience, conversation, question, skill, rating, self, page, import)
#: and of the change history (object.changes). One English name for each; the wire form keeps its German keys (checks.py).
DATA_KEYS: dict[str, str] = {
    "quelle": "source", "inhalt": "content", "fehler": "error", "grund": "reason", "dauer_ms": "duration_ms", "reize": "triggers",
    "vorher": "before", "gefunden": "found", "suchen": "searches", "aus_gedaechtnis": "from_memory", "ueberraschung": "surprise",
    "stufe": "level", "gezeigt": "shown", "kandidaten": "candidates", "zustand": "state", "warnung": "warning", "aufrufe": "calls",
    "ohne_ergebnis": "without_result", "werkzeuge": "tools", "gesichert": "saved", "signale": "signals", "angebot": "offer",
    "ausgang": "outcome", "zeit": "ts", "haltewahrscheinlichkeit": "hold_probability", "zurueckgehalten": "held_back",
    "nuetzlich": "useful", "ja": "yes", "nein": "no", "erwartet": "expected", "verfahren": "method", "zuletzt_gezeigt": "last_shown",
    "idx_vorrang": "idx_priority", "idx_vorrang_aus": "idx_priority_off", "ohne_nachher": "without_after", "ohne_vorher": "without_before",
    "auszug": "excerpt", "herkunft": "origin", "familie": "family", "familie_quelle": "family_source", "belege": "evidence",
    "belege_n": "evidence_n", "urteil": "verdict", "rueckmeldung": "feedback", "ziel": "target", "begruendung": "justification",
    "sicherheit": "certainty", "wer": "who", "was": "what", "instanz": "instance", "instanzen": "instances", "versionen": "versions",
    "versionen_gekuerzt": "versions_trimmed", "loesung": "solution", "schritte": "steps", "widerlegt_von": "refuted_by",
    "bestaetigt_von": "confirmed_by", "widerlegungen": "refutations", "bestaetigungen": "confirmations",
    "bestaetigt_ohne_aenderung": "confirmed_unchanged", "geschrieben_von": "written_by", "bereich": "area", "reize_vorher": "triggers_before",
    "vorher_text": "text_before", "von": "from", "an": "to", "zugestellt_an": "delivered_to", "antworten": "answers", "gemeldet": "reported",
    "satz": "sentence", "soll": "desired", "ist": "actual", "erzaehlung": "narrative", "begriff": "term", "regionen": "regions",
    "bild": "image", "breite": "width", "hoehe": "height", "pruefung": "review", "regeln": "rules", "pruefer": "reviewer",
    "verdacht": "suspicion", "aenderungen_gekuerzt": "changes_trimmed", "gekuerzt": "trimmed", "gekuerzt_zeichen": "trimmed_chars",
    "fremd_text": "foreign_text", "fremd_hashtags": "foreign_hashtags", "herausgeber": "publisher", "netz_id": "net_id", "netz": "net",
    "beitrag": "post", "faden": "thread", "richtung": "direction", "autor": "author", "art": "kind", "seite": "page", "geloescht": "deleted",
    "logik": "logic", "philosophie": "philosophy", "philosophie_bindung": "philosophy_binding", "vorschlag": "proposal", "aktion": "action",
    "wert": "value", "regelsatz": "rule_set", "beschreibung": "description", "laeufe": "runs", "letzter_fehler": "last_error",
    "aufgegangen_in": "merged_into", "fusion_aus": "merged_from", "genutzt": "used", "treffer": "hits", "an_gespraech": "to_conversation",
    "von_gespraech": "from_conversation", "uebersetzung": "translation", "vertrag": "contract", "aussagen": "statements",
    "fehler_hinweise": "error_hints", "fehler_haltewahrscheinlichkeit": "error_hold_probability", "fehler_zurueckgehalten": "error_held_back",
    "vorrang_aus": "priority_off", "ergebnis": "result", "frage": "question", "titel": "title", "notiz": "note", "konflikte": "conflicts",
    "merkmale": "features", "modell": "model", "gespraech": "conversation", "klasse": "class", "zweite": "second", "fragen": "questions", "sicher": "certain",
    "neu": "new", "erfahrungen": "experiences", "objekt": "object", "maske": "mask", "quote": "ratio", "koepfe": "heads", "seit": "since", "regel": "rule", "autoren": "authors", "revisionen": "revisions",
}
#: subtrees whose keys are data, not names: recorded tool arguments, tool names, object ids, feature names, A/B variants, the user's
#: signals (kept in the form the session writes them), and content in a format of its own whose hash is checked — an installed
#: philosophy package (its package_hash covers these keys) and its stored round-trip translation
OPAQUE_DATA = frozenset({"args", "werkzeuge", "tools", "angebot", "offer", "gewichte", "deltas", "varianten", "signale", "signals",
                         "philosophie", "philosophy", "uebersetzung", "translation"})


def data_keys(d, _depth: int = 0):
    """object.data with the English keys of DATA_KEYS (recursively, opaque subtrees untouched). Renames IN PLACE and returns the same
    value: every dict and list keeps its identity, so a caller holding `d = o.data` (or a nested part) across memory.save still writes
    into the object."""
    if _depth > 12:
        return d
    if isinstance(d, dict):
        if any(isinstance(k, str) and k in DATA_KEYS for k in d) or any(isinstance(v, (dict, list)) for v in d.values()):
            items = list(d.items())
            d.clear()
            for k, v in items:
                k2 = DATA_KEYS.get(k, k) if isinstance(k, str) else k
                d[k2] = v if (k in OPAQUE_DATA or k2 in OPAQUE_DATA) else data_keys(v, _depth + 1)
        return d
    if isinstance(d, list):
        for i, x in enumerate(d):
            if isinstance(x, (dict, list)):
                d[i] = data_keys(x, _depth + 1)
        return d
    return d


#: object kinds whose data step 4a rewrites (memory.save passes their data through data_keys, so stored data has one form). Not yet:
#: sleep and model — their data are the reports of sleep_cycle, learning, weight_writer, scorer and classify, which those modules read
#: both fresh (as built) and stored; their keys change at the source together with every reader (step 4b). Since 0.87.0 step 4b is
#: INTERNAL STORAGE ONLY: a client sees these reports in English through report_keys (vi_sleep, vi_object); the stored form and the
#: code that writes and reads it stay German until step 4b runs as its own release with a migration.
REPORT_KINDS = ("sleep", "model", "self")
DOMAIN_KINDS = tuple(k for k in KINDS.values() if k not in REPORT_KINDS)
HISTORY_KEYS = {"zeit": "ts", "wer": "who", "was": "what", "grund": "reason"}

# ---------------------------------------------------------------- result keys (0.87.0)

#: keys of the results the tools build for every call (nothing stored): vi_before, vi_after, vi_prompt_context, vi_net_status,
#: vi_net_preview, vi_code_sync. Seen 26.12.2026: a vi_after result still read {"erfahrung", "hinweise", "vorher_gefunden", …}.
#: One thing, one name: `before` is the record stored in an experience as data.before (DATA_KEYS vorher → before); `adopted` is
#: the implicit feedback vi_stats calls "adopted". tests/test_english_results.py drives every tool and fails on a German key.
RESULT_KEYS: dict[str, str] = {
    # vi_before / vi_after / vi_prompt_context (intuition)
    "vorher_id": "before_id", "antwort": "answer", "antwort_alter_s": "answer_age_s", "antwort_ttl_s": "answer_ttl_s",
    "hinweise": "hints", "zugriff": "before", "erfahrung": "experience", "vorher_gefunden": "before_found",
    "verstaerkt": "reinforced", "bewertet": "rated", "genutzt": "adopted", "woerter": "words",
    # vi_net_status / vi_net_preview (p2p)
    "netze": "networks", "an": "on", "schalter": "switch", "stand": "state", "quarantaene": "quarantine",
    "grabsteine": "tombstones", "herausgeber": "publisher", "netz": "net", "art": "kind", "anzahl": "count",
    "zurueckgehalten": "held_back", "beispiele": "examples",
    # vi_code_sync (code_import)
    "dateien": "files", "stuecke": "chunks", "mit_fakten": "with_facts", "fakten_objekte": "fact_objects", "neu": "new",
    "aktualisiert": "updated", "archiviert": "archived", "geheimnisse_ersetzt": "secrets_replaced", "fakten_neu": "facts_new",
    "fakten_aktualisiert": "facts_updated",
}
#: clients that parse results and announced themselves with version "1" before 0.87.0 — an older hook (also the served plugin's,
#: Codex's and Hermes'), clingo-object and the code import. They still get the German keys next to the English ones, so a client
#: on another machine does not lose its hints after a server update. Every one of them announces version "2" since 0.87.0.
LEGACY_RESULT_CLIENTS = ("claude-code-hook", "codex-hook", "hermes-hook", "clingo-object", "vi-mcp-code-import")
#: 0.87.0: clients named by prefix — CentralStation's connector announces "centralstation-<instance>" (version 1) and reads
#: zugriff, hinweise and vorher_id from vi_before (its connectors/vi_mcp.py and log_watch/vi_bruecke.py, 22.12.2026); it lives in
#: another repository and must read the English keys and announce version 2 before LEGACY_RESULT_UNTIL
LEGACY_RESULT_CLIENT_PREFIXES = ("centralstation-",)
#: the release in which the German result keys go away (servers stop sending them; readers stop falling back to them)
LEGACY_RESULT_UNTIL = "0.89.0"
_RESULT_GERMAN = {en: de for de, en in RESULT_KEYS.items()}


def legacy_result_client(client: str | None) -> bool:
    """Is this session's client (session.client: "<name> <version>") one that parses the German result keys? Pure."""
    name, _, version = (client or "").partition(" ")
    known = name in LEGACY_RESULT_CLIENTS or name.startswith(LEGACY_RESULT_CLIENT_PREFIXES)
    return known and version.strip() in ("", "1")


def with_legacy_keys(result: dict) -> dict:
    """The result with the German top-level keys added next to the English ones (for a legacy client). Pure; a new dict."""
    return {**result, **{_RESULT_GERMAN[k]: v for k, v in result.items() if k in _RESULT_GERMAN}}


def result_get(d: dict, key: str, default=None):
    """Read an English result key, falling back to its German name (a server before 0.87.0). The fallback goes away in
    LEGACY_RESULT_UNTIL."""
    if key in d:
        return d[key]
    return d.get(_RESULT_GERMAN.get(key, key), default)


# ---------------------------------------------------------------- report keys for display (0.87.0, part B-display)

#: the sleep steps (sleep_cycle.step) — the top-level keys of a sleep report
SLEEP_STEPS: dict[str, str] = {
    "4_abstraktion": "4_abstraction", "4b_reflexion": "4b_reflection", "5_lager": "5_storage", "5b_pruefer": "5b_reviewer",
    "6_selbst_ist": "6_self_actual", "7_vektoren": "7_vectors", "7b_naehe": "7b_proximity", "7c_inhalt": "7c_content",
    "7d2_nutzung": "7d2_usage", "7d_hinweise": "7d_hints", "8_lernen": "8_learning", "8b_gewichte_pruefen": "8b_check_weights",
    "8c_llm_gewichte": "8c_llm_weights", "8d_index_modelle": "8d_index_models", "8e_index_vergleich": "8e_index_comparison",
    "8f_klassifizieren": "8f_classify", "8g_wortgewichte": "8g_word_weights", "8h_relevanz": "8h_relevance",
    "8i_trainingspaare": "8i_training_pairs", "8o_philosophie_uebersetzung": "8o_philosophy_translation", "9_pruefung": "9_review",
}
#: keys inside the stored reports of sleep, model and self (REPORT_KINDS). Step 4b (renaming them in storage, in every writer and
#: reader, with a migration) is still open — it is internal storage only. Until then a client sees them in English: vi_sleep and
#: vi_object pass a report through report_keys. Every German word a report can carry, collected from the code (an AST scan of every
#: dict key, 26.12.2026) and from a real sleep; tests/test_english_results.py fails on one that is missing.
REPORT_KEYS: dict[str, str] = {
    **SLEEP_STEPS,
    "abdeckung": "coverage", "abdeckung_pct": "coverage_pct", "abgelaufen": "expired", "abgelehnt": "rejected", "abgeschnitten": "cut",
    "abschnitt": "section", "achsenabschnitt": "intercept", "aelteste_konflikte": "oldest_conflicts", "aendernd": "changing",
    "aenderungen": "changes", "aenderungen_gekuerzt": "changes_trimmed", "aktualisiert": "updated", "aktualitaet": "recency",
    "angenommen": "accepted", "angestossen": "triggered", "anleitung": "guide", "antworten": "answers", "archiviert": "archived",
    "art_wissen": "knowledge_kind", "aufgegangen": "merged", "aufraeumen": "cleanup", "ausfuehrung_hash": "execution_hash",
    "ausgelassen": "left_out", "ausgeschlossen": "excluded", "ausloeser": "trigger", "auto_freigegeben": "auto_released",
    "automatisch": "automatic", "automatisch_freigegeben": "released_automatically", "beantwortet": "answered", "beendet": "ended",
    "befehle": "commands", "befunde": "findings", "beitraege": "posts", "beitritt": "joining", "bekannt": "known",
    "bekannte_hosts": "known_hosts", "belegt": "evidenced", "benutzt": "used", "beobachtungen": "observations",
    "beobachtungen_training": "observations_training", "berechnet": "computed", "bericht": "report", "beschaedigt": "damaged",
    "beschrieben": "described", "bestaetigt": "confirmed", "bestaetigt_widerlegt": "confirmed_refuted", "beurteilt": "judged",
    "bewaehrt": "proven", "bewerter": "raters", "bewertet": "rated", "bewertung": "rating", "bewertungen": "ratings",
    "bewertungen_empfangen": "ratings_received", "beziehungen": "relations", "chronisch": "chronic", "daten": "data", "dauer": "duration",
    "dedupliziert": "deduplicated", "dubletten_moeglich": "possible_duplicates", "eigen": "own", "eigene": "own_entries",
    "eingeladen": "invited", "eingelagert": "archived", "einrichten": "setup", "eintraege": "entries", "empfangen": "received",
    "entfernen": "remove", "enthaelt_anweisung": "contains_instruction", "entschieden": "decided", "episoden": "episodes",
    "erfahrung": "experience", "erfahrungen": "experiences", "erfuellt": "met", "erhalten": "kept", "erledigt": "done",
    "erneuert": "renewed", "erzeugung": "generation", "eval_fragen": "eval_questions", "explorationen": "explorations",
    "fakten": "facts", "fehlgeschlagen": "failed", "fragen_freigegeben": "questions_released", "fremd_freigegeben": "foreign_released",
    "funktionen": "functions", "gabelung": "fork", "gabelungen": "forks", "geaendert": "changed", "geaendert_in": "changed_in",
    "geaenderte_seiten": "changed_pages", "geeicht": "calibrated", "gefragt": "asked", "gegen": "against", "geheimnis": "secret",
    "gekappt": "capped", "gekoppelt": "paired", "gelernt": "learned", "gemeldet": "reported", "gemessen": "measured",
    "genauigkeit": "accuracy", "genauigkeit_sicher": "accuracy_certain", "geoeffnet": "opened", "geprueft": "checked",
    "gesamt": "total", "geschichte": "history", "gesendet": "sent", "gesendet_stapel": "batches_sent", "gespeichert": "stored",
    "gesperrt": "locked", "gespraeche": "conversations", "gespraeche_mit_handlung": "conversations_with_action", "geteilt": "shared",
    "gewarnt": "warned", "gewicht": "weight", "gewichte": "weights", "gewichtet": "weighted", "glauben": "belief", "grenzen": "limits",
    "gruende": "reasons", "gruender": "founder", "grundraten": "base_rates", "grundraten_instanz": "base_rates_instance",
    "gruppen": "groups", "gutgeschrieben": "credited", "halter_verteilung": "holder_distribution", "halterzeilen": "holder_lines",
    "handlungen": "actions", "hashtags_neu": "hashtags_new", "herausforderer_verworfen": "challenger_discarded", "hinweis_n": "hint_n",
    "hinweise": "hints", "hinweise_gezeigt": "hints_shown", "hinweise_umgebucht": "hints_rebooked", "holdout_handlungen": "holdout_actions",
    "identitaet": "identity", "identitaeten": "identities", "importiert": "imported", "importiert_spaet": "imported_late",
    "in_pruefung": "in_review", "installiert": "installed", "interne_namen": "internal_names", "ist": "actual",
    "je_abgerufen": "per_retrieved", "je_art": "per_kind", "je_art_werte": "per_kind_values", "je_bezugsklasse": "per_reference_class",
    "je_filter": "per_filter", "je_index": "per_index", "je_instanz": "per_instance", "je_klasse": "per_class", "je_projekt": "per_project",
    "je_rang": "per_rank", "je_schicht": "per_stratum", "je_status": "per_status", "je_stil": "per_style", "je_tool": "per_tool",
    "je_viertel": "per_quarter", "je_werkzeug": "per_tool", "kandidaten": "candidates", "kennzahlen": "metrics", "klassen": "classes",
    "kompetenz": "competence", "konflikte": "conflicts", "konstanten": "constants", "konversationen": "conversations",
    "kreuzvalidierung": "cross_validation", "kriterien": "criteria", "kritikalitaet": "criticality", "laenge": "length", "laeufe": "runs",
    "lernen": "learning", "lernen_ausgelassen": "learning_skipped", "llm_schicht": "llm_layer", "loesch_hash": "deletion_hash",
    "loeschbar": "deletable", "loeschen": "delete", "log_loss_validierung": "log_loss_validation", "massnahmen": "measures",
    "mehrere_koepfe": "several_heads", "mensch": "human", "merkmale": "features", "messung": "measurement", "methode": "method",
    "misslungen": "failed", "mit_gesamt": "with_total", "mit_host": "with_host", "mit_klick": "with_click",
    "mit_relevantem": "with_relevant", "mit_thema": "with_topic", "mit_treffer": "with_hit", "mit_vergleichbar": "with_comparable",
    "mit_web": "with_web", "mitglieder": "members", "mittel": "medium", "modell": "model", "moeglich": "possible", "nachbarn": "neighbours",
    "naechster": "next", "naehe": "proximity", "neu_abgerufen": "new_retrieved", "neu_je_quelle": "new_per_source",
    "neu_verglichen": "new_compared", "neue": "new_items", "neue_erkenntnisse": "new_insights", "neue_hinweise": "new_hints",
    "neue_seiten": "new_pages", "nicht_allgemein": "not_general", "nicht_gemessen": "not_measured", "nicht_ok": "not_ok",
    "noetig": "needed", "noten": "grades", "nur_pruefen": "check_only", "nur_schema": "schema_only", "nutzung": "usage",
    "nutzung_zeit": "usage_time", "offen": "open", "ohne": "without", "ohne_ansage": "without_announcement",
    "ohne_antwort": "without_answer", "ohne_fakten": "without_facts", "ohne_inhalt": "without_content", "ohne_treffer": "without_hits",
    "ohne_vergleichbar": "without_comparable", "ohne_warnung": "without_warning", "ohne_warnungen": "without_warnings",
    "ohne_wiederholung": "without_retry", "pausiert": "paused", "praedikat": "predicate", "praezision_pct": "precision_pct",
    "pruefer_prompt": "reviewer_prompt", "quarantaene": "quarantine", "quelle_art": "source_kind", "quellen": "sources",
    "quellfeld": "source_field", "regulaer": "regular", "revisionen": "revisions", "rohverlaeufe": "raw_histories",
    "rueckmeldungen": "feedbacks", "runden": "rounds", "schalter": "switch", "scheiterten": "failed", "schichten": "strata",
    "schlaefe": "sleeps", "schlaf": "sleep", "schlaf_ms_median": "sleep_ms_median", "schlaf_zuletzt": "last_sleep", "schlecht": "bad",
    "schluessel": "key", "schluss": "conclusion", "schreibt": "writes", "schreibt_ungesperrt": "writes_unlocked", "schueler": "student",
    "schueler_training": "student_training", "schwaechen": "weaknesses", "schwelle": "threshold", "score_verteilung": "score_distribution",
    "seiten": "pages", "selbstbewertungen_ignoriert": "self_ratings_ignored", "semantisch": "semantic",
    "semantische_kanten": "semantic_edges", "sperren": "locks", "spezifisch": "specific",
    "standardfehler_unabhaengig": "standard_error_independent", "still_zusammengefuehrt": "merged_silently", "strittig": "disputed",
    "stufen": "levels", "stunden": "hours", "themen": "topics", "trainiert": "trained", "trim_laeufe": "trim_runs",
    "trim_verfuegbar": "trim_available", "ueber_kanten": "via_edges", "ueberblick": "overview", "uebernahme": "take",
    "uebernommen": "taken", "uebersprungen": "skipped", "unaufgeloest": "unresolved", "unbedingt": "unconditional",
    "unbekannt": "unknown", "uneinig": "disagreeing", "unspezifisch": "unspecific", "unterbrochen": "interrupted",
    "unverwandt": "unrelated", "urteil": "verdict", "varianten": "variants", "vektoren": "vectors", "vektoren_offen": "vectors_pending",
    "verdichtet": "condensed", "verfehlt": "missed", "vergessen": "forgotten", "verglichen": "compared",
    "verlangt_schreibzugriff": "requires_write_access", "version_zeit": "version_ts", "verstoesse": "violations", "verstoss": "violation",
    "vertrauen": "trust", "verworfen": "discarded", "verworfen_regeln": "discarded_rules", "verzeichnis": "directory",
    "vorbereitet": "prepared", "vorgabe": "requirement", "vorgaben": "requirements", "vorgeschlagen": "proposed",
    "vorrang_aus_neu": "priority_off_new", "vorrang_wieder_an": "priority_on_again", "vorschlaege": "proposals", "vorteil": "advantage",
    "wahrheitsprobe": "truth_probe", "weiterentwickelt": "evolved", "weitere_verbindung": "further_connection", "wichtigkeit": "importance",
    "wissen": "knowledge", "woerter": "words", "zeigt": "shows", "zeilen": "rows", "zentren": "centres", "zu_haeufig": "too_frequent",
    "zu_wenig_daten": "too_little_data", "zuerst": "first", "zugestellt": "delivered", "zugestellt_gespraeche": "delivered_conversations",
    "zugriff": "before", "zugriffe": "accesses", "zuletzt": "last_at", "zuletzt_s": "last_s", "zurueckgerufen": "recalled",
    "zurueckgesetzt": "reset", "zurueckgezogen": "withdrawn", "zustaendig": "responsible", "zuverlaessigkeit_holdout": "reliability_holdout",
}
_DISPLAY_KEYS = {**DATA_KEYS, **RESULT_KEYS, **REPORT_KEYS}


def report_keys(d, _depth: int = 0):
    """A stored report (sleep, model, self) with English keys, for a client — a NEW value, the stored one is not changed. An opaque
    subtree (OPAQUE_DATA: weights by feature name, variants, signals, a philosophy package) keeps its inner keys; its own key is
    translated. Values are not translated. Pure."""
    if _depth > 14:
        return d
    if isinstance(d, dict):
        out = {}
        for k, v in d.items():
            k2 = _DISPLAY_KEYS.get(k, k) if isinstance(k, str) else k
            out[k2] = v if (k in OPAQUE_DATA or k2 in OPAQUE_DATA) else report_keys(v, _depth + 1)
        return out
    if isinstance(d, list):
        return [report_keys(x, _depth + 1) for x in d]
    return d


def history_keys(changes):
    """The change history of an object with English keys (ts, who, what, reason)."""
    return [{HISTORY_KEYS.get(k, k): v for k, v in e.items()} if isinstance(e, dict) else e for e in changes] if isinstance(changes, list) else changes


def _data_pending(con: Any) -> bool:
    """0.74.2: the LIKE only finds candidates; a candidate counts only when a German key stands where migrate_data would rename it —
    outside the opaque subtrees (OPAQUE_DATA: tool arguments, offers, weights …). Before, one tool argument named "zustand" (an agent's
    own call, production copy of 01.12.2026: exactly one experience) kept the migration pending for ever: every start ran migrate_* over
    the whole memory, and a fresh copy got a full backup."""
    if "object" not in _tables(con):
        return False
    for (changes,) in con.execute("SELECT changes FROM object WHERE changes LIKE '%\"wer\":%'"):
        try:
            if any(isinstance(c, dict) and "wer" in c for c in json.loads(changes or "[]")):
                return True
        except ValueError:
            continue
    rows = con.execute(f"SELECT data FROM object WHERE kind IN ({','.join('?' * len(DOMAIN_KINDS))}) AND (data LIKE '%\"quelle\":%' "
                       "OR data LIKE '%\"inhalt\":%' OR data LIKE '%\"vorher\":%' OR data LIKE '%\"zustand\":%')", DOMAIN_KINDS)
    for (data,) in rows:
        try:
            if _german_key_outside_opaque(json.loads(data) if isinstance(data, str) else data):
                return True
        except ValueError:
            continue
    return False


def _german_key_outside_opaque(d, _depth: int = 0) -> bool:
    """A key of DATA_KEYS that data_keys would rename — never inside an opaque subtree. Pure."""
    if _depth > 12:
        return False
    if isinstance(d, dict):
        for k, v in d.items():
            if k in OPAQUE_DATA:
                continue
            if k in DATA_KEYS and DATA_KEYS[k] != k:
                return True
            if isinstance(v, (dict, list)) and _german_key_outside_opaque(v, _depth + 1):
                return True
    elif isinstance(d, list):
        return any(_german_key_outside_opaque(x, _depth + 1) for x in d if isinstance(x, (dict, list)))
    return False


def migrate_data(con: Any) -> dict[str, int]:
    """Step 4a: the keys of object.data of the memory's own objects (DATA_KEYS; opaque subtrees untouched) and the keys of every change
    history entry. Portable (Python over the rows, no json_set), idempotent."""
    import json
    counts: dict[str, int] = {}
    if "object" not in _tables(con):
        return counts
    nd = nh = 0
    rows = con.execute("SELECT id, kind, data, changes FROM object").fetchall()
    for oid, kind, raw, hist in rows:
        upd = {}
        if kind in DOMAIN_KINDS:
            try:
                d = json.loads(raw or "{}")
            except ValueError:
                d = None
            if d is not None:
                before = json.dumps(d, ensure_ascii=False)
                after = json.dumps(data_keys(d), ensure_ascii=False)  # data_keys renames in place
                if after != before:
                    upd["data"] = after
                    nd += 1
        try:
            h = json.loads(hist or "[]")
        except ValueError:
            h = None
        if h:
            h2 = history_keys(h)
            if h2 != h:
                upd["changes"] = json.dumps(h2, ensure_ascii=False)
                nh += 1
        if upd:
            con.execute(f"UPDATE object SET {', '.join(f'{k} = ?' for k in upd)} WHERE id = ?", (*upd.values(), oid))
    if nd:
        counts["data keys"] = nd
    if nh:
        counts["history keys"] = nh
    return counts


#: the migration of 0.67.0 as recorded in each database it changed (table name_migration: one row per class)
STEP = "0.67.0"


def _pending_schema(con: Any, tables: dict[str, str]) -> bool:
    present = _tables(con)
    if any(old in present for old, new in tables.items() if old != new):
        return True
    return any(old in _columns(con, t) for t in set(COLUMNS) & present if not t.endswith("_fts") for old in COLUMNS[t])


def _require_writable(con: Any, label: str) -> None:
    """Refuse (RuntimeError, named) before anything is written when the database cannot be written — e.g. a copy opened with
    mode=ro: before 0.74.2 the migration wrote a full backup next to it and only then failed ("attempt to write a readonly database")."""
    from . import db as dbmod
    if dbmod.backend(con) == "postgres" or getattr(con, "in_transaction", False):
        return
    try:  # BEGIN IMMEDIATE alone succeeds on a read-only connection; only a real write fails — a probe table, rolled back
        con.execute("BEGIN IMMEDIATE")
        try:
            con.execute("CREATE TABLE vi__write_probe (x INTEGER)")
        finally:
            con.execute("ROLLBACK")
    except Exception as e:  # noqa: BLE001 — named, nothing written
        raise RuntimeError(f"migration {STEP} ({label}) needs to write, but the database is read-only ({e}) — nothing was written, "
                           "no backup made") from None


def _backup(con: Any, target: Any, label: str, suffix: str = "pre-0.67.0", dest: Any = None) -> str:
    """A copy of the database before the first change. SQLite: <file>.<suffix>.db next to it (0600), or `dest`; PostgreSQL: the schema
    <schema>_<suffix> with a copy of every table. An existing copy is kept — it is the older state. Refuses (RuntimeError) when the
    disk cannot hold the copy, before anything is changed. 0.87.0: suffix and dest for the id step."""
    from . import db as dbmod
    if dbmod.backend(con) == "postgres":
        dest = f"{con.schema}_{re.sub(r'[^a-z0-9]+', '_', suffix)}"
        con.execute(f'CREATE SCHEMA IF NOT EXISTS "{dest}"')
        have = {r[0] for r in con.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = ?", (dest,))}
        for t in sorted(_tables(con) - have):
            con.execute(f'CREATE TABLE "{dest}"."{t}" AS TABLE "{con.schema}"."{t}"')
        con.commit()
        return f"schema {dest}"
    src = Path(str(target))
    dest_path = Path(str(dest)) if dest is not None else src.with_name(f"{src.name}.{suffix}.db")
    if dest_path.exists():
        return f"{dest_path} (kept from an earlier start)"
    size = sum(f.stat().st_size for f in (src, Path(f"{src}-wal")) if f.exists())
    free = shutil.disk_usage(src.parent).free
    if free < size * 1.1:
        raise RuntimeError(f"{label}: the migration to English names needs a backup copy of {size // 2**20} MiB, but {src.parent} has only "
                           f"{free // 2**20} MiB free — nothing was changed; free space and start again")
    import os
    import sqlite3
    old_umask = os.umask(0o077)
    try:
        d = sqlite3.connect(str(dest_path))
        con.backup(d)
        d.close()
    finally:
        os.umask(old_umask)
    os.chmod(dest_path, 0o600)
    return str(dest_path)


def _record(con: Any, counts: dict[str, int], backup: str | None) -> None:
    from datetime import datetime, timezone
    con.execute("CREATE TABLE IF NOT EXISTS name_migration (step TEXT NOT NULL, class TEXT NOT NULL, n INTEGER NOT NULL, ts TEXT NOT NULL, "
                "backup TEXT, PRIMARY KEY (step, class))")
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for cls, n in counts.items():
        con.execute("INSERT OR REPLACE INTO name_migration (step, class, n, ts, backup) VALUES (?, ?, ?, ?, ?)", (STEP, cls, n, ts, backup))


def report(con: Any) -> list[tuple[str, str, int, str, str | None]]:
    """What the migration changed in this database: (step, class, count, time, backup), empty if it never ran here."""
    if "name_migration" not in _tables(con):
        return []
    return con.execute("SELECT step, class, n, ts, backup FROM name_migration ORDER BY step, class").fetchall()


def migrate_db(con: Any, tables: dict[str, str], target: Any, label: str) -> dict[str, int]:
    """The migration of one database (label: memory, archive or a network's logbook) from German to English stored names, before the
    code creates its tables. Nothing to do → {} and nothing is written. Otherwise: backup copy first, then the rename, then the counts
    per class into the table name_migration and the log. The caller commits."""
    values = {"memory": VALUE_COLUMNS, "archive": ARCHIVE_VALUE_COLUMNS}.get(label, ())
    schema = _pending_schema(con, tables)
    if not schema and not (values and (_value_pending(con, values) or (label == "memory" and (_tags_pending(con) or _data_pending(con))))):
        return {}
    _require_writable(con, label)  # 0.74.2: before the backup — a read-only open must not get a full copy and then fail
    backup = _backup(con, target, label)
    log(f"migration {STEP} ({label}): backup copy before renaming: {backup}")
    counts: dict[str, int] = {}
    if schema:
        done = rename_schema(con, tables)
        counts = {"tables": sum(1 for d in done if "." not in d.split("→")[0]), "columns": sum(1 for d in done if "." in d.split("→")[0])}
    if values:
        counts.update(migrate_values(con, values))
    if label == "memory":
        counts.update(migrate_tags(con))
        counts.update(migrate_data(con))
    _record(con, counts, backup)
    log(f"migration {STEP} ({label}): " + ", ".join(f"{n} {cls}" for cls, n in counts.items()))
    return counts

# ---------------------------------------------------------------- object ids (0.87.0, part C)

#: The user's decision of 26.12.2026 (insight:42214726) replaces the rule of 15.11.2026 ("only new ids English"): existing ids with a
#: German prefix become English too, in one step, and stay resolvable for ever. An old id is cited in commits, docs, the paper, the VI's
#: own texts and the users' memory files, so: the id_alias table records old → new; english_id gives the same answer without a table;
#: memory.load falls back to it; the tool boundary canonicalizes every id argument.
#: What is rewritten (structural references) and what is not (records of what was said — the coordinator's rule, Leibniz):
ID_STEP = "0.87.0-ids"
_ID_KINDS = {de: en for de, en in KINDS.items() if de != en}
SKILL_KEYS = {"loesung-": "solution-"}  # solutions.key: skill:loesung-<hash> → skill:solution-<hash>
#: an id with a German prefix: a German kind, colon, then id characters (a word followed by ": " in prose is not an id)
ID_PATTERN = re.compile(r"(?<![A-Za-z0-9_])(?:(?:" + "|".join(sorted(_ID_KINDS, key=len, reverse=True)) + r"):[A-Za-z0-9][A-Za-z0-9._-]*"
                        r"|skill:loesung-[A-Za-z0-9][A-Za-z0-9._-]*)")
_ID_LIKE = tuple(f"{p}:%" for p in _ID_KINDS) + ("skill:loesung-%",)
#: (table, column) holding one id per value — rewritten in place, set-based
ID_COLUMNS = (("object", "id"), ("edge", "a"), ("edge", "b"), ("tag", "object_id"), ("vector", "id"), ("content_cluster", "id"),
              ("class_queue", "id"), ("pairs_queue", "id"), ("feedback_event", "hint_id"), ("feedback_event", "experience_id"),
              ("relevance_judgment", "object_id"), ("p2p_content", "oid"), ("object_fts", "id"), ("object_fts_row", "id"))
#: (table, column) holding ids inside a text — rewritten by pattern
ID_TEXT_COLUMNS = (("logic_rating", "conclusion"),)
#: not rewritten, on purpose: records of what was said or seen (transcripts conversation_raw, change histories object.changes, prose
#: object.text, search_log, feedback_event.payload, self_version, feature_rule, vil_weight) and the network's wire form
#: (net_revocation.oid: the id the network knows — p2p translates at the boundary, memory.wire_id)
ID_KEPT = ("conversation_raw", "object.changes", "object.text", "search_log", "feedback_event.payload", "self_version", "feature_rule",
           "vil_weight", "net_revocation.oid")


def english_id(oid):
    """The English form of an object id: a German kind prefix becomes English (erkenntnis:… → insight:…), skill:loesung-… becomes
    skill:solution-…; anything else unchanged. Pure."""
    if not isinstance(oid, str) or ":" not in oid:
        return oid
    p, rest = oid.split(":", 1)
    if p in _ID_KINDS and rest[:1].isalnum():
        return f"{_ID_KINDS[p]}:{rest}"
    if p == "skill":
        for de, en in SKILL_KEYS.items():
            if rest.startswith(de):
                return f"skill:{en}{rest[len(de):]}"
    return oid


def is_german_id(oid) -> bool:
    return english_id(oid) != oid


def ids_in_data(d, _depth: int = 0, keep: frozenset = frozenset()):
    """(new value, count): exact id values and exact id dict keys made English, outside the opaque subtrees (recorded tool arguments,
    offers, weights … — OPAQUE_DATA: a record of what was called). Ids inside a prose string stay; ids in `keep` (clashes) stay. Pure."""
    if _depth > 14:
        return d, 0
    if isinstance(d, str):
        e = english_id(d)
        return (e, 1) if e != d and d not in keep and ID_PATTERN.fullmatch(d) else (d, 0)
    if isinstance(d, dict):
        out, n = {}, 0
        for k, v in d.items():
            k2 = english_id(k) if isinstance(k, str) and k not in keep and ID_PATTERN.fullmatch(k) else k
            n += k2 != k
            if k in OPAQUE_DATA:
                out[k2] = v
                continue
            v2, m = ids_in_data(v, _depth + 1, keep)
            out[k2], n = v2, n + m
        return out, n
    if isinstance(d, list):
        out, n = [], 0
        for x in d:
            x2, m = ids_in_data(x, _depth + 1, keep)
            out.append(x2)
            n += m
        return out, n
    return d, 0


def ids_in_text(text: str, keep: frozenset = frozenset()):
    """(new text, count): every id inside a text made English, except those in `keep` (for columns that hold ids inside a text:
    logic_rating.conclusion). Pure."""
    n = 0

    def rep(m):
        nonlocal n
        if m.group(0) in keep:
            return m.group(0)
        n += 1
        return english_id(m.group(0))
    return ID_PATTERN.sub(rep, text or ""), n


def _id_where(col: str) -> tuple[str, tuple]:
    return "(" + " OR ".join(f'"{col}" LIKE ?' for _ in _ID_LIKE) + ")", _ID_LIKE


def _clashes(con: Any) -> frozenset:
    """German ids whose English form belongs to another object — kept German for ever (table id_clash), never pending again."""
    if "id_clash" not in _tables(con):
        return frozenset()
    return frozenset(r[0] for r in con.execute("SELECT old FROM id_clash"))


def _ids_pending(con: Any, label: str) -> bool:
    present = _tables(con)
    keep = _clashes(con)
    cols = (("object", "id"),) if label == "archive" else ID_COLUMNS
    for t, c in cols:
        if t in present and c in _columns(con, t):
            where, args = _id_where(c)
            for (v,) in con.execute(f'SELECT DISTINCT "{c}" FROM "{t}" WHERE {where}', args):
                if is_german_id(v) and v not in keep:
                    return True
    return False


def _alias_table(con: Any) -> None:
    con.execute("CREATE TABLE IF NOT EXISTS id_alias (old TEXT PRIMARY KEY, new TEXT NOT NULL, ts TEXT NOT NULL)")
    con.execute("CREATE INDEX IF NOT EXISTS id_alias_new ON id_alias(new)")


def _rewrite_column(con: Any, t: str, c: str, exclude: set) -> tuple[int, int]:
    """Set-based: the distinct German ids of one column (minus `exclude`), mapped through english_id into a temporary table, then one
    UPDATE. A row whose English form exists already under the same key is a duplicate: the old one is deleted (counted). Portable SQL.
    Returns (rows changed, duplicates dropped)."""
    where, args = _id_where(c)
    old = [r[0] for r in con.execute(f'SELECT DISTINCT "{c}" FROM "{t}" WHERE {where}', args)]
    old = [o for o in old if is_german_id(o) and o not in exclude]
    if not old:
        return 0, 0
    con.execute("DROP TABLE IF EXISTS id_map")
    con.execute("CREATE TEMP TABLE id_map (old TEXT PRIMARY KEY, new TEXT NOT NULL)")
    con.executemany("INSERT INTO id_map (old, new) VALUES (?, ?)", [(o, english_id(o)) for o in old])
    dropped = 0
    if t == "edge":  # primary key (a, b)
        other = "b" if c == "a" else "a"
        dropped = con.execute(f'DELETE FROM edge WHERE "{c}" IN (SELECT old FROM id_map) AND EXISTS (SELECT 1 FROM edge e2 JOIN id_map m '
                              f'ON e2."{c}" = m.new WHERE m.old = edge."{c}" AND e2."{other}" = edge."{other}")').rowcount
    elif t == "tag":  # primary key (object_id, tag)
        dropped = con.execute('DELETE FROM tag WHERE object_id IN (SELECT old FROM id_map) AND EXISTS (SELECT 1 FROM tag t2 JOIN id_map m '
                              'ON t2.object_id = m.new WHERE m.old = tag.object_id AND t2.tag = tag.tag)').rowcount
    elif t in ("vector", "content_cluster", "class_queue", "pairs_queue", "object_fts_row", "p2p_content"):  # one row per id
        dropped = con.execute(f'DELETE FROM "{t}" WHERE "{c}" IN (SELECT m.old FROM id_map m WHERE EXISTS '
                              f'(SELECT 1 FROM "{t}" x WHERE x."{c}" = m.new))').rowcount
    n = con.execute(f'UPDATE "{t}" SET "{c}" = (SELECT new FROM id_map WHERE old = "{t}"."{c}") '
                    f'WHERE "{c}" IN (SELECT old FROM id_map)').rowcount
    con.execute("DROP TABLE id_map")
    return n, dropped


def _data_ids_pending(con: Any) -> bool:
    if "object" not in _tables(con):
        return False
    keep = _clashes(con)
    for (raw,) in con.execute("SELECT data FROM object WHERE " + " OR ".join("data LIKE ?" for _ in _ID_LIKE), tuple(f"%{p}" for p in _ID_LIKE)):
        try:
            if ids_in_data(json.loads(raw or "{}"), keep=keep)[1]:
                return True
        except ValueError:
            continue
    return False


def migrate_ids(con: Any, target: Any, label: str, backup_to: Any = "auto") -> dict[str, int]:
    """Part C (0.87.0): the ids of objects with a German prefix become English — in the memory and in the long-term archive (label).
    Nothing to do → {} and nothing written. Otherwise: a backup copy first (backup_to: "auto" = next to the database, a path, or None
    = none — for a copy that is itself the backup), the alias rows, the structural references (ID_COLUMNS, ID_TEXT_COLUMNS, object.data,
    id-valued hashtags; in the archive its ids and the data inside raw), the counts into name_migration (step ID_STEP). Idempotent: a
    second run finds nothing. The caller commits."""
    if "name_migration" in _tables(con) and con.execute("SELECT 1 FROM name_migration WHERE step = ? LIMIT 1", (ID_STEP,)).fetchone():
        return {}  # done here: after the step no code writes a German id (new ids are English, old ones are translated at the boundary)
    if not _ids_pending(con, label) and not (label == "memory" and _data_ids_pending(con)):
        return {}
    _require_writable(con, label)
    backup = None if backup_to is None else _backup(con, target, label, suffix="pre-0.87.0-ids",
                                                     dest=None if backup_to == "auto" else backup_to)
    log(f"migration {ID_STEP} ({label}): backup copy before renaming ids: {backup or 'none (the caller keeps one)'}")
    from datetime import datetime, timezone
    ts = datetime.now(timezone.utc).isoformat(timespec="seconds")
    counts: dict[str, int] = {}
    present = _tables(con)
    _alias_table(con)
    con.execute("CREATE TABLE IF NOT EXISTS id_clash (old TEXT PRIMARY KEY, ts TEXT NOT NULL)")
    clash: set = set(_clashes(con))
    if "object" in present:
        where, args = _id_where("id")
        olds = [r[0] for r in con.execute(f"SELECT id FROM object WHERE {where}", args) if is_german_id(r[0]) and r[0] not in clash]
        new_clash = {o for o in olds if con.execute("SELECT 1 FROM object WHERE id = ?", (english_id(o),)).fetchone()}
        if new_clash:  # named instead of merged: both objects stay, the German one keeps its id and every reference to it
            con.executemany("INSERT INTO id_clash (old, ts) VALUES (?, ?) ON CONFLICT (old) DO NOTHING", [(o, ts) for o in new_clash])
            counts["id clashes kept"] = len(new_clash)
            log(f"migration {ID_STEP} ({label}): {len(new_clash)} object id(s) whose English form exists already — kept unchanged (id_clash)")
        olds = [o for o in olds if o not in new_clash]
        clash |= new_clash
        con.executemany("INSERT INTO id_alias (old, new, ts) VALUES (?, ?, ?) ON CONFLICT (old) DO NOTHING",
                        [(o, english_id(o), ts) for o in olds])
        counts["aliases"] = len(olds)
    for t, c in ((("object", "id"),) if label == "archive" else ID_COLUMNS):
        if t in present and c in _columns(con, t):
            n, dropped = _rewrite_column(con, t, c, clash)
            if n:
                counts[f"{t}.{c}"] = n
            if dropped:
                counts[f"{t}.{c} duplicates dropped"] = dropped
    if label == "memory":
        for t, c in ID_TEXT_COLUMNS:
            if t in present and c in _columns(con, t):
                rows = con.execute(f'SELECT DISTINCT "{c}" FROM "{t}" WHERE ' + " OR ".join(f'"{c}" LIKE ?' for _ in _ID_LIKE),
                                   tuple(f"%{p}" for p in _ID_LIKE)).fetchall()
                n = 0
                for (text,) in rows:
                    new, k = ids_in_text(text, frozenset(clash))
                    if k and new != text:
                        n += con.execute(f'UPDATE "{t}" SET "{c}" = ? WHERE "{c}" = ?', (new, text)).rowcount
                if n:
                    counts[f"{t}.{c}"] = n
        if "tag" in present:  # hashtags whose value is an id (skill:loesung-…)
            n = 0
            for oid, tag in con.execute("SELECT object_id, tag FROM tag WHERE tag LIKE 'skill:loesung-%'").fetchall():
                new = english_id(tag)
                if new == tag or tag in clash:
                    continue
                if con.execute("SELECT 1 FROM tag WHERE object_id = ? AND tag = ?", (oid, new)).fetchone():
                    con.execute("DELETE FROM tag WHERE object_id = ? AND tag = ?", (oid, tag))
                else:
                    con.execute("UPDATE tag SET tag = ? WHERE object_id = ? AND tag = ?", (new, oid, tag))
                n += 1
            if n:
                counts["tag.tag"] = n
        n_obj = n_ref = 0
        for oid, raw in con.execute("SELECT id, data FROM object WHERE " + " OR ".join("data LIKE ?" for _ in _ID_LIKE),
                                    tuple(f"%{p}" for p in _ID_LIKE)).fetchall():
            try:
                d = json.loads(raw or "{}")
            except ValueError:
                continue
            d2, k = ids_in_data(d, keep=frozenset(clash))
            if k:
                con.execute("UPDATE object SET data = ? WHERE id = ?", (json.dumps(d2, ensure_ascii=False), oid))
                n_obj, n_ref = n_obj + 1, n_ref + k
        if n_obj:
            counts["object.data objects"], counts["object.data ids"] = n_obj, n_ref
    if label == "archive" and "object" in present:
        import zlib
        n = 0
        for oid, raw in con.execute("SELECT id, raw FROM object").fetchall():
            try:
                doc = json.loads(zlib.decompress(raw).decode())
            except Exception:  # noqa: BLE001 — an unreadable entry stays as it is, counted
                counts["archive raw unreadable"] = counts.get("archive raw unreadable", 0) + 1
                continue
            part, k = ids_in_data({"data": doc.get("data"), "hashtags": doc.get("hashtags")}, keep=frozenset(clash))
            if k:
                doc.update(part)
                con.execute("UPDATE object SET raw = ? WHERE id = ?", (zlib.compress(json.dumps(doc, ensure_ascii=False).encode()), oid))
                n += 1
        if n:
            counts["archive raw"] = n
    con.execute("CREATE TABLE IF NOT EXISTS name_migration (step TEXT NOT NULL, class TEXT NOT NULL, n INTEGER NOT NULL, ts TEXT NOT NULL, "
                "backup TEXT, PRIMARY KEY (step, class))")
    for cls, n in counts.items():
        con.execute("INSERT OR REPLACE INTO name_migration (step, class, n, ts, backup) VALUES (?, ?, ?, ?, ?)", (ID_STEP, cls, n, ts, backup))
    log(f"migration {ID_STEP} ({label}): " + ", ".join(f"{n} {cls}" for cls, n in counts.items()))
    return counts
