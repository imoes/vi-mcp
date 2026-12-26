"""Questions between instances — instances learn from each other by asking each other.

A question is an object `kind:question` (geteilt) with `daten`:
  von, an (instance name or "all"), text, reize, zustand, zugestellt_an [instances], antworten [{instanz, text,
  belege, zeit}], gemeldet (answers the asker has already seen).
States (exhaustive): `offen` (not yet shown to any target instance) · `zugestellt` (shown to at least one) ·
`beantwortet` (at least one answer) · `abgelaufen` (after EXPIRY_DAYS without an answer; set by the loop).
Delivery: at the target instance's next `vi_before` as a hint (once per instance). Answers reach the
asker likewise at its next `vi_before` — or via `vi_questions`.

Between conversations of ONE instance (0.66.0): all Claude Code sessions of a machine share the instance `claude-code`, so a
question to the own instance goes to its other conversations. The question records its origin `von_gespraech` (the asker's
conversation; a hook's conversation counts as its agent's, session.canonical) and optionally a target `an_gespraech`
(`to="claude-code#<conversation>"`). Such a question is delivered once per other conversation (`zugestellt_gespraeche`), never to the
asking one; its answers go back to the asking conversation — to any conversation of the instance only once the asking one has ended
(said in the hint). Questions between different instances keep their behaviour: delivered once per instance.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone

from . import memory as g, names

STATES = ("open", "delivered", "answered", "expired")
EXPIRY_DAYS = 7


def _set_state(o: g.MemoryObject, state: str) -> None:
    state = names.english(names.STATES, state)  # 0.67.0
    o.data["state"] = state
    o.hashtags = [t for t in o.hashtags if not t.startswith("state:")] + [f"state:{state}"]


ANSWER_MAX = 20000
EVIDENCE_MAX = 2000


CONVERSATION = re.compile(r"\d{11,14}")


#: 0.83.0: a name a session gives itself (e.g. "coordinator"), so others can ask it across restarts: to="<instance>@<alias>"
ALIAS = re.compile(r"[a-z][a-z0-9-]{1,30}")
ALIAS_RELEASE = "none"
#: 0.83.1: a holder that has sent nothing for this long gives its alias up to a claimant (the user's choice, 10.12.2026: 2 minutes).
#: Measured on 0.83.0: a Claude session has two MCP connections; the one that claimed the name went quiet after a reconnect, and the
#: session's other connection was refused for up to 4 h (the server's idle timeout), because unpaired connections look like strangers.
ALIAS_IDLE_S = 120


def _alias_table() -> None:
    with g.lock:
        g.db().execute("CREATE TABLE IF NOT EXISTS conversation_alias (instance TEXT NOT NULL, alias TEXT NOT NULL, "
                       "conversation TEXT NOT NULL, ts TEXT NOT NULL, PRIMARY KEY (instance, alias))")
        g.db().commit()


def alias_holder(instance: str, alias: str) -> tuple[str, str] | None:
    """(conversation, since) of the session that holds this alias, or None. The holder may have ended: a server restart gives every
    client a new conversation, so an alias waits until its session claims it again — questions to it wait with it."""
    _alias_table()
    with g.lock:
        r = g.db().execute("SELECT conversation, ts FROM conversation_alias WHERE instance = ? AND alias = ?", (instance, alias)).fetchone()
    return (r[0], r[1]) if r else None


def aliases(instance: str) -> dict[str, tuple[str, str]]:
    _alias_table()
    with g.lock:
        return {a: (c, t) for a, c, t in g.db().execute(
            "SELECT alias, conversation, ts FROM conversation_alias WHERE instance = ? ORDER BY alias", (instance,))}


def aliases_of(instance: str, conversation: str | None) -> list[str]:
    from . import session
    return [a for a, (c, _t) in aliases(instance).items() if session.same_session(c, conversation)]


def claim_alias(instance: str, alias: str, conversation: str | None) -> str:
    """Claim (or, with "none", release) an alias for this session. A name held by another session that is still open is refused with
    its holder; one held by an ended conversation is taken over, and the reply says so. Returns the reply text."""
    from . import session
    alias = (alias or "").strip().lower()
    if not conversation:
        raise ValueError("an alias belongs to a session: it needs an MCP conversation")
    if alias == ALIAS_RELEASE:
        mine = aliases_of(instance, conversation)
        _alias_table()
        with g.lock:
            for a in mine:
                g.db().execute("DELETE FROM conversation_alias WHERE instance = ? AND alias = ?", (instance, a))
            g.db().commit()
        return f"released: {', '.join(mine) if mine else 'this session held no alias'}"
    if not ALIAS.fullmatch(alias) or alias == ALIAS_RELEASE:
        raise ValueError("alias: 2–31 characters, lower-case letters, digits and '-', starting with a letter (e.g. coordinator)")
    held = alias_holder(instance, alias)
    note = ""
    if held and not session.same_session(held[0], conversation):
        idle = session.idle_seconds(held[0])
        if idle is not None and idle < ALIAS_IDLE_S:
            raise ValueError(
                f"alias {instance}@{alias} is held by the open conversation {instance}#{held[0]} (since {held[1][:16]}, last request "
                f"{int(idle)} s ago) — it becomes free after {ALIAS_IDLE_S // 60} min without a request. If that is your session's own "
                "other connection, call vi_recall once on each (it pairs them with your hook) and claim again; otherwise choose another "
                "name, or ask that session to release it (vi_questions(alias=\"none\"))")
        why = "ended" if idle is None else f"no request for {int(idle // 60)} min"
        note = f" (taken over from the conversation {instance}#{held[0]}: {why}; holder since {held[1][:16]})"
        from .log_output import log
        log(f"alias {instance}@{alias}: taken over by {conversation} from {held[0]} ({why})")
    _alias_table()
    with g.lock:
        g.db().execute("DELETE FROM conversation_alias WHERE instance = ? AND alias = ?", (instance, alias))
        g.db().execute("INSERT INTO conversation_alias (instance, alias, conversation, ts) VALUES (?, ?, ?, ?)",
                       (instance, alias, conversation, g.now()))
        g.db().commit()
    return f"alias {instance}@{alias} now names this session{note}; questions to it wait for whoever holds it, across restarts"


def _alias_is_mine(d: dict, conv: str | None) -> bool:
    from . import session
    held = alias_holder(d["to"], d["to_alias"])
    return bool(held) and session.same_session(held[0], conv)


def split_target(to: str) -> tuple[str, str | None]:
    """'claude-code#20261115004' → ('claude-code', '20261115004'); without '#' the conversation is None. Pure."""
    inst, _, conv = (to or "").partition("#")
    return inst, (conv or None)


def own_conversation() -> str | None:
    """The asking conversation as other conversations know it: a hook's conversation stands for its agent's."""
    from . import session
    return session.canonical(g.current_conversation.get())


def ask(from_: str, to: str, text: str, triggers: list[str], source: str, conversation: str | None = None) -> g.MemoryObject:
    if len((text or "").strip()) < 10:
        raise ValueError("text (the question, one sentence) is required")
    to, _, alias = (to or "").partition("@")
    to, target = split_target(to)
    alias = alias.strip().lower() or None
    to = names.canonical_target(to)  # 0.67.0: alle/netz/netz:<n> of older clients
    if not to or not (all(c.isalnum() or c in "-_." for c in to) or re.fullmatch(r"net:[a-z][a-z0-9-]{1,30}", to)):
        raise ValueError("to: name of an instance, 'all', or net:<network> (0.43.0: a question to the network); "
                         "<instance>#<conversation> asks one conversation")
    if target is not None and (not CONVERSATION.fullmatch(target) or to in ("all",) or to.startswith("net:")):
        raise ValueError(f"#{target}: a conversation is its serial number (e.g. claude-code#20261115004), and only after an instance name")
    if alias is not None:
        if target is not None or to == "all" or to.startswith("net:") or not ALIAS.fullmatch(alias):
            raise ValueError(f"@{alias}: an alias follows an instance name alone (e.g. claude-code@coordinator)")
        held = alias_holder(to, alias)
        if held is None:
            known = ", ".join(f"{to}@{a}" for a in aliases(to)) or "none"
            raise ValueError(f"unknown alias {to}@{alias} — known: {known}. A session names itself with vi_questions(alias=…)")
        from . import session
        if to == from_ and session.same_session(held[0], conversation):
            raise ValueError(f"{to}@{alias} is your own session — use vi_recall")
    if to == from_ and not conversation:
        raise ValueError("a question to your own instance needs a conversation to come from (an MCP session) — otherwise use vi_recall")
    if to == from_ and target is not None and target == conversation:
        raise ValueError("a question to your own conversation is no question — use vi_recall")
    tags = [t.strip() for t in triggers or [] if isinstance(t, str) and g.TAG.match(t.strip()) and not t.startswith(g.ADMIN_PREFIXES)]
    text = text.strip()
    if len(text) > ANSWER_MAX:
        raise ValueError(f"a question has at most {ANSWER_MAX} characters — put longer material into an object (vi_learn) and name its id")
    # 14.11.2026: the question used to be cut to 1000 characters without notice; the whole text is now kept in inhalt
    o = g.new_object("question", text[:1000], tags + [f"to:{to}", f"from:{from_}", "state:open"],
                       {"from": from_, "to": to, "state": "open", "source": (source or "").strip()[:500],
                        "delivered_to": [], "answers": [], "reported": 0, **({"inhalt": text} if len(text) > 1000 else {}),
                        **({"from_conversation": conversation} if conversation else {}), **({"to_conversation": target} if target else {}),
                        **({"to_alias": alias} if alias else {}),
                        **({"zugestellt_gespraeche": []} if to == from_ or target or alias else {})},
                       importance=2, who=f"ki@{from_}", reason="vi_ask", instance=from_)
    return o


def _per_conversation(d: dict) -> bool:
    """Delivered per conversation (a question within one instance, or one aimed at a conversation) — else once per instance."""
    return d["from"] == d["to"] or bool(d.get("to_conversation")) or bool(d.get("to_alias"))


def _who(d: dict, a: dict | None = None) -> str:
    if a is not None:
        return a["instance"] + (f"#{a['conversation']}" if a.get("conversation") else "")
    return d["from"] + (f"#{d['from_conversation']}" if d.get("from_conversation") else "")


def _target_ended(d: dict) -> bool:
    """0.83.2: a question to one conversation whose session has ended is not lost: any conversation of the target instance may see,
    list and answer it (as answers to an ended asker already go to any of its instance's conversations). Measured 15.12.2026: four
    questions to ended conversations stayed open for days, unlisted for the successor, and vi_answer refused it."""
    from . import session
    return (bool(d.get("to_conversation")) and d.get("state") in ("open", "delivered", None)
            and not session.is_open(d["to_conversation"]))


def _due_here(d: dict, instance: str, conv: str | None) -> bool:
    """Is this question to be shown in this conversation now? Exhaustive over the two delivery kinds."""
    if d["state"] == "expired" or d["to"] not in (instance, "all"):
        return False
    if _per_conversation(d):
        from . import session
        if d["state"] == "answered":
            # 0.87.0: a question to one conversation, an alias or the own instance has one target — once answered it is not asked
            # again. Measured 26.12.2026: after the coordinator re-claimed its alias in a new conversation, its hook listed 63 long
            # answered questions as new (that conversation had not been shown them, and only "expired" was excluded here).
            return False
        if not conv or (d["from"] == instance and session.same_session(d.get("from_conversation"), conv)):
            return False  # no conversation to deliver to, or the asker's own session
        if d.get("to_conversation") and not session.same_session(d["to_conversation"], conv) and not _target_ended(d):
            return False  # 0.82.2: any agent conversation of the target's session counts as the target; 0.83.2: any, once it ended
        if d.get("to_alias") and not _alias_is_mine(d, conv):
            return False  # 0.83.0: only the session that holds the alias now
        return not any(session.same_session(x, conv) for x in d.get("zugestellt_gespraeche", []))  # shown to its session: shown
    return d["from"] != instance and instance not in d["delivered_to"]


def _answers_due_here(d: dict, instance: str, conv: str | None) -> bool:
    """New answers go to the asking conversation; to any of the instance's conversations only once it has ended (or never had one)."""
    from . import session
    if d["from"] != instance or len(d["answers"]) <= d.get("reported", 0):
        return False
    asker = d.get("from_conversation")
    return not asker or session.same_session(asker, conv) or not session.is_open(asker)


def deliver(instance: str | None, conversation: str | None = None) -> list[str]:
    """Hints for `vi_before`: new questions to this instance (or this conversation) and new answers to its questions. Marks them.
    conversation: the calling conversation, canonical (a hook's stands for its agent's); default: the current one."""
    return [i["text"] for i in _collect(instance, conversation, mark=True)]


def pending(instance: str | None, conversation: str | None = None) -> list[dict]:
    """0.70.4: what `deliver` would show now, WITHOUT marking it — for the push channel (stdio_bridge --channel). The client may drop a
    pushed message silently (Claude Code does when its channel gate is closed), so only the next `vi_before` marks it delivered and
    nothing is lost; the pushed item can therefore appear a second time there. Items: {kind: question|answer, id, text}."""
    return _collect(instance, conversation, mark=False)


def _collect(instance: str | None, conversation: str | None, mark: bool) -> list[dict]:
    if not instance:
        return []
    conv = conversation if conversation is not None else own_conversation()
    items = []
    with g.lock:
        ids = [r[0] for r in g.db().execute(
            "SELECT id FROM object WHERE kind = 'question' AND json_extract(data, '$.state') IN ('open', 'delivered', 'answered') "
            "AND mode NOT IN ('quarantine', 'refuted', 'withdrawn') "  # 0.43.0: a question from the network only after review
            "AND (json_extract(data, '$.to') IN (?, 'all') OR json_extract(data, '$.from') = ?) ORDER BY ts", (instance, instance))]
        for oid in ids:
            o = g.load(oid)
            d = o.data
            if _due_here(d, instance, conv):
                full = str(d.get("content") or o.text)
                more = f" … (complete: vi_questions(id={o.id}))" if len(full) > 400 else ""
                gone = (f" (sent to the ended conversation {d['to']}#{d['to_conversation']} — shown here so it is not lost)"
                        if _target_ended(d) else "")
                items.append({"kind": "question", "id": o.id,
                              "text": f"Question from {_who(d)} [{o.id}]{gone}: {full[:400]}{more} — answer with vi_answer(id, text, belege)"})
                if mark:
                    if _per_conversation(d):
                        d["zugestellt_gespraeche"] = d.get("zugestellt_gespraeche", []) + [conv]
                        where = f"{instance}#{conv}"
                    else:
                        d["delivered_to"] = d["delivered_to"] + [instance]
                        where = instance
                    if d["state"] == "open":
                        _set_state(o, "delivered")
                    o.change("vi", f"delivered to {where}", "next vi_before of the target")
                    g.save(o)
            wn = d.get("wake_notice")  # 0.87.0: what a wake run answered in this session's name, told to the session once
            if wn and not wn.get("shown") and d["to"] == instance and conv:
                from . import session
                if session.same_session(wn["target"], conv) or not session.is_open(wn["target"]):
                    a = next((x for x in reversed(d["answers"]) if x.get("via") == "wake"), None)
                    if a:
                        items.append({"kind": "wake_notice", "id": o.id,
                                      "text": f"Your wake run answered the question [{o.id}] from {_who(d)} in your name (via wake: an "
                                              f"automatic answer from a fork of this session): {a['text'][:400]}"
                                              + (f" … (complete: vi_questions(id={o.id}))" if len(a["text"]) > 400 else "")})
                        if mark:
                            d["wake_notice"] = {**wn, "shown": True}
                            g.save(o)
            if _answers_due_here(d, instance, conv):  # not elif: another conversation of the asker may get the question and its answers
                new = d["answers"][d.get("reported", 0):]
                ended = (f" (the asking conversation {d['from_conversation']} has ended — shown here so it is not lost)"
                         if d.get("from_conversation") and d["from_conversation"] != conv else "")
                items += [{"kind": "answer", "id": o.id,
                           "text": f"Answer from {_who(d, a)} to your question [{o.id}] \"{o.text[:80]}\"{ended}: {a['text'][:400]}"
                           + (f" … (complete: vi_questions(id={o.id}))" if len(a["text"]) > 400 or len(a.get("evidence") or "") > 160 else "")
                           + (f" [Evidence: {a['evidence'][:160]}]" if a.get("evidence") else "")} for a in new]
                if mark:
                    d["reported"] = len(d["answers"])
                    g.save(o)
    return items


def answer_question(oid: str, instance: str, text: str, evidence_list: str, conversation: str | None = None) -> g.MemoryObject:
    o = g.load(oid)
    if not o or o.kind != "question":
        raise ValueError(f"question {oid} unknown")
    d = o.data
    if d["state"] == "expired":
        raise ValueError(f"question {oid} has expired ({EXPIRY_DAYS} days without an answer)")
    from . import session
    if d["from"] == instance and (not d.get("from_conversation") or session.same_session(d["from_conversation"], conversation)):
        raise ValueError("you do not answer your own question — use vi_learn if you found it out yourself")
    if d["to"] not in (instance, "all"):
        raise ValueError(f"the question went to {d['to']}, not to {instance}")
    if d.get("to_alias") and not _alias_is_mine(d, conversation):
        raise ValueError(f"the question went to {d['to']}@{d['to_alias']}, and this session does not hold that alias")
    if d.get("to_conversation") and not session.same_session(d["to_conversation"], conversation) and not _target_ended(d):
        raise ValueError(f"the question went to conversation {d['to']}#{d['to_conversation']}, not to this one ({conversation or 'none'}) "
                         "— it becomes answerable by any conversation of the instance once that conversation has ended")
    return add_answer(o, instance, text, evidence_list, conversation)


def add_answer(o: g.MemoryObject, instance: str, text: str, evidence_list: str, conversation: str | None, via: str | None = None,
               extra: dict | None = None) -> g.MemoryObject:
    """Append one answer after the caller checked who may answer (answer_question: the conversation rules; wake.answer: a grant).
    0.87.0: via="wake" marks an answer written by a wake run in the name of `conversation` (docs/DESIGN_VI_WAKE.md)."""
    d = o.data
    if len((text or "").strip()) < 10 or len((evidence_list or "").strip()) < 8:
        raise ValueError("text (the answer) and belege (command/URL/measurement) are required")
    # 14.11.2026: answers were cut to 2000 and evidence to 500 characters without notice (a review ended mid-sentence). Stored whole
    # now; longer is refused with the reason — nothing disappears silently.
    if len(text.strip()) > ANSWER_MAX or len(evidence_list.strip()) > EVIDENCE_MAX:
        raise ValueError(f"an answer has at most {ANSWER_MAX} characters and its evidence at most {EVIDENCE_MAX} — put longer material "
                         "into an object (vi_learn) and name its id in the answer")
    entry = {"instance": instance, "text": text.strip(), "evidence": evidence_list.strip(), "ts": g.now(),
             **({"conversation": conversation} if conversation else {}), **({"via": via} if via else {}), **(extra or {})}
    # The object's data has a size limit, past which the generic shortening drops the oldest half of the longest list — here the
    # answers (Codex's review, 14.11.2026). Refuse before that happens; nothing already answered may vanish.
    if len(json.dumps({**d, "antworten": d["answers"] + [entry]}, ensure_ascii=False)) > g.DATA_MAX - 2000:
        raise ValueError(f"this answer does not fit: the question already holds {len(d['answers'])} answers near the size limit "
                         f"({g.DATA_MAX} characters) — ask a new question or put the material into an object (vi_learn) and name its id")
    d["answers"] = d["answers"] + [entry]
    _set_state(o, "answered")
    o.change(f"ki@{instance}", "answered" + (f" (via {via})" if via else ""), "vi_answer" if not via else f"{via}: grant of the dispatcher")
    return g.save(o)


def listing(instance: str, conversation: str | None = None) -> tuple[list[g.MemoryObject], list[g.MemoryObject]]:
    """(questions to me, offen/zugestellt), (my questions, all states). Within one instance, "me" is this conversation: questions of
    the instance's other conversations are to me, and my own are those this conversation asked (and questions asked without one)."""
    with g.lock:
        to_me = [r[0] for r in g.db().execute(
            "SELECT id FROM object WHERE kind = 'question' AND json_extract(data, '$.state') IN ('open', 'delivered') AND mode NOT IN ('quarantine', 'refuted', 'withdrawn') "
            "AND json_extract(data, '$.to') IN (?, 'all') ORDER BY ts DESC LIMIT 200", (instance,))]
        mine = [r[0] for r in g.db().execute(
            "SELECT id FROM object WHERE kind = 'question' AND json_extract(data, '$.from') = ? ORDER BY ts DESC LIMIT 200", (instance,))]

    from . import session

    def to_this(d: dict) -> bool:
        if d.get("to_conversation") and not session.same_session(d["to_conversation"], conversation) and not _target_ended(d):
            return False
        if d.get("to_alias") and not _alias_is_mine(d, conversation):
            return False
        if d["from"] != instance:
            return True
        return bool(d.get("from_conversation")) and not session.same_session(d["from_conversation"], conversation) and bool(conversation)

    def from_this(d: dict) -> bool:
        return not d.get("from_conversation") or not conversation or session.same_session(d["from_conversation"], conversation)

    return ([o for o in (g.load(i) for i in to_me) if o and to_this(o.data)][:50],
            [o for o in (g.load(i) for i in mine) if o and from_this(o.data)][:50])


def let_expire() -> int:
    bound = (datetime.now(timezone.utc) - timedelta(days=EXPIRY_DAYS)).isoformat(timespec="seconds")
    with g.lock:
        ids = [r[0] for r in g.db().execute(
            "SELECT id FROM object WHERE kind = 'question' AND ts < ? AND json_extract(data, '$.state') IN ('open', 'delivered')", (bound,))]
        for oid in ids:
            o = g.load(oid)
            _set_state(o, "expired")
            o.change("vi", "expired", f"{EXPIRY_DAYS} days without an answer")
            g.save(o)
    return len(ids)
