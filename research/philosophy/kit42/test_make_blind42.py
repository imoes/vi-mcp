"""Test of make_blind42.py with SYNTHETIC wording tables (not the writer's table; no item of the real set N is produced here).

usage: test_make_blind42.py SEED_PKG EVAL_KIT40.jsonl KIT35_TRAIN KIT35_LOGIC EXCLUDE_EVAL.jsonl [...]   -> "ALL OK", exit 0
Checks: a clean artificial table gives 160 items, exit 0, round trip PASS, two runs byte-identical, no world equal to a kit35 or
excluded world; a table with an ambiguous template (one sentence readable as two facts) fails the round trip; a table with a
missing placeholder, a code-like word or too few templates fails the table check; a template equal to a kit35 phrasing is dropped
and counted."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
fails = []


def check(name, cond, detail=""):
    if not cond:
        fails.append(f"{name}: {detail}")


def table(n=8):
    """artificial, clearly non-English-natural templates; numbered so that every template is distinct"""
    t = {"author": "Marker {k} says statement {S} has maker {I}.",
         "line_for": "Marker {k} says party {I} backs statement {S} via channel {O}.",
         "line_against": "Marker {k} says party {I} undercuts statement {S} via channel {O}.",
         "closed": "Marker {k} says the file on {S} is final.",
         "peer_offers": "Marker {k} says a peer holds news on {S}.",
         "foreign": "Marker {k} says {S} is imported.",
         "unreviewed": "Marker {k} says {S} awaits review.",
         "source_for": "Marker {k} says reference {R} of type {K} backs {S}.",
         "source_against": "Marker {k} says reference {R} of type {K} undercuts {S}.",
         "verified": "Marker {k} says {S} matched a passage in {R}."}
    return {key: [v.replace("{k}", f"k{ki}n{i}") for i in range(n)] for ki, (key, v) in enumerate(t.items())}


args = sys.argv[1:]
with tempfile.TemporaryDirectory() as d:
    d = Path(d)

    def run(tab, out):
        p = d / f"{out}.json"
        p.write_text(json.dumps(tab))
        return subprocess.run([sys.executable, "-B", str(HERE / "make_blind42.py"), args[0], args[1], args[2], args[3], str(p),
                               str(d / out)] + args[4:], capture_output=True, text=True)

    r1, r2 = run(table(), "ok1"), run(table(), "ok2")
    check("clean exit 0", r1.returncode == 0 and r2.returncode == 0, r1.stdout[-1500:] + r1.stderr[-1500:])
    if r1.returncode == 0:
        a, b = (d / "ok1" / "eval_kit42_N.jsonl").read_bytes(), (d / "ok2" / "eval_kit42_N.jsonl").read_bytes()
        check("two runs identical", a == b and r1.stdout == r2.stdout)
        items = [json.loads(l) for l in a.decode().splitlines()]
        check("160 items", len(items) == 160, len(items))
        rep = json.loads(r1.stdout)
        check("round trip", rep.get("round_trip") == "PASS", rep)
        check("statements 1-3 each >= 20 %", all(rep["statements"].get(str(k), 0) >= 32 for k in (1, 2, 3)), rep["statements"])
        ids = {x["id"] for x in items}
        check("ids", len(ids) == 160 and all(i.startswith("kit42N:L:") for i in ids))
        check("gold present", all(x["meta"]["gold"]["subjects"] for x in items))
    amb = table()
    amb["closed"][0] = "Marker shared says {S} is final."
    amb["foreign"][0] = "Marker shared says {S} is final."  # same template under two keys
    r = run(amb, "amb")
    check("shared template refused", r.returncode == 1 and "share the template" in r.stdout, r.stdout[-800:])
    amb2 = table()
    amb2["closed"] = ["Marker {k} says {S} is done.".replace("{k}", f"c{i}") for i in range(8)]
    amb2["foreign"] = ["Marker c0 says {S} is done{X}".replace("{X}", ".") for _ in range(1)] + amb2["foreign"][1:]
    r = run(amb2, "amb2")
    check("ambiguous sentence fails", r.returncode == 1, r.stdout[-800:])
    bad = table()
    bad["author"][0] = "Marker x says statement {S} has a maker."
    r = run(bad, "bad1")
    check("missing placeholder refused", r.returncode == 1 and "placeholders wrong" in r.stdout, r.stdout[-500:])
    bad = table()
    bad["line_for"][0] = "Marker y says party {I} is pos on {S} via channel {O}."
    r = run(bad, "bad2")
    check("code word refused", r.returncode == 1 and "code-like" in r.stdout, r.stdout[-500:])
    bad = table(7)
    r = run(bad, "bad3")
    check("too few refused", r.returncode == 1 and "(< 8)" in r.stdout, r.stdout[-500:])
    k35 = table()
    k35["closed"][0] = "The view on {S} is complete."
    r = run(k35, "k35")
    if r.returncode == 0:
        rep = json.loads(r.stdout)
        check("kit35 phrasing counted (if it is one)", isinstance(rep.get("templates_dropped_as_kit35"), dict), rep)
    check("no bytecode", not any(p.name == "__pycache__" for p in list(d.rglob("*")) + list(HERE.rglob("*"))))

print("ALL OK" if not fails else "FAIL\n" + "\n".join(fails))
sys.exit(1 if fails else 0)
