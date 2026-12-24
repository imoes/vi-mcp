"""Readings R1-R3 and Q2 of PREREG_Z2_W2N_MEM from the extracted peaks, the task sizes and the run directories (descriptive only).

Inputs:
  PEAKS    w2n_mem_journal.py extract output (per job: label, class matched/below_threshold/unrecoverable, peak_mib)
  SIZES    w2n_mem_size.py output (per set and task: held_atoms, ...)
  CLASSES  the unsealed class file of blind_z2b (task -> {"class": ...}); its sha256 must be CLASS_SHA
  DIR=...  the run directories as in PEAKS (exits_labels.txt for the final non-ok label; result files for solved/evals)
Arms: B = repro_b (w2n_bp_fix_main) or b (w2n_stage2); P = repro_p or p. Other arms (bseen, pseen, shadow) are not used.
Per job, the memory value used for ranks:
  matched -> peak_mib; below_threshold -> 0 (a tie below every logged value: systemd's logging threshold lies between 40 and 80 MiB);
  memory-killed -> CAP_MIB (8192, the cap). Wall-stopped jobs keep their logged peak.
R1  per set and pooled: Spearman rho between held_atoms and the task's median B memory value over its launched B seeds;
    rho >= 0.5 "task size drives memory", < 0.3 "does not", else "weak"; fewer than 10 tasks -> "too few".
R2  per set: over (task, seed) with both B and P ok and both matched, the median of P peak / B peak; >= 1.10 "P costs memory",
    <= 1.05 "no extra memory", else "small"; fewer than 10 pairs -> "too few". Beside it, over pairs with both launched: P memory-killed
    and B ok, B memory-killed and P ok, both memory-killed, and pairs with at least one below_threshold run. If "P killed, B ok"
    exceeds "B killed, P ok" by 5 or more, the set's R2 is flagged "understates P's memory cost". R2 holds only conditional on both ok.
R3  per set: share of ok runs (B and P) with peak >= 6144 MiB; below_threshold runs count as below.
Q2  per set and, for blind_z2b, per class: B and P job counts as solved / budget (ok, unsolved) / memory / wall / other.
usage: w2n_mem_report.py PEAKS SIZES CLASSES OUT_JSON DIR [DIR ...]
"""
import hashlib
import json
import os
import statistics as st
import sys
from collections import Counter, defaultdict

CAP_MIB, NEAR_MIB = 8192.0, 6144.0
CLASS_SHA = "1b0a131b2173e060d90e547e5ecfb3d630560cd78282d78798ace8f606b32f81"
ARMS = {"repro_b": "B", "b": "B", "repro_p": "P", "p": "P"}
SETNAME = {"g8e": "g8e", "g8h": "g8h", "z2": "z2", "z2b": "z2b"}


def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(x, y):
    if len(x) < 3:
        return None
    rx, ry = ranks(x), ranks(y)
    mx, my = st.mean(rx), st.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return round(num / den, 4) if den else None


def r1_word(rho, n):
    if n < 10 or rho is None:
        return "too few"
    return "task size drives memory" if rho >= 0.5 else ("does not" if rho < 0.3 else "weak")


def main(peaks_p, sizes_p, classes_p, out, dirs):
    with open(classes_p, "rb") as f:
        raw = f.read()
    if hashlib.sha256(raw).hexdigest() != CLASS_SHA:
        sys.exit("class file sha256 differs from the blind_z2b seal")
    cls = json.loads(raw)
    peaks = json.load(open(peaks_p))["peaks"]
    sizes = json.load(open(sizes_p))["sets"]
    final = {}
    for d in dirs:
        n = os.path.basename(os.path.normpath(d))
        p = os.path.join(d, "exits_labels.txt")
        if os.path.exists(p):
            for line in open(p):
                f = line.split()
                final[(n, f[0], f[1], f[2], f[3])] = f[5]
    jobs = defaultdict(dict)  # (set, task, seed) -> arm -> record
    for key, rec in peaks.items():
        n, kind, s, t, sd = key.split()
        if kind not in ARMS or s not in SETNAME:
            continue
        d = next(x for x in dirs if os.path.basename(os.path.normpath(x)) == n)
        label = rec["label"] if rec["label"] == "ok" else final.get((n, kind, s, t, sd), "other")
        res = None
        rp = os.path.join(d, kind, s, f"{t}_{sd}.json")
        if label == "ok" and os.path.exists(rp):
            res = json.load(open(rp))
        if label == "ok":
            outcome = "solved" if res and res.get("solved") else "budget"
        else:
            outcome = label if label in ("memory", "wall") else "other"
        mem = CAP_MIB if outcome == "memory" else (rec["peak_mib"] if rec["class"] == "matched" else
                                                    (0.0 if rec["class"] == "below_threshold" else None))
        jobs[(s, t, sd)][ARMS[kind]] = {"outcome": outcome, "class": rec["class"], "peak": rec["peak_mib"], "mem": mem}
    rep = {"R1": {}, "R2": {}, "R3": {}, "Q2": {}, "Q2_z2b_class": {}}
    pooled_x, pooled_y = [], []
    for s in sorted({k[0] for k in jobs}):
        tasks = sorted({k[1] for k in jobs if k[0] == s})
        xs, ys = [], []
        for t in tasks:
            vals = [jobs[k]["B"]["mem"] for k in jobs if k[0] == s and k[1] == t and "B" in jobs[k]
                    and jobs[k]["B"]["mem"] is not None]
            if vals and t in sizes.get(s, {}):
                xs.append(sizes[s][t]["held_atoms"]); ys.append(st.median(vals))
        rho = spearman(xs, ys)
        rep["R1"][s] = {"n_tasks": len(xs), "rho": rho, "reading": r1_word(rho, len(xs))}
        pooled_x += xs; pooled_y += ys
        ratios, disc = [], Counter()
        near, ok_runs = 0, 0
        q2 = Counter()
        for k, arms in jobs.items():
            if k[0] != s:
                continue
            for a, r in arms.items():
                q2[(a, r["outcome"])] += 1
                if s == "z2b":
                    rep["Q2_z2b_class"].setdefault(str(cls[k[1]]["class"]), Counter())[f"{a} {r['outcome']}"] += 1
                if r["outcome"] in ("solved", "budget"):
                    ok_runs += 1
                    near += r["class"] == "matched" and r["peak"] is not None and r["peak"] >= NEAR_MIB
            if "B" in arms and "P" in arms:
                b, p = arms["B"], arms["P"]
                bok, pok = b["outcome"] in ("solved", "budget"), p["outcome"] in ("solved", "budget")
                disc["P_killed_B_ok"] += p["outcome"] == "memory" and bok
                disc["B_killed_P_ok"] += b["outcome"] == "memory" and pok
                disc["both_killed"] += p["outcome"] == "memory" and b["outcome"] == "memory"
                if bok and pok:
                    if b["class"] == "matched" and p["class"] == "matched" and b["peak"] and p["peak"]:
                        ratios.append(p["peak"] / b["peak"])
                    elif "below_threshold" in (b["class"], p["class"]):
                        disc["both_ok_one_below_threshold"] += 1
        med = round(st.median(ratios), 4) if ratios else None
        word = "too few" if len(ratios) < 10 else ("P costs memory" if med >= 1.10 else
                                                   ("no extra memory" if med <= 1.05 else "small"))
        rep["R2"][s] = {"n_pairs": len(ratios), "median_P_over_B": med, "reading": word,
                        "conditional_on": "both runs ok and both peaks logged", "discordant": dict(disc),
                        "understates_P": disc["P_killed_B_ok"] - disc["B_killed_P_ok"] >= 5}
        rep["R3"][s] = {"ok_runs": ok_runs, "near_cap": near, "share": round(near / ok_runs, 4) if ok_runs else None}
        rep["Q2"][s] = {f"{a} {o}": c for (a, o), c in sorted(q2.items())}
    rho = spearman(pooled_x, pooled_y)
    rep["R1"]["pooled"] = {"n_tasks": len(pooled_x), "rho": rho, "reading": r1_word(rho, len(pooled_x))}
    rep["Q2_z2b_class"] = {c: dict(v) for c, v in sorted(rep["Q2_z2b_class"].items())}
    # the premise: some development job came within 25 % of the cap, an ok run at >= 6 GiB or a memory kill (at the cap)
    kills = sum(c for q in rep["Q2"].values() for k, c in q.items() if k.endswith(" memory"))
    rep["premise_answerable"] = kills > 0 or any((v["near_cap"] or 0) > 0 for v in rep["R3"].values())
    rep["memory_kills_B_P"] = kills
    with open(out, "w") as f:
        json.dump(rep, f, indent=1)
    print(json.dumps({k: rep[k] for k in ("R1", "R2", "R3", "premise_answerable")}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:])
