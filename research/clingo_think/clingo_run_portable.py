"""(Portable copy of clingo_run.py for CT S1: the memory limit is skipped where `resource` does not exist.)
Run one model-written clingo program in a separate process and report what happened, as JSON on stdout.

The harness (ct_s0.py) calls this file as a subprocess with a wall-clock timeout and an address-space limit, because a
model-written program can ground for ever or eat the memory. It never runs Python from the program: only clingo's own language.

stdin: the program text.  argv[1]: the predicate to read (default "answer").  argv[2]: address-space limit in MB (default 2048).
stdout: {"status": "ok" | "unsat" | "error", "models": n (at most 3 counted), "answers": [...first model's answer/1 args...],
         "error": "first error lines"}"""
import json
try:
    import resource
except ImportError:  # Windows: no address-space limit, the wall-clock timeout of the caller still holds
    resource = None
import sys

PRED = sys.argv[1] if len(sys.argv) > 1 else "answer"
MB = int(sys.argv[2]) if len(sys.argv) > 2 else 2048
if resource is not None:
    resource.setrlimit(resource.RLIMIT_AS, (MB * 2**20, MB * 2**20))

import clingo  # noqa: E402  (after the limit, so its allocations count)

prog = sys.stdin.read()
msgs = []


def logger(_code, msg):
    msgs.append(msg.strip())


out = {"status": "ok", "models": 0, "answers": [], "error": ""}
try:
    ctl = clingo.Control(["--warn=none", "-n", "3"], logger=logger, message_limit=5)
    ctl.add("base", [], prog)
    ctl.ground([("base", [])])
    first = []

    def on_model(m):
        out["models"] += 1
        if out["models"] == 1:
            first.extend(s for s in m.symbols(atoms=True) if s.name == PRED and len(s.arguments) == 1)

    res = ctl.solve(on_model=on_model)
    if res.unsatisfiable:
        out["status"] = "unsat"
    out["answers"] = sorted({str(s.arguments[0]) for s in first})
except RuntimeError as e:
    out["status"] = "error"
    out["error"] = "\n".join((msgs or [str(e)])[:3])[:600]
print(json.dumps(out))
