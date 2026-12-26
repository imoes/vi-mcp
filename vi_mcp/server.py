"""MCP over Streamable HTTP — ONE process, many sessions.

Endpoint `/mcp` (MCP specification "Streamable HTTP", https://modelcontextprotocol.io/specification/2025-03-26/basic/transports):
  POST   JSON-RPC message or batch → answer as application/json (no SSE needed, the VI does not stream);
         only notifications/responses → 202 without content.
  GET    405 — the server sends nothing on its own.
  DELETE ends the session (conversation is saved, state `beendet`).
Session: `initialize` assigns `Mcp-Session-Id`; every further request needs it (missing → 400, unknown → 404).
Protection: bearer token per instance (401 without/with wrong token), Origin check against DNS rebinding (403),
bind 127.0.0.1 by default; several addresses possible (e.g. additionally the gateway of a Docker network through
which a reverse proxy in a container connects) — all share the same process, the same memory.
Additionally `GET /health` without authentication (old name `/gesund` still answered): only "ok" + version, for systemd/monitoring.
0.36.0: the same handler also on a local Unix socket (Linux, config `socket` or $VI_MCP_SOCKET) for `vi-mcp stdio`: there the kernel
names the connecting user (SO_PEERCRED) and config `lokal` maps the user to an instance — no token. Unlisted users get 403 with the reason.
"""
from __future__ import annotations

import json
import os
import signal
import socket
import socketserver
import struct
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import __version__
from . import memory as g
from . import anonymize, index, on_demand, intuition, config, plugins, reflexes, main_loop, scorer, self_model, session, usage_stats, tools
from . import log_output
from .log_output import log

PROTOCOL_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")
MAX_BODY = 8 * 1024 * 1024
SERVER_NAME = "vi-mcp"
#: 0.70.4: a vendor method, not MCP. What `questions.deliver` would show this conversation now, unmarked (docs/PUSH.md). A request
#: that carries only this method is a poll, not work: it neither keeps the workstation awake (sleep_cycle.touch) nor the session alive.
PENDING = "vi/pending"


def _answer(mid, result) -> dict:
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def _error(mid, code: int, text: str) -> dict:
    return {"jsonrpc": "2.0", "id": mid, "error": {"code": code, "message": text}}


def process(msg: dict, s: session.Session | None, inst: config.Instance) -> dict | None:
    """One JSON-RPC message on behalf of a session. None = no answer (notification)."""
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
        return _error(None, -32600, "invalid request: JSON-RPC 2.0 expected")
    method, mid, params = msg.get("method"), msg.get("id"), msg.get("params") or {}
    if method is None:
        return None  # the client's response to a server request — the VI makes none
    if mid is None:
        return None  # notification (e.g. notifications/initialized)
    with session.on_behalf(s):
        try:
            if method == "ping":
                return _answer(mid, {})
            if method == "tools/list":
                listed = tools.listing(inst.name)
                if s is not None and s.wake:  # 0.87.0: a wake run sees only the reading tools
                    from . import wake
                    listed = [t for t in listed if t.get("name") in wake.WAKE_TOOLS]
                return _answer(mid, {"tools": listed})
            if method == PENDING:  # 0.70.4: the push channel of `vi-mcp stdio --channel` asks; nothing is marked delivered
                from . import questions
                return _answer(mid, {"items": questions.pending(inst.name)})
            if method == "tools/call":
                name = params.get("name", "")
                if not tools.known(name):
                    return _error(mid, -32602, f"unknown tool: {name}")
                t0 = time.monotonic()
                client = s.client if s else None
                public = tools.api_en.canonical_name(name)  # statistics uniformly under the public (English) name
                if s is not None and s.wake:  # 0.87.0: read-only, enforced here and not only by the client's tool list
                    from . import wake
                    why = wake.allowed(public, params.get("arguments") or {})
                    if why:
                        usage_stats.record(inst.name, client, public, "rejected", 0)
                        return _answer(mid, {"content": [{"type": "text", "text": f"rejected: {why}"}], "isError": True})
                ms = lambda: int((time.monotonic() - t0) * 1000)  # noqa: E731
                try:
                    text = tools.call_tool(name, params.get("arguments") or {}, inst.name, inst.reflexes, inst.release,
                                          inst.family or (s.family if s else None),  # the operator's declaration wins over the client's
                                          import_permission=inst.importer)  # 0.69.0: the documentation import access
                    usage_stats.record(inst.name, client, public, "ok", ms(), text)
                    pics = [{"type": "image", "data": data, "mimeType": mime} for mime, data in getattr(text, "images", [])]  # 0.35.0
                    return _answer(mid, {"content": [{"type": "text", "text": str(text)}, *pics], "isError": False})
                except tools.Rejected as e:
                    usage_stats.record(inst.name, client, public, "rejected", ms())
                    return _answer(mid, {"content": [{"type": "text", "text": f"rejected: {e}"}], "isError": True})
                except Exception as e:  # noqa: BLE001 — tool error, named to the client
                    log(f"{name} failed after {ms()} ms: {type(e).__name__}: {e}")
                    usage_stats.record(inst.name, client, public, "error", ms())
                    return _answer(mid, {"content": [{"type": "text", "text": f"{name}: {type(e).__name__}: {e}"}], "isError": True})
            return _error(mid, -32601, f"unknown method: {method}")
        except Exception as e:  # noqa: BLE001
            log(f"internal error in {method}: {type(e).__name__}: {e}")
            return _error(mid, -32603, f"internal error: {type(e).__name__}: {e}")


def project_name(cwd) -> str | None:
    """0.24.0: the last component of the client's working directory names the project (the hook sends clientInfo.cwd). Only the name,
    never the path; at most 80 characters of [A-Za-z0-9._-]."""
    if not isinstance(cwd, str) or not cwd.strip():
        return None
    import re
    name = re.sub(r"[^A-Za-z0-9._-]", "_", cwd.rstrip("/\\").replace("\\", "/").rsplit("/", 1)[-1])[:80]
    return name or None


#: 0.34.0: model family of well-known MCP clients, recognised from clientInfo.name (prefix). Anything else must announce itself with the
#: header X-VI-Family (vi-mcp setup writes it) or is declared by the operator (vi-mcp family) — otherwise the instance is its own line.
KNOWN_CLIENT_FAMILIES = (("claude", "claude"), ("codex", "gpt"))


def client_family(announced: str | None, client_name: str | None) -> tuple[str | None, str | None]:
    """(family, source): the client's own announcement (header X-VI-Family) first, then a known client name; (None, None) if neither."""
    a = "".join(c for c in (announced or "").strip().lower() if c.isalnum() or c in "-_.")[:40]
    if a:
        return a, "header"
    n = (client_name or "").strip().lower()
    for prefix, fam in KNOWN_CLIENT_FAMILIES:
        if n.startswith(prefix):
            return fam, "client"
    return None, None


def _initialize(msg: dict, inst: config.Instance, announced: str | None = None, wake_nonce: str | None = None) -> tuple[dict, session.Session]:
    params = msg.get("params") or {}
    from . import wake
    question = wake.attach(wake_nonce, inst.name) if wake_nonce else None  # 0.87.0: raises wake.Refused, the caller answers 403
    requested = params.get("protocolVersion")
    version = requested if requested in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0]
    ci = params.get("clientInfo") or {}
    client = f"{ci.get('name', '?')} {ci.get('version', '')}".strip()
    family, source = client_family(announced, ci.get("name"))
    s = session.begin(inst.name, client, project_name(ci.get("cwd")), family=family, family_source=source)
    s.wake = question
    registered = wake.register(s.serial, inst.name, client, ci.get("claude_session"), ci.get("wake_host")) if not question else False
    log(f"session {s.serial} started: instance {inst.name}, client {client}, protocol {version}"
        + (f", family {family} ({source})" if family else "") + (f", wake run for {question} (read-only)" if question else "")
        + (", registered for wake" if registered else ""))
    return _answer(msg.get("id"), {
        "protocolVersion": version, "capabilities": {"tools": {"listChanged": False}},
        "serverInfo": {"name": SERVER_NAME, "version": __version__},
        "instructions": _instructions(inst, s)}), s


#: 0.70.6: Claude Code cuts server instructions at 4,096 characters and shows only what comes before the cut
#: (code.claude.com/docs/en/mcp.md); the rest of the budget after the fixed parts goes to the memory index, and the parts that matter most
#: come first: who you are, the core rules, the index of requirements. tests/test_instructions_budget.py holds the total.
INSTRUCTIONS_BUDGET = 4000


def _instructions(inst: config.Instance, s) -> str:
    head = (f"VI memory, conversation {s.serial}, instance {inst.name} — other sessions ask you with vi_ask(to=\"{inst.name}#{s.serial}\"). "
            "Report vi_before before an action and vi_after afterwards.\n")
    fixed = [head, tools.RULES + "\n"]
    if inst.name == config.OPEN:
        fixed.append(tools.RULES_WITHOUT_TOKEN + "\n")
    # 0.70.6: the tail never eats the index (live 19.11.2026: the [Self] line of ~900 characters left the index 280 and was itself cut
    # mid-sentence) — each tail part is capped with the tool that shows it whole, the index keeps at least INDEX_FLOOR
    tail = [_capped(x, TAIL_MAX, more) for x, more in ((_training_notice(), "vi_model"), (self_model.hint(), "vi_self"),
                                                        (_network_notice(), "vi_net_status")) if x]
    # 0.73.0: the philosophies bound to this instance or its project's index, early (after the rules), in their compact form — the full
    # checked prose comes with the first prompt. Room is made in this order: the training notice yields (a pointer to vi_model stays),
    # then the index goes below its floor, never under PHIL_INDEX_MIN.
    floor = INDEX_FLOOR
    phil = _philosophy_block(inst.name, getattr(s, "project", None))
    if phil:
        fixed.append(phil + "\n")
        over = sum(len(x) for x in fixed) + sum(len(x) + 1 for x in tail) + floor + INDEX_SLACK - INSTRUCTIONS_BUDGET
        if over > 0 and tail and tail[0].startswith("[Training]"):
            tail[0] = "[Training] the hint router's state: vi_model"
            over = sum(len(x) for x in fixed) + sum(len(x) + 1 for x in tail) + floor + INDEX_SLACK - INSTRUCTIONS_BUDGET
        if over > 0:
            floor = max(PHIL_INDEX_MIN, floor - over)
    used = sum(len(x) for x in fixed) + sum(len(x) + 1 for x in tail)
    ix = index.text(inst.name, max_chars=max(floor, min(index.MAX_CHARS, INSTRUCTIONS_BUDGET - used - INDEX_SLACK)))
    out = "".join(fixed) + (ix + "\n" if ix else "") + "\n".join(tail)
    if len(out) > INSTRUCTIONS_BUDGET:  # never silent: what is cut is named
        out = out[:INSTRUCTIONS_BUDGET - 60].rstrip() + " … (cut at the client limit — vi_capabilities)"
    return out


TAIL_MAX, INDEX_FLOOR, INDEX_SLACK = 280, 900, 120  # core ~2,300 + index >= 900 + tail <= 3 x 280 stays under the budget


def _capped(text: str, n: int, more: str) -> str:
    text = text.strip()
    return text if len(text) <= n else text[:n - len(more) - 12].rsplit(" ", 1)[0] + f" … (whole: {more})"


PHIL_INDEX_MIN = 600  # 0.73.0: with a bound philosophy the index may shrink to this, not further


def _philosophy_block(instance: str, project: str | None) -> str:
    from . import indexes, philosophy
    try:
        return philosophy.instruction_block(instance, indexes.from_project(project) if project else None, compact=True)
    except Exception as e:  # noqa: BLE001 — a broken binding must never cost the initialize; named in the log
        log(f"philosophy block left out: {type(e).__name__}: {e}")
        return ""


def _training_notice() -> str:
    from . import learning
    try:
        return learning.training_notice()
    except Exception:  # noqa: BLE001 — a broken model object must never cost the initialize
        return ""



HEALTH_PATHS = ("/health", "/gesund")  # 0.59.1: English name first; the old one stays valid

class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64  # Python's default of 5 is too small for many simultaneous clients

    def server_bind(self):
        # IP_FREEBIND: bind to an address that does not exist (yet) — e.g. the Docker gateway at boot,
        # before the network is created. Linux; without the option, it binds normally.
        if hasattr(socket, "IP_FREEBIND"):
            try:
                self.socket.setsockopt(socket.IPPROTO_IP, socket.IP_FREEBIND, 1)
            except OSError:
                pass
        super().server_bind()

    def handle_error(self, request, client_address):
        # a client that hangs up mid-request is not a server error; no traceback in the log for it (0.28.1)
        if isinstance(sys.exc_info()[1], (ConnectionResetError, ConnectionAbortedError, BrokenPipeError)):
            return
        super().handle_error(request, client_address)


# 0.38.2: only where the platform has Unix sockets. On Windows socketserver has no UnixStreamServer, and defining the class at import
# time broke `import vi_mcp.server` there — the MSI's server check failed and the installation rolled back (0.36.0–0.38.1).
LocalServer = None
if hasattr(socketserver, "UnixStreamServer"):
    class LocalServer(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
        """0.36.0: HTTP on a Unix socket; who connects is told by the kernel, not by a token. Mode 0666: everyone may knock, only users in
        config `lokal` get in (Handler._check)."""
        daemon_threads = True
        request_queue_size = 64
        local = True

        def __init__(self, path: str, handler):
            p = Path(path)
            if p.is_socket():
                p.unlink()  # left over from a crash; a running second server would hold the port and fail before this
            super().__init__(path, handler)
            os.chmod(path, 0o666)

        def get_request(self):
            conn, _ = self.socket.accept()
            return conn, ("local", 0)  # BaseHTTPRequestHandler logs client_address[0]

        def server_close(self):
            super().server_close()
            try:
                Path(self.server_address).unlink()
            except OSError:
                pass

        handle_error = Server.handle_error


def peer_user(conn) -> str:
    """Name of the local user at the other end of a Unix socket (SO_PEERCRED; Linux)."""
    _pid, uid, _gid = struct.unpack("3i", conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i")))
    try:
        import pwd
        return pwd.getpwuid(uid).pw_name
    except (KeyError, ImportError):
        return f"uid{uid}"


class Handler(BaseHTTPRequestHandler):
    k: config.Config  # set by the server
    protocol_version = "HTTP/1.1"
    server_version = f"vi-mcp/{__version__}"

    def log_message(self, fmt, *args):  # access log only on errors (see _send)
        pass

    def _send(self, code: int, req_body: dict | list | str | None = None, header: dict | None = None) -> None:
        data = b"" if req_body is None else (req_body.encode() if isinstance(req_body, str) else json.dumps(req_body, ensure_ascii=False).encode())
        self.send_response(code)
        if req_body is not None:
            self.send_header("Content-Type", "text/plain; charset=utf-8" if isinstance(req_body, str) else "application/json")
        self.send_header("Content-Length", str(len(data)))
        for k, v in (header or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if data:
            self.wfile.write(data)
        if code >= 400:
            fwd = self.headers.get("X-Forwarded-For")
            from_ = self.client_address[0] + (f" for {fwd}" if fwd else "")
            log(f"{self.command} {self.path} → {code} ({from_}): {req_body if isinstance(req_body, str) else ''}"[:300])

    def _check(self) -> config.Instance | None:
        if getattr(self.server, "local", False):  # 0.36.0: local socket — the kernel names the user, no token
            user = peer_user(self.connection)
            name = self.k.local.get(user)
            inst = self.k.instances.get(name or "")
            if not inst:
                self._send(403, f"local user {user} has no instance on this socket" + (f" (instance {name!r} unknown)" if name else "")
                           + f" — an administrator allows it with: vi-mcp local {user} INSTANCE")
                return None
            return inst
        origin = self.headers.get("Origin")
        if origin and not any(origin == o or origin.startswith(o + ":") for o in self.k.origins):
            self._send(403, f"Origin {origin} not allowed")
            return None
        auth = self.headers.get("Authorization") or ""
        inst = self.k.instance_for(auth[7:].strip() if auth.lower().startswith("bearer ") else None)
        if not inst:
            self._send(401, "bearer token missing or wrong", {"WWW-Authenticate": 'Bearer realm="vi-mcp"'})
            return None
        return inst

    def do_GET(self):
        if self.path in HEALTH_PATHS:  # 0.59.1: /health, the German /gesund stays for monitors and older installers
            self._send(200, f"ok vi-mcp {__version__}\n")
        elif self.k.web and (self.path == "/web" or self.path.startswith(("/web/", "/web?"))):  # 0.46.0: read-only web page
            from . import web
            try:
                code, ctype, data, header = web.handle(self.path, self.client_address[0] if not self.headers.get("X-Forwarded-For")
                                                       else self.headers["X-Forwarded-For"].split(",")[0].strip(), self.k.web_base)
            except Exception as ex:  # noqa: BLE001 — a page error must not take the server down
                log(f"web {self.path}: {type(ex).__name__}: {ex}")
                code, ctype, data, header = 500, "text/plain; charset=utf-8", b"internal error (named in the server log)", {}
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            for hk, hv in header.items():
                self.send_header(hk, hv)
            self.end_headers()
            self.wfile.write(data)
        elif self.k.web_internal and (self.path == "/intern" or self.path.startswith(("/intern/", "/intern?"))):  # 0.62.0
            self._internal("GET", b"")
        elif self.k.plugins and (self.path == plugins.ROUTE or self.path.startswith((plugins.ROUTE + "/", plugins.ROUTE + "?"))):
            try:  # 0.71.0: the client integration (hooks, Claude Code plugin) — public files, the token is never read here
                code, ctype, data, header = plugins.handle(self.path, self.k.public_url, self.headers)
            except Exception as ex:  # noqa: BLE001 — a missing hook file must not take the server down
                log(f"plugins {self.path.split('?')[0]}: {type(ex).__name__}: {ex}")
                code, ctype, data, header = 500, "text/plain; charset=utf-8", b"internal error (named in the server log)", {}
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            for hk, hv in header.items():
                self.send_header(hk, hv)
            self.end_headers()
            self.wfile.write(data)
        elif self.path.rstrip("/") == "/mcp":
            self._send(405, "GET is not supported: the server sends nothing on its own", {"Allow": "POST, DELETE"})
        else:
            self._send(404, "only /mcp, /health" + (" and /web" if self.k.web else "") + (" and /intern" if self.k.web_internal else "")
                       + (" and /plugins" if self.k.plugins else ""))

    def _internal(self, method: str, body: bytes) -> None:
        """0.62.0: the internal knowledge search (web_internal.py) — its own sign-in, never the bearer token of /mcp."""
        from . import web_internal
        client = self.client_address[0] if not self.headers.get("X-Forwarded-For") else self.headers["X-Forwarded-For"].split(",")[0].strip()
        try:
            code, ctype, data, header = web_internal.handle(method, self.path, self.headers, body, client, self.k)
        except Exception as ex:  # noqa: BLE001 — a page error must not take the server down
            log(f"intern {self.path.split('?')[0]}: {type(ex).__name__}: {ex}")
            code, ctype, data, header = 500, "text/plain; charset=utf-8", b"internal error (named in the server log)", {}
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        for hk, hv in header.items():
            self.send_header(hk, hv)
        self.end_headers()
        self.wfile.write(data)

    def do_DELETE(self):
        if self.path.rstrip("/") != "/mcp":
            return self._send(404, "only /mcp")
        inst = self._check()
        if not inst:
            return
        sid = self.headers.get("Mcp-Session-Id")
        s = session.find_without_touching(sid or "")
        if not s or s.instance != inst.name:
            return self._send(404, "session unknown")
        session.finish(s.id, "ended")
        log(f"session {s.serial} ended (DELETE)")
        self._send(204)

    def _signal(self):
        """Signal of the user from the hook: correction or grade, never their text. Deliberately not an MCP tool.
        0.71.0: art=feedback_asked — the hook reports that it asked the agent to rate the hints of these actions (before_ids), so ask
        rate and answer rate are measurable per experience (data.feedback_asked). Any instance may report it for its OWN session."""
        inst = self._check()
        if not inst:
            return
        length = int(self.headers.get("Content-Length") or 0)
        if not 0 < length <= 4096:
            return self._send(400, "body missing or too large")
        try:
            d = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return self._send(400, "not JSON")
        if not isinstance(d, dict):
            return self._send(400, "not a JSON object")
        s = session.find_without_touching(d.get("mcp_session_id") or "")
        if d.get("art") == "turn":  # 0.87.0: the hook reports its session's turn state for the wake dispatcher — its OWN session only
            from . import wake
            if not s or s.instance != inst.name:
                return self._send(404, "session unknown")
            try:
                return self._send(200, {"registered": wake.turn(s.serial, str(d.get("state") or ""))})
            except wake.Refused as e:
                return self._send(400, str(e))
        if d.get("art") == "feedback_asked":
            ids = d.get("before_ids")
            if not s or s.instance != inst.name:
                return self._send(404, "session unknown")
            if not isinstance(ids, list) or not ids or len(ids) > 20 or not all(isinstance(x, str) and 0 < len(x) <= 64 for x in ids):
                return self._send(400, "before_ids must be 1–20 ids")
            marked = intuition.mark_feedback_asked(inst.name, ids)
            return self._send(200, {"marked": marked, "unknown": len(ids) - marked})
        if not inst.human:
            return self._send(403, f"instance {inst.name} may not report signals")
        if not s:
            return self._send(404, "session unknown")
        kind, grade = d.get("art"), d.get("note")
        if kind == "korrektur":
            s.signals.append({"zeit": g.now(), "art": "korrektur"})
        elif kind == "note" and isinstance(grade, (int, float)) and not isinstance(grade, bool) and 0 <= grade <= 1:
            s.signals.append({"zeit": g.now(), "art": "note", "note": grade})
            with session.on_behalf(s):
                scorer.human(s.serial, s.instance, float(grade))
        else:
            return self._send(400, "art must be korrektur or note (0–1)")
        self._send(204)

    def _wake(self):
        """0.87.0: the local wake dispatcher (vi-mcp wake serve) — due, claim, answer, report (wake.handle). Deliberately not an MCP
        tool: no agent's tool list grows, and a grant's nonce never passes through a model."""
        from . import wake
        inst = self._check()
        if not inst:
            return
        length = int(self.headers.get("Content-Length") or 0)
        if not 0 < length <= 65536:
            return self._send(400, "body missing or too large")
        try:
            d = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return self._send(400, "not JSON")
        if not isinstance(d, dict):
            return self._send(400, "not a JSON object")
        try:
            return self._send(200, wake.handle(inst.name, d))
        except wake.Refused as e:
            return self._send(409, {"refused": str(e)})

    def do_POST(self):
        if self.path.rstrip("/") == "/signal":
            return self._signal()
        if self.path.rstrip("/") == "/wake":
            return self._wake()
        if self.k.web_internal and (self.path in ("/intern/login", "/intern/logout")
                                    or (self.path.startswith("/intern/o/") and self.path.endswith("/gold"))):  # 0.62.0: forms, at most 4 KB
            n = int(self.headers.get("Content-Length") or 0)
            if n > 4096:
                return self._send(413, "form too large")
            return self._internal("POST", self.rfile.read(n) if n > 0 else b"")
        if self.path.rstrip("/") != "/mcp":
            return self._send(404, "only /mcp, /signal and /wake")
        from . import sleep_cycle
        inst = self._check()
        if not inst:
            return
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > MAX_BODY:
            return self._send(413 if length > MAX_BODY else 400, f"Content-Length {length} (allowed 1–{MAX_BODY})")
        try:
            message = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            return self._send(400, _error(None, -32700, f"not JSON: {e}"))
        stack = message if isinstance(message, list) else [message]
        if not stack:
            return self._send(400, _error(None, -32600, "empty batch"))
        poll = all(isinstance(m, dict) and m.get("method") == PENDING for m in stack)
        if not poll:  # 0.70.4: since the push channel polls, the touch comes after the body is read (and authorised)
            sleep_cycle.touch()  # 0.62.0: an AI is working with the memory — a workstation does not sleep under its feet
        sid = self.headers.get("Mcp-Session-Id")
        init = [m for m in stack if isinstance(m, dict) and m.get("method") == "initialize"]
        if init:
            if len(stack) != 1:
                return self._send(400, _error(None, -32600, "initialize must come alone"))
            from . import wake
            try:
                answer, s = _initialize(init[0], inst, self.headers.get("X-VI-Family"), self.headers.get("X-VI-Wake"))
            except wake.Refused as e:
                return self._send(403, _error(init[0].get("id"), -32001, str(e)))
            return self._send(200, answer, {"Mcp-Session-Id": s.id})
        if not sid:
            return self._send(400, _error(None, -32600, "header Mcp-Session-Id missing — initialize first"))
        s = session.find_without_touching(sid) if poll else session.find(sid)
        if not s or s.instance != inst.name:
            return self._send(404, _error(None, -32001, "session unknown or ended — initialize again"))
        answers = [a for a in (process(m, s, inst) for m in stack) if a is not None]
        if not answers:
            return self._send(202)
        self._send(200, answers if isinstance(message, list) else answers[0], {"Mcp-Session-Id": s.id})


def _network_notice() -> str:
    """0.47.0: the public networks this server takes part in — the AI tells the user and switches off on request."""
    try:
        from . import p2p
        return p2p.notice()
    except Exception:  # noqa: BLE001 — a notice must never break initialize
        return ""


def _db_label(target) -> str:
    from . import db as dbmod
    return f"PostgreSQL {dbmod.redact(target)}" if dbmod.is_url(target) else str(target)


def build(k: config.Config) -> list[Server]:
    """One memory, one loop — one HTTP server per bind address, all in the same process."""
    if not k.instances:
        raise SystemExit(f"no instance configured ({config.fpath()}) — first: vi-mcp instance <name>")
    from . import company_adapter
    company_adapter.start_background()
    log_output.open_for_threads()  # 0.84.1: a stop closed stderr to background threads; a new start opens it again
    g.open_db(k.db)
    intuition.ttl_per_tool.clear()
    intuition.ttl_per_tool.update(k.ttl)
    n = len(reflexes.load_all())
    self_model.core()  # create the self if new (version 1 from the project rules)
    from . import logic  # 0.69.7: clingo from the logic layer's own directory on sys.path for the whole process (philosophy needs it too)
    if not logic.available():
        log(f"logic layer off: {logic.unavailable_reason()} — sudo vi-mcp logic install")
    from . import knowledge_skills  # 0.69.4: the initial skills (clingo, finetune, philosophy) into this memory — every AI inherits them
    log(f"initial skills: {knowledge_skills.ensure()}")
    from . import archive, p2p, reviewer, reflection, vector
    archive.DAYS.update(k.archive_days)
    p2p.config = k.p2p
    p2p.service_instances = frozenset(k.instances)  # 0.66.1: vi_net_status names a network nobody set up
    anonymize.configure(k.p2p)
    reviewer.prompt_path = Path(k.reviewer_prompt) if k.reviewer_prompt else None
    vector.config = k.embed
    vector.rerank_config = k.rerank
    intuition.HOLD_BACK = k.hold_back  # 0.61.0
    intuition.ORDER_SHUFFLE = k.order_shuffle  # Z7g (0.74.0)
    intuition.WITHHOLD = k.withhold  # Z19 Phase 1 (0.86.0)
    if k.withhold:
        log(f"Z19 Phase 1: per-hint withholding on, probability {k.withhold}")
    intuition.MACHINE_HINTS_OFF_FOR = frozenset(k.machine_hints_off_for)  # Z7k (0.84.0)
    from . import anchor
    anchor.MODE, anchor.SHARE = k.search_anchor, k.search_anchor_share  # 0.72.0
    from . import wake
    wake.MODE = k.wake  # 0.87.0 (A2: off by default, the effective state in the log and in vi_stats)
    log(wake.line())
    from . import infra_labels
    infra_labels.MODE, infra_labels.EXCLUDE = k.router_infra_exclusion, k.router_infra_classes  # 0.74.0
    from . import inventory_shadow  # Z13 stage A: the inventory rule path beside vi_recall, only logged
    inventory_shadow.MODE, inventory_shadow.DAILY_MAX, inventory_shadow.SHARE = ("shadow" if k.inventory_rules == "shadow" else "off",
                                                                                 k.inventory_rules_daily_max, k.inventory_rules_share)
    if k.inventory_rules != "auto":  # under auto the shadow does not run, and its line would call the config "off"
        log(inventory_shadow.line().strip())
    from . import inventory_auto  # Z13 stage C: the rule answer first, only with the pinned model (the check runs now, named in the line)
    inventory_auto.MODE, inventory_auto.MODEL = ("auto" if k.inventory_rules == "auto" else "off"), k.inventory_model
    log(inventory_auto.head())
    from . import inventory_logic  # VI logic path: vi_machine ask.inventory, off until the Z13 gate
    inventory_logic.MODE, inventory_logic.TRANSLATOR = k.logic_path, k.logic_translator
    log(inventory_logic.line().strip())
    anchor.record_mode()
    log(anchor.line().strip())  # the switch and its gate at every start: "gate passed, switch still off" is not forgotten
    guard = intuition.order_guard()  # Z7g: a tripped guardrail keeps the shuffle off across restarts, and says so
    log(f"hint-order shuffle (Z7g): share {intuition.ORDER_SHUFFLE:g}" + (f" — stopped by the guardrail since {str(guard.get('at'))[:16]}" if guard else ""))
    intuition.NUDGE_OFF = k.feedback_nudge_off  # 0.68.0
    from . import use_rate
    use_rate.SHARE = k.use_rate_share  # Z7
    from . import gate  # Z7i (L2): the abstention gate, off by default
    gate.STAGE, gate.SHARE, gate.TAU = k.gate_stage, k.gate_share, k.gate_tau
    log(gate.head())
    from . import feedback_log  # PREREG_FEEDBACK_TRAINING step 2: the append-only training form, on by default
    feedback_log.DAYS = k.feedback_log_days
    if k.feedback_log == "on":
        feedback_log.enable()
    log(f"feedback log ({feedback_log.SCHEMA}): {k.feedback_log}, retention {feedback_log.DAYS} d")
    reflection.config = k.llm
    handler = type("KHandler", (Handler,), {"k": k})
    srvs = [Server((addr, k.port), handler) for addr in k.bind]
    addresses = ", ".join(f"http://{s.server_address[0]}:{s.server_address[1]}/mcp" for s in srvs)
    if k.socket:  # 0.36.0
        if sys.platform != "linux" or not hasattr(socket, "SO_PEERCRED") or LocalServer is None:
            log(f"local socket {k.socket} not opened: it needs Linux (the user is taken from SO_PEERCRED)")
        else:
            try:
                srvs.append(LocalServer(k.socket, handler))
                addresses += f", local socket {k.socket} (users: {', '.join(f'{u}→{i}' for u, i in sorted(k.local.items())) or 'none allowed yet'})"
            except OSError as e:  # HTTP keeps working; the reason is named, the socket is not silently missing
                log(f"local socket {k.socket} not opened: {e} — HTTP is unaffected, vi-mcp stdio will not reach this service")
    log(f"vi-mcp {__version__} on {addresses} · memory {_db_label(k.db)} · {n} reflexes · "
        f"instances {', '.join(sorted(k.instances))} · loop every {main_loop.LOOP_S} s")
    return srvs


#: 0.84.1: seconds the stop waits in all for the loop and the on-demand training to end — well below systemd's TimeoutStopSec=30
#: (deploy/vi-mcp.service), so that the conversations are still saved and the database closed before a KILL.
JOIN_S = 10.0


def finish(srvs) -> None:
    """Stop in this order: halt the background loops and wait for them (at most JOIN_S), save the open conversations, write the last
    line, close stderr to the background threads, close the database. 0.84.1: before, the database was closed while the on-demand thread
    still ran, and a daemon thread writing to stderr during the interpreter's shutdown aborted the process (SIGABRT, core dump)."""
    from . import company_adapter
    deadline = time.monotonic() + JOIN_S
    company_adapter.stop_background()
    main_loop.stop_background()
    on_demand.stop_background()
    waited = {"loop": main_loop.join(deadline), "on-demand training": on_demand.join(deadline),
              "feedback maintenance": company_adapter.join(deadline)}
    n = session.end_all("interrupted")
    me = threading.current_thread()
    alive = sorted(t.name for t in threading.enumerate() if t is not me and t.is_alive() and t.daemon)
    late = [k for k, ended in waited.items() if not ended]
    log(f"stopped; {n} open conversation(s) saved as unterbrochen"
        + (f"; not ended after {JOIN_S:g} s: {', '.join(late)}" if late else "")
        + (f"; background threads still running: {', '.join(alive)} — their log lines are held back from now on" if alive else ""))
    log_output.close_for_threads()
    g.close_db()


#: 0.71.2: BLAS threads per call. Many requests run at once and numpy releases the GIL in a matrix product, so the parallelism comes
#: from the requests; a multi-threaded BLAS (OpenBLAS in pip's numpy) split every search over all cores and its idle workers spun —
#: measured 24.11.2026, 8 concurrent callers, 1,600 products over a 109,077 x 1024 matrix on 32 cores: 32 threads 17.5 s and 482 CPU
#: seconds, 1 thread 5.0 s and 39 CPU seconds. Debian's numpy uses the single-threaded reference BLAS, where this changes nothing.
BLAS_THREADS = 1


def limit_blas() -> str:
    """Limit the BLAS of this process to BLAS_THREADS (threadpoolctl, a dependency of scikit-learn). Returns what was done, for the log."""
    try:
        from threadpoolctl import threadpool_info, threadpool_limits
    except ImportError as e:
        return f"BLAS threads not limited: {e.name} missing"
    before = sorted({(i["internal_api"], i["num_threads"]) for i in threadpool_info() if i.get("user_api") == "blas"})
    threadpool_limits(limits=BLAS_THREADS, user_api="blas")
    return f"BLAS threads limited to {BLAS_THREADS}" + (f" (was {', '.join(f'{a} {n}' for a, n in before)})" if before else " (no BLAS pool found)")


def main() -> None:
    k = config.load()
    log(limit_blas())
    srvs = build(k)
    main_loop.launch()
    on_demand.launch()
    from . import doc_import  # 0.81.1: the import's index tables, built once for the pages already held
    doc_import.launch()
    from . import doc_triggers  # 0.81.1: the documentation vocabulary in the background, once a day
    doc_triggers.launch()
    for s in srvs[1:]:
        threading.Thread(target=s.serve_forever, name=f"http-{s.server_address if isinstance(s.server_address, str) else s.server_address[0]}", daemon=True).start()

    def _stop(*_a):
        def _all():
            for s in srvs:
                s.shutdown()
        threading.Thread(target=_all, daemon=True).start()

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)
    try:
        srvs[0].serve_forever()
    finally:
        for s in srvs:
            s.server_close()
        finish(srvs)
