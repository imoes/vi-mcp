"""Opt-in company query weights and feedback maintenance. No training on live requests."""

from __future__ import annotations

from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import queue
import threading
import time
import urllib.request

import numpy as np

from . import memory as g, vector
from .log_output import log

SWITCH = Path("/etc/vi-mcp/company-adapter.json")
DIM = 1024
_stop = threading.Event()
_cache = None
_gate = threading.Lock()
_jobs = queue.Queue(maxsize=256)
_pending = set()
_lock = threading.Lock()
_worker = None


_counts = Counter()
_stats_lock = threading.Lock()


def count(reason, n=1):
    with _stats_lock:
        _counts[reason] += n


def report():
    with _stats_lock:
        return ("Company adapter since process start: " + json.dumps(_counts, sort_keys=True)) if _counts else ""


def _digest(data):
    return hashlib.sha256(data).hexdigest()


# llama.cpp draws media_marker at random on every process start (server-common.cpp), so a pin over the
# raw /props bytes would switch the adapter off after each restart of the embedding service.
VOLATILE_PROPS = ("media_marker",)


def props_digest(data):
    """SHA-256 of the encoder's /props as canonical JSON: volatile keys removed, keys sorted, compact."""
    props = json.loads(data)
    if not isinstance(props, dict):
        raise ValueError("encoder properties")
    for k in VOLATILE_PROPS:
        props.pop(k, None)
    return _digest(json.dumps(props, sort_keys=True, separators=(",", ":")).encode())


def settings(preflight=False):
    """Removing the file disables both paths immediately. Pin weights and encoder."""
    global _cache
    try:
        stat = SWITCH.stat()
        cfg = vector.config or {}
        url, model = cfg.get("url", ""), cfg.get("model") or "embed"
        key = stat.st_ino, stat.st_mtime_ns, url, model, preflight
        with _gate:
            if not preflight and _cache and _cache[0] == key and time.monotonic() < _cache[1]:
                return _cache[2]
            _cache = key, time.monotonic() + 60, None
            c = json.loads(SWITCH.read_text())
            if not isinstance(c["indexes"], list) or not all(isinstance(i, str) and i for i in c["indexes"]):
                raise ValueError("invalid index list")
            if not url or c["model"] != model or _digest(url.encode()) != c["url_sha"]:
                raise ValueError("encoder configuration")
            op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            with op.open(url.split("/v1/")[0] + "/props", timeout=2) as res:
                if props_digest(res.read()) != c["props_sha"]:
                    raise ValueError("encoder properties")
            raw = Path(c["file"]).read_bytes()
            if _digest(raw) != c["sha"]:
                raise ValueError("weight checksum")
            with np.load(io.BytesIO(raw), allow_pickle=False) as archive:
                w, b = archive["W"], archive["b"]
            if w.shape != (DIM, DIM) or b.shape != (DIM,) or not (np.isfinite(w).all() and np.isfinite(b).all()):
                raise ValueError("weights")
            if not preflight:
                passed = set()
                for idx in c["indexes"]:
                    row = c["parity"]["indexes"][idx]
                    if row["passed"] and row["sample"] == 50 and row["minimum"] >= 0.999 and not row["failed"]:
                        passed.add(idx)
                c["passed"] = passed
            c.update(w=w, b=b)
            _cache = key, time.monotonic() + 300, c
            return c
    except FileNotFoundError:
        if SWITCH.exists():
            count("missing_file")
            log("company adapter file missing")
    except Exception as exc:
        count("pin_or_config_failure")
        log(f"company adapter disabled ({type(exc).__name__})")
    return None


def _eligible(o, c, viewer=None, *, admitted=None):
    return (
        o
        and o.idx in c["indexes"]
        and o.mode == "active"
        and o.visibility in ("internal", "shared")
        and g.visible_to(o, viewer)
        and o.kind in ("insight", "rule", "page", "skill")
        and not set(o.hashtags).intersection((*vector.FACT_TAGS, "knowledge_kind:code"))
        and "stackexchange" not in str(o.data.get("source", "")).lower()
        and "stackoverflow" not in str(o.data.get("source", "")).lower()
        and (o.idx in admitted if admitted is not None else
             g.db().execute("SELECT 1 FROM vi_index WHERE name=? AND explicit=0", (o.idx,)).fetchone())
    )


def _rejected(o, c):
    return c.get("rejected", {}).get(_digest(o.id.encode()))


def _current(o, c):
    row = g.db().execute("SELECT model,dim,text_sha,raw FROM vector WHERE id=?", (o.id,)).fetchone()
    return _checked_vector(o, c, row)


def _checked_vector(o, c, row):
    if row and tuple(row[:3]) == (c["model"], DIM, vector.text_sha(o.text)) and len(row[3]) == 4 * DIM:
        if _rejected(o, c) == _digest(row[3]):
            return None
        v = vector._unpack(row[3], DIM)
        if np.isfinite(v).all() and np.linalg.norm(v) > 0:
            return v


class Ranked(list):
    """Marks a ranking actually scored by the adapter for the search log."""


def reorder(q, hits):
    try:
        c = settings()
        if not c:
            return hits
        if len(hits) < 2 or len(q) != DIM:
            count("insufficient_candidates_or_wrong_dimension")
            return hits
        candidates = []
        with g.lock:
            objs = g.load_many([oid for oid, _ in hits[:20]])
            for i, hit in enumerate(hits[:20]):
                o = objs.get(hit[0])
                if not o or o.idx not in c["indexes"]:
                    count("ranking_outside_indexes")
                elif o.idx not in c.get("passed", c["indexes"]):
                    count("ranking_parity")
                elif _eligible(o, c) and o.kind != "skill":
                    v = _current(o, c)
                    if v is not None:
                        candidates.append((i, hit, v))
                    else:
                        count("ranking_missing_or_stale")
                else:
                    count("ranking_ineligible")
        if len(candidates) < 2:
            return hits
        x = np.asarray(q, dtype=np.float64)
        if not np.isfinite(x).all() or not np.linalg.norm(x):
            count("invalid_query")
            return hits
        z = (x / np.linalg.norm(x)) @ c["w"] + c["b"]
        if not np.isfinite(z).all() or not np.linalg.norm(z):
            return hits
        from . import agent_weights
        scale = agent_weights.current(c)
        if scale is not None:
            scaled = z * scale
            if np.isfinite(scaled).all() and np.linalg.norm(scaled):
                z = scaled
                count("agent_weighted")
        z /= np.linalg.norm(z)
        scores = [(float(z @ v / np.linalg.norm(v)), hit) for _, hit, v in candidates]
        out = Ranked(hits)
        for (i, _, _), (_, hit) in zip(candidates, sorted(scores, key=lambda a: (-a[0], a[1][0]))):
            out[i] = hit
        count("ranked_queries")
        count("ranked_objects", len(candidates))
        return out
    except Exception as exc:
        count("ranking_failure")
        log(f"company ranking skipped ({type(exc).__name__})")
        return hits


def _repair(oid, viewer):
    from . import agent_qualify, doc_triggers, qualify

    count("checked")
    c = settings()
    if not c:
        return count("disabled_or_incompatible")
    with g.lock:
        if _stop.is_set():
            return count("stopped_at_shutdown")
        o = g.load(oid)
        if not _eligible(o, c, viewer):
            return count("ineligible_or_hidden")
        if o.idx not in c.get("passed", c["indexes"]) and not _rejected(o, c):
            return count("feedback_parity")
        needs = agent_qualify.needs(o) if agent_qualify._eligible(o) else {}
        if needs.get("labels") or needs.get("pairs") or doc_triggers.stale(o):
            count("qualification_requested")
            result = qualify.on_access([o], f"vi@{viewer}", "feedback") or {}
            for field in ("pairs_queued", "triggers_refreshed"):
                count(field, result.get(field, 0))
            for field, value in result.get("labels", {}).items():
                count("labels_" + field, value)
            if needs.get("labels") and not any(result.get("labels", {}).values()):
                count("labels_pending_or_unavailable")
            if needs.get("pairs") and not result.get("pairs_queued"):
                count("pairs_pending_or_unavailable")
            o = g.load(oid)
        else:
            count("already_qualified")
        if not _eligible(o, c, viewer) or not o.text:
            return count("ineligible_after_check")
        if _current(o, c) is not None:
            return count("vector_current")
        text = o.text
    try:
        v = np.asarray(vector.embed_texts([text], timeout=vector.QUERY_TIMEOUT_S)[0], dtype=np.float32)
    except Exception:
        return count("embed_unavailable")
    if _stop.is_set():
        return count("stopped_at_shutdown")
    if v.shape != (DIM,) or not np.isfinite(v).all() or not np.linalg.norm(v):
        return count("invalid_embedding")
    if settings() is not c:
        return count("configuration_changed")
    with g.lock:
        if _stop.is_set():
            return count("stopped_at_shutdown")
        latest = g.load(oid)
        if _eligible(latest, c, viewer) and latest.text == text and _current(latest, c) is None:
            vector.save(oid, v, c["model"], text)
            count("vector_saved")
        else:
            count("changed_during_embedding")


def start_background():
    """Re-enable lazy startup after a completed shutdown in the same interpreter."""
    with _lock:
        if _stop.is_set() and not (_worker and _worker.is_alive()):
            _stop.clear()


def stop_background():
    with _lock:
        if _stop.is_set():
            return
        _stop.set()
        while True:
            try:
                job = _jobs.get_nowait()
            except queue.Empty:
                break
            _pending.discard(job)
            _jobs.task_done()
            count("stopped_at_shutdown")
        if _worker and _worker.is_alive():
            _jobs.put_nowait(None)


def join(deadline):
    worker = _worker
    if worker:
        worker.join(timeout=max(0., deadline - time.monotonic()))
    return not worker or not worker.is_alive()


def _work():
    while True:
        job = _jobs.get()
        try:
            if job is None:
                return
            if _stop.is_set():
                count("stopped_at_shutdown")
                continue
            _repair(*job)
        except Exception as exc:
            count("maintenance_failed")
            log(f"feedback maintenance skipped ({type(exc).__name__})")
        finally:
            with _lock:
                _pending.discard(job)
            _jobs.task_done()


def feedback(viewer, ids=(), before_id=None):
    """Use only hints from the server's action or successfully booked legacy ids."""
    global _worker
    try:
        if _stop.is_set() or not SWITCH.is_file():
            return
        if before_id:
            from . import intuition

            action = intuition.experience_for_before(viewer, before_id)
            if action:
                ids = (action.data.get("before") or {}).get("shown", [])
        with _lock:
            if _stop.is_set():
                return
            for oid in ids:
                job = oid, viewer
                if job in _pending:
                    count("already_pending")
                    continue
                if _jobs.full():
                    count("queue_full")
                    continue
                _jobs.put_nowait(job)
                _pending.add(job)
            if _pending and not (_worker and _worker.is_alive()):
                _worker = threading.Thread(target=_work, daemon=True, name="feedback-maintenance")
                _worker.start()
    except Exception as exc:
        count("queue_unavailable")
        log(f"feedback maintenance unavailable ({type(exc).__name__})")
