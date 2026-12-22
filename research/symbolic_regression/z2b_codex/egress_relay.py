"""Egress relay for the z2b Codex container (docs/Z2B_CODEX_RUNBOOK.md §1).

Runs in its own sidecar container. Only the sidecar knows the upstream proxy (env UPSTREAM=host:port). The Codex container sits on an
--internal docker network whose only way out is this relay, reachable as egress:3128, so the agent never sees the upstream name.

Policy: only `CONNECT host:443` to a host equal to or ending in one of ALLOW is forwarded (the request line and headers are passed on
to the upstream proxy unchanged, then bytes are relayed both ways). Everything else gets 403 and is closed.
Log (stdout, one line per request): date -u, ALLOW or DENY, the requested host:port. Nothing else is logged.
"""
import os
import socket
import sys
import threading
import time

ALLOW = ("openai.com", "chatgpt.com")
LISTEN = ("", 3128)  # all interfaces of the sidecar


def log(verdict, target):
    print(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} {verdict} {target}", flush=True)


def allowed(target):
    host, _, port = target.rpartition(":")
    host = host.lower().strip("[]")
    return port == "443" and any(host == a or host.endswith("." + a) for a in ALLOW)


def pipe(a, b):
    try:
        while True:
            d = a.recv(65536)
            if not d:
                break
            b.sendall(d)
    except OSError:
        pass
    finally:
        for s in (a, b):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


def handle(c, upstream):
    try:
        c.settimeout(30)
        head = b""
        while b"\r\n\r\n" not in head and len(head) < 16384:
            d = c.recv(4096)
            if not d:
                return
            head += d
        first = head.split(b"\r\n", 1)[0].decode("latin-1")
        parts = first.split()
        target = parts[1] if len(parts) >= 2 else "?"
        if len(parts) < 3 or parts[0] != "CONNECT" or not allowed(target):
            log("DENY", target if parts and parts[0] == "CONNECT" else (parts[0] if parts else "?") + " (not CONNECT)")
            c.sendall(b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
            c.close()
            return
        log("ALLOW", target)
        u = socket.create_connection(upstream, timeout=30)
        u.sendall(head)
        c.settimeout(None)
        u.settimeout(None)
        threading.Thread(target=pipe, args=(u, c), daemon=True).start()
        pipe(c, u)
    except OSError:
        try:
            c.close()
        except OSError:
            pass


def main():
    host, _, port = os.environ["UPSTREAM"].rpartition(":")
    upstream = (host, int(port))
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(LISTEN)
    srv.listen(64)
    print(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} READY", flush=True)
    while True:
        c, _ = srv.accept()
        threading.Thread(target=handle, args=(c, upstream), daemon=True).start()


if __name__ == "__main__":
    sys.exit(main())
