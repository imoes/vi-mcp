"""Isolated Z7R-S grader. Standard library only, no project/config imports.

Run directly with TASKS.jsonl EMPTY_OUTPUT_DIRECTORY HTTPS_CHAT_URL.
The coordinator mounts only the blind payload and confines network egress.
"""
from __future__ import annotations

import hashlib
import http.client
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

RATER = "/models/Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf"
GRADING = "32ad4dca3c38b244b6d9522b565299241a583530d3c1759a6a22e73213f41002"
TIMEOUT = 120


class Oversize(Exception):
    pass


def strict(raw):
    def pairs(items):
        d = dict(items)
        if len(d) != len(items):
            raise ValueError("duplicate key")
        return d

    def reject(_):
        raise ValueError("nonfinite JSON")
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=reject)


def window(now=None):
    """Fixed winter window, conservatively end one hour earlier during summer."""
    now = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    end = 6 if 3 <= now.month <= 10 else 7
    if (now < datetime(2026, 12, 16, 16, tzinfo=timezone.utc) or
            now.hour < 16 and (now + timedelta(seconds=TIMEOUT + 60)).hour >= end):
        raise RuntimeError("outside research window or draining")


def post(url, payload):
    """Direct verified TLS, no proxy, redirect, automatic retry or credential forwarding."""
    window()
    u = urlsplit(url)
    if (u.scheme != "https" or not u.hostname or u.username is not None or u.query or
            u.fragment or not u.path.endswith(("/v1/chat/completions", "/v1/embeddings"))):
        raise ValueError("endpoint")
    con = http.client.HTTPSConnection(u.hostname, u.port, timeout=TIMEOUT)
    try:
        con.request("POST", u.path, json.dumps(payload).encode(), {"Content-Type": "application/json"})
        response = con.getresponse()
        raw = response.read(4_194_305)
        if response.status == 413 or (response.status == 400 and
                any(k in raw.lower() for k in (b"context_length", b"context size", b"exceed_context"))):
            raise Oversize()
        if response.status != 200 or len(raw) > 4_194_304:
            raise RuntimeError("transport or response size")
        return strict(raw)
    finally:
        con.close()


def validate(messages, limit):
    if (type(messages) is not list or len(messages) != 2 or
            any(set(m) != {"role", "content"} or m["role"] != r or type(m["content"]) is not str
                for m, r in zip(messages, ("system", "user"))) or
            hashlib.sha256(messages[0]["content"].encode()).hexdigest() != GRADING):
        raise ValueError("unexpected messages")
    data = strict(messages[1]["content"])
    if (set(data) != {"query", "passages"} or type(data["query"]) is not str or
            not 1 <= len(data["query"]) <= 250 or type(data["passages"]) is not list or
            not 4 <= len(data["passages"]) <= limit or
            any(type(x) is not str or not x.strip() for x in data["passages"])):
        raise ValueError("unexpected blind input")
    return len(data["passages"])


def chat(send, model, messages, *, generate=False, blind=False):
    """Only invalid output (and oversized blind batches) gets a second attempt."""
    count = None if generate else validate(messages, 20 if blind else 5)
    payload = {"model": model, "messages": messages, "temperature": 0, "stream": False,
               "chat_template_kwargs": {"enable_thinking": False},
               "response_format": {"type": "json_object"}}
    errors = []
    for _ in range(2):
        try:
            result = send(payload)
            if type(result) is not dict:
                raise ValueError("schema")
            if result.get("model", model) != model:
                raise RuntimeError("response model changed")
            choices = result.get("choices")
            if not isinstance(choices, list) or len(choices) != 1 or (
                    type(choices[0]) is not dict or choices[0].get("finish_reason") != "stop"):
                raise ValueError("incomplete")
            raw = choices[0]["message"]["content"]
            if type(raw) is not str:
                raise ValueError("schema")
            obj = strict(raw)
            json.dumps(obj, ensure_ascii=False).encode("utf-8")
            if type(obj) is not dict:
                raise ValueError("schema")
            if generate:
                if set(obj) != {"query", "evidence"} or any(type(v) is not str for v in obj.values()):
                    raise ValueError("schema")
            else:
                g = obj.get("grades")
                if (set(obj) != {"grades"} or type(g) is not list or len(g) != count or
                        any(type(x) is not int or not 0 <= x <= 3 for x in g)):
                    raise ValueError("schema")
            return obj, errors
        except Oversize:
            if not blind:
                raise
            errors.append("context")
        except (KeyError, ValueError, TypeError):
            errors.append("invalid")
    return None, errors


def run(tasks, out, url):
    """No other data paths. Complete rows survive interruption, no overwrite."""
    if (tasks.is_symlink() or out.is_symlink() or not out.is_dir() or any(out.iterdir())
            or not url.endswith("/v1/chat/completions")):
        raise ValueError("invalid job")
    used = set()
    with tasks.open("rb") as f, (out / "grades.jsonl").open("xb") as dest:
        for line in f:
            job = strict(line)
            if (set(job) != {"ticket", "messages"} or
                    not re.fullmatch("[0-9a-f]{32}", job["ticket"]) or job["ticket"] in used):
                raise ValueError("bad ticket")
            used.add(job["ticket"])
            value, errors = chat(lambda data: post(url, data), RATER, job["messages"], blind=True)
            record = {"ticket": job["ticket"], "task_sha": hashlib.sha256(line).hexdigest(),
                      "grades": value["grades"] if value else None, "errors": errors}
            dest.write((json.dumps(record) + "\n").encode())
            dest.flush()
            os.fsync(dest.fileno())
    if not used:
        raise ValueError("empty job")


if __name__ == "__main__":
    os.umask(0o077)
    try:
        args = sys.argv[1:]
        if len(args) != 3:
            raise ValueError("expected three arguments")
        run(Path(args[0]), Path(args[1]), args[2])
    except Exception as exc:
        sys.exit("blind batch stopped: " + type(exc).__name__)
