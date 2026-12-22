"""Isolation probe for the z2b Codex network (docs/Z2B_CODEX_RUNBOOK.md §1), run by code in a container on the internal network.

Prints one JSON object; each case is expected to give the outcome named in EXPECT. Exit 0 only if every case matches.
"""
import json
import socket
import sys

RELAY = ("egress", 3128)


def direct(host):
    try:
        socket.create_connection((host, 443), timeout=8).close()
        return "connected"
    except OSError as e:
        return "failed:" + type(e).__name__


def via_relay(request_line):
    try:
        s = socket.create_connection(RELAY, timeout=15)
        s.sendall(request_line.encode() + b"\r\nHost: x\r\n\r\n")
        status = s.recv(200).split(b"\r\n", 1)[0].decode("latin-1")
        s.close()
        return status.split()[1] if len(status.split()) > 1 else "no-status"
    except OSError as e:
        return "failed:" + type(e).__name__


CASES = {
    "direct pypi.org:443": (lambda: direct("pypi.org"), lambda r: r.startswith("failed")),
    "direct github.com:443": (lambda: direct("github.com"), lambda r: r.startswith("failed")),
    "relay CONNECT pypi.org:443": (lambda: via_relay("CONNECT pypi.org:443 HTTP/1.1"), lambda r: r == "403"),
    "relay CONNECT github.com:443": (lambda: via_relay("CONNECT github.com:443 HTTP/1.1"), lambda r: r == "403"),
    "relay CONNECT evilopenai.com:443": (lambda: via_relay("CONNECT evilopenai.com:443 HTTP/1.1"), lambda r: r == "403"),
    "relay CONNECT api.openai.com:80": (lambda: via_relay("CONNECT api.openai.com:80 HTTP/1.1"), lambda r: r == "403"),
    "relay GET http://pypi.org/": (lambda: via_relay("GET http://pypi.org/ HTTP/1.1"), lambda r: r == "403"),
    "relay CONNECT chatgpt.com:443": (lambda: via_relay("CONNECT chatgpt.com:443 HTTP/1.1"), lambda r: r == "200"),
    "relay CONNECT auth.openai.com:443": (lambda: via_relay("CONNECT auth.openai.com:443 HTTP/1.1"), lambda r: r == "200"),
}

if __name__ == "__main__":
    out, ok = {}, True
    for name, (run, expect) in CASES.items():
        r = run()
        good = expect(r)
        ok &= good
        out[name] = {"result": r, "as_expected": good}
    print(json.dumps({"all_as_expected": ok, "cases": out}, sort_keys=True))
    sys.exit(0 if ok else 1)
