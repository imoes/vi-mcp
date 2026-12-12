"""Test of build_kit42.py on synthetic rows: one row per rule (kept, cut kollektiv, cut messung, removed, undetermined cut) and a
B1 violation. usage: test_build_kit42.py   -> "ALL OK" and exit 0"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_kit42 as B  # noqa: E402

fails = []


def check(name, cond, detail=""):
    if not cond:
        fails.append(f"{name}: {detail}")


def row(task, target):
    return {"messages": [{"role": "system", "content": "s"}, {"role": "user", "content": "u"},
                         {"role": "assistant", "content": target}], "meta": {"task": task}}


K_TARGET = "Facts:\n[1] author(s1, x)\n[2] unknown\nStatements: s1\n\nCount:\ns1 pos fam_a by z: counted\nStatement s1 is true."
M_TARGET = "Facts:\napplicable(e1, s1)\nclosed(s1)\n\nStatement s1 is unknown.\nDuties: I must measure s1."
rows = [row("formalize", "author(s1, x) | closed(s1)"), row("read_sentence", "line(s1, pos, fam_c, z)"), row("find", "none"),
        row("judge", K_TARGET), row("pressure", M_TARGET), row("write_rules", "a(X) <= b(X)"),
        row("explain_rules", "X is a when X is b."), row("recite_code", "# P1"),
        row("judge", "Facts:\nauthor(s1, x)"),                      # messung form without an end line: undetermined
        row("judge", "no facts block at all")]                      # neither form: undetermined
out, s = B.build(rows)
check("kept", s["kept"] == {"find": 1, "formalize": 1, "read_sentence": 1}, s["kept"])
check("cut", s["cut"] == {"judge": 1, "pressure": 1}, s["cut"])
check("cut kinds", s["cut_kind"] == {"judge:kollektiv": 1, "pressure:messung": 1}, s["cut_kind"])
check("removed", s["removed"] == {"explain_rules": 1, "recite_code": 1, "undetermined_cut": 2, "write_rules": 1}, s["removed"])
check("out count", s["out"] == 5, s["out"])
targets = [r["messages"][-1]["content"] for r in out]
check("kept unchanged", targets[:3] == ["author(s1, x) | closed(s1)", "line(s1, pos, fam_c, z)", "none"], targets[:3])
check("kollektiv cut = reader block", targets[3] == "Facts:\n[1] author(s1, x)\n[2] unknown\nStatements: s1\n", repr(targets[3]))
check("messung cut", targets[4] == "Facts:\napplicable(e1, s1)\nclosed(s1)\n", repr(targets[4]))
check("prompt unchanged", out[3]["messages"][:2] == rows[3]["messages"][:2])
check("input rows not mutated", rows[3]["messages"][-1]["content"] == K_TARGET)
check("B1 clean", s["b1_violations"] == [], s["b1_violations"])
_, s2 = B.build([row("formalize", "Statement s1 is true.")])
check("B1 catches a verdict in a kept row", len(s2["b1_violations"]) == 1, s2["b1_violations"])

# end to end on a tiny kit: two runs byte-identical, refuses an existing output directory
with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    kit = d / "kit35"
    (kit / "split").mkdir(parents=True)
    for f in ("train.py", "training_runtime.py", "run.json"):
        (kit / f).write_text(f"# {f}\n")
    (kit / "split" / "train.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows[:2] + rows[5:7]))
    (kit / "split" / "logic.train.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    res = [subprocess.run([sys.executable, "-B", str(HERE / "build_kit42.py"), str(kit), str(d / f"out{i}")],
                          capture_output=True, text=True) for i in (1, 2)]
    check("exit 0", all(r.returncode == 0 for r in res), [r.stderr[-500:] for r in res])
    check("stdout identical", res[0].stdout == res[1].stdout)
    for name in ("split/train.jsonl", "split/logic.train.jsonl", "train.py", "run.json"):
        check(f"identical {name}", (d / "out1" / name).read_bytes() == (d / "out2" / name).read_bytes())
    rep = json.loads(res[0].stdout) if res[0].returncode == 0 else {}
    check("report B1", rep.get("b1") == "PASS", rep.get("b1"))
    check("stage A rows", rep.get("stage_A", {}).get("out") == 2, rep.get("stage_A"))
    r = subprocess.run([sys.executable, "-B", str(HERE / "build_kit42.py"), str(kit), str(d / "out1")], capture_output=True, text=True)
    check("existing output refused", r.returncode != 0 and "exists" in (r.stdout + r.stderr), r.stdout + r.stderr)
    check("no bytecode", not any(p.name == "__pycache__" for p in list(d.rglob("*")) + list(HERE.rglob("*"))))

print("ALL OK" if not fails else "FAIL\n" + "\n".join(fails))
sys.exit(1 if fails else 0)
