"""Synthetic self-test for w2n_mem_journal.py, w2n_mem_size.py, w2n_mem_report.py and w2n_hard_time.py (no real run data; run: python3 -I w2n_memtime_selftest.py)."""
import hashlib
import importlib.util
import json
import os
import random
import sys
import tempfile

BG = os.path.dirname(os.path.abspath(__file__))


def mod(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(BG, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


tmp = tempfile.mkdtemp(prefix="w2n_memtime_selftest_")
ok = []

# ---- journal: 4 jobs: matched ok, below_threshold ok, memory kill with peak, wall without started line
dev = os.path.join(tmp, "w2n_stage2")
os.makedirs(dev)
with open(os.path.join(dev, "exits.txt"), "w") as f:
    f.write("b z2b t1 0 ok x\nb z2b t2 0 ok x\np z2b t1 0 exit-15 x\np z2b t2 0 wall x\n")
J = mod("w2n_mem_journal")
J.journal = lambda: [
    "x Started run-a1.scope - [systemd-run] time -o /old/root/z2/w2n_stage2/b/z2b/t1_0.json.time python",
    "x run-a1.scope: Consumed 3s CPU time over 4s wall clock time, 1.5G memory peak.",
    "x Started run-a2.scope - [systemd-run] time -o /srv/root/z2/w2n_stage2/b/z2b/t2_0.json.time python",
    "x Started run-a3.scope - [systemd-run] time -o /x/w2n_stage2/p/z2b/t1_0.json.time python",
    "x run-a3.scope: Consumed 9s CPU time over 9s wall clock time, 8G memory peak.",
    "x Started run-zz.scope - [systemd-run] time -o /x/w2n_hard/b/z2h/q_0.json.time python",
]
c_out, e_out = os.path.join(tmp, "c.json"), os.path.join(tmp, "e.json")
J.main("count", c_out, [dev])
c = json.load(open(c_out))["dirs"]["w2n_stage2"]
ok.append(("journal count classes", c["matched"] == 2 and c["below_threshold"] == 1 and c["unrecoverable"] == 1
           and c["unrecoverable_no_started_line"] == 1 and c["recoverable"] is False))
ok.append(("journal count keeps no values", "peaks" not in json.load(open(c_out))))
J.main("extract", e_out, [dev])
pk = json.load(open(e_out))["peaks"]
ok.append(("journal extract MiB", pk["w2n_stage2 b z2b t1 0"]["peak_mib"] == 1536.0 and pk["w2n_stage2 p z2b t1 0"]["peak_mib"] == 8192.0
           and pk["w2n_stage2 b z2b t2 0"]["class"] == "below_threshold"))
try:
    J.main("count", c_out, [os.path.join(tmp, "w2n_hard")])
    ok.append(("journal refuses w2n_hard", False))
except SystemExit:
    ok.append(("journal refuses w2n_hard", True))

# ---- size: a fake task module
tf = os.path.join(tmp, "fake_tasks.py")
with open(tf, "w") as f:
    f.write("TASKS = {'ta': {'inputs': {'e': 2, 'f': 1}}, 'tb': {'inputs': {'e': 2}}}\n"
            "def world_text(name, rnd, big=False):\n"
            "    k = (6 if big else 2) + (1 if name == 'tb' else 0)\n"
            "    return '\\n'.join(f'e(c{rnd.randrange(3)},c{i})' for i in range(k))\n"
            "def verify_worlds(name):\n"
            "    return ['e(a,b)\\nf(a)', 'e(b,c)'] if name == 'ta' else ['e(a,b)']\n")
S = mod("w2n_mem_size")
s_out = os.path.join(tmp, "s.json")
S.main(s_out, ["z2b=" + tf])
sz = json.load(open(s_out))
tn, sn = sz["train_n"], sz["stress_n"]
ta = sz["sets"]["z2b"]["ta"]
ok.append(("size gp2 counts", (tn, sn) == (30, 200)))
ok.append(("size held atoms", ta["verify_atoms"] == 3 and ta["held_atoms"] == 3 + tn * 2 + sn * 6 and ta["constants"] == 3
           and ta["inputs"] == 2 and ta["verify_worlds"] == 2))

# ---- report: 12 tasks, B/P peaks with P = 1.2 x B, one P kill while B ok
R = mod("w2n_mem_report")
cls = {f"t{i}": {"class": 1 + i % 3} for i in range(12)}
cf = os.path.join(tmp, "cls.json")
json.dump(cls, open(cf, "w"))
R.CLASS_SHA = hashlib.sha256(open(cf, "rb").read()).hexdigest()
rd = os.path.join(tmp, "rep", "w2n_stage2")
os.makedirs(os.path.join(rd, "b", "z2b")); os.makedirs(os.path.join(rd, "p", "z2b"))
peaks, sizes, lab = {}, {"z2b": {}}, []
for i in range(12):
    t = f"t{i}"
    sizes["z2b"][t] = {"held_atoms": 100 * (i + 1)}
    for sd in range(2):
        bpk = 500.0 + 300 * i
        peaks[f"w2n_stage2 b z2b {t} {sd}"] = {"label": "ok", "class": "matched", "peak_mib": bpk}
        json.dump({"solved": i % 2 == 0, "evals": 10}, open(os.path.join(rd, "b", "z2b", f"{t}_{sd}.json"), "w"))
        if i == 11 and sd == 0:
            peaks[f"w2n_stage2 p z2b {t} {sd}"] = {"label": "exit-15", "class": "matched", "peak_mib": 8192.0}
            lab.append(f"p z2b {t} {sd} exit-15 memory run-x oom-kill")
        else:
            peaks[f"w2n_stage2 p z2b {t} {sd}"] = {"label": "ok", "class": "matched", "peak_mib": bpk * 1.2}
            json.dump({"solved": True, "evals": 10}, open(os.path.join(rd, "p", "z2b", f"{t}_{sd}.json"), "w"))
open(os.path.join(rd, "exits_labels.txt"), "w").write("\n".join(lab) + "\n")
pf, sf, of = os.path.join(tmp, "pk.json"), os.path.join(tmp, "sz.json"), os.path.join(tmp, "rep.json")
json.dump({"peaks": peaks}, open(pf, "w")); json.dump({"sets": sizes}, open(sf, "w"))
R.main(pf, sf, cf, of, [rd])
rep = json.load(open(of))
ok.append(("report R1 rho 1", rep["R1"]["z2b"]["rho"] == 1.0 and rep["R1"]["z2b"]["reading"] == "task size drives memory"))
ok.append(("report R2 1.2", rep["R2"]["z2b"]["median_P_over_B"] == 1.2 and rep["R2"]["z2b"]["n_pairs"] == 23
           and rep["R2"]["z2b"]["discordant"]["P_killed_B_ok"] == 1 and rep["R2"]["z2b"]["understates_P"] is False))
ok.append(("report R3 near cap", rep["R3"]["z2b"]["near_cap"] == 0 and rep["premise_answerable"] is True
           and rep["memory_kills_B_P"] == 1))
ok.append(("report Q2 class", sum(rep["Q2_z2b_class"]["1"].values()) == 16))

# ---- time: 12 tasks in S with P 1.2x slower on unsolved pairs only
T = mod("w2n_hard_time")
root = os.path.join(tmp, "z2")
out = os.path.join(root, "w2n_hard")
lines = []
cv, tmB, tmP = {}, {}, {}
for i in range(13):
    t = f"z2h_t{i}"
    cv[t] = 1000 if i < 12 else 10
    tmB[t] = tmP[t] = 500
    for arm in ("b", "p"):
        os.makedirs(os.path.join(out, arm, "z2h"), exist_ok=True)
        for sd in range(10):
            solved = sd < 5
            sec = 10.0 if (solved or arm == "b") else 12.0
            r = {"solved": solved, "evals": 100 if solved else 15000, "seconds": sec,
                 "w2n": {"skipped": {"p1": 0, "p2": 0, "p3": 0}} if arm == "b" else {"skipped": {"p1": 3000, "p2": 0, "p3": 0}}}
            if solved and arm == "p":
                r["w2n"]["skipped"]["p1"] = 0
            if not solved and arm == "p":  # equal per-candidate cost: 12 s over 18,000 candidates vs 10 s over 15,000
                pass
            p = os.path.join(out, arm, "z2h", f"{t}_{sd}.json")
            b = json.dumps(r).encode()
            open(p, "wb").write(b)
            lines.append(f"{hashlib.sha256(b).hexdigest()}  w2n_hard/{arm}/z2h/{t}_{sd}.json")
sums = os.path.join(tmp, "SUMS.txt")
open(sums, "w").write("\n".join(lines) + "\n")
hard = {"N": 390, "class_values": cv, "test_medians": {"B": tmB, "P": tmP},
        "primary_class_membership": {"stratum": 12, "n_S": 12}}
hf = os.path.join(tmp, "hard.json")
json.dump(hard, open(hf, "w"))
T.SUMS_SHA = hashlib.sha256(open(sums, "rb").read()).hexdigest()
T.HARD_SHA = hashlib.sha256(open(hf, "rb").read()).hexdigest()
tf2 = os.path.join(tmp, "time.json")
T.main(sums, hf, out, tf2)
tr = json.load(open(tf2))
e2 = tr["readings"]["S"]["E2"]
ok.append(("time E2 supported", isinstance(e2, dict) and e2["supported"] is True))
ok.append(("time E1 not supported", tr["readings"]["S"]["E1"]["supported"] is False and tr["readings"]["S"]["E1"]["value"] == 1.0))
ok.append(("time E group too few", tr["readings"]["E"]["E2"] == "too few"))
open(os.path.join(out, "b", "z2h", "z2h_t0_0.json"), "w").write("{}")
try:
    T.main(sums, hf, out, tf2)
    ok.append(("time refuses changed file", False))
except SystemExit:
    ok.append(("time refuses changed file", True))

for name, v in ok:
    print("PASS" if v else "FAIL", name)
print("all pass" if all(v for _n, v in ok) else "SOME FAIL")
