"""Peak memory per binder job from the systemd user journal, for PREREG_Z2_W2N_MEM (development data only).

systemd logs one line per transient scope when it stops ("run-<id>.scope: Consumed ... , <X> memory peak."); the scope's "Started"
line names the job's <RES>.json.time path (the -o argument of /usr/bin/time), as used by the frozen w2n_exit_labels.py. This script
joins the two per job of each listed run directory.

Guard against the blind set: the journal is read only in a fixed window, 2026-12-12 00:00 to 2026-12-18 00:00 host local time. Every
development run in scope ended before 2026-12-17T04:13Z, and the blind_z2h run started on 2026-12-22, so no blind_z2h line is in the
window. A directory whose name contains "w2n_hard" or "z2h" is refused.

systemd writes the "Consumed" line only for scopes above its logging threshold. Smoke test 2026-12-24T10:06:10Z, systemd 259: a scope
with a 40 MiB allocation or none got no line; one with 80 MiB, or with 2 s of CPU time, got one. So every job is put in exactly one
named class:
  matched           a peak line exists (its value is kept only in extract mode);
  below_threshold   the job ended ok and its scope has a Started line but no Consumed line: small and short, far below the 8G cap;
  unrecoverable     a non-ok job without a peak line, or a job without a Started line in the window.
A directory is "recoverable" when it has 0 unrecoverable jobs.

usage:
  w2n_mem_journal.py count   OUT_JSON DIR [DIR ...]   Step 0: counts only, no peak value is kept or written
  w2n_mem_journal.py extract OUT_JSON DIR [DIR ...]   Step 1: peak per job in MiB (only after the freeze and the coordinator's GO)
Each DIR is a run directory with exits.txt ("<kind> <set> <task> <seed> <label> <stamp>"); result paths are DIR/<kind>/<set>/<task>_<seed>.json.
"""
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict

SINCE, UNTIL = "2026-12-12 00:00", "2026-12-18 00:00"
STARTED = re.compile(r"Started (run-[\w-]+\.scope) .*?-o (\S+\.json\.time) ")
CONSUMED = re.compile(r"(run-[\w-]+\.scope): Consumed .*?, (\S+) memory peak\.")
UNIT = {"B": 1 / 2**20, "K": 1 / 2**10, "M": 1.0, "G": 2**10, "T": 2**20}


def mib(tok):
    m = re.fullmatch(r"([0-9.]+)([BKMGT])", tok)
    return round(float(m.group(1)) * UNIT[m.group(2)], 1) if m else None


def journal():
    return subprocess.run(["journalctl", "--user", "--since", SINCE, "--until", UNTIL, "--no-pager", "-o", "short-iso"],
                          capture_output=True, text=True, check=True).stdout.splitlines()


def tail_key(path, dirname):
    """The part of a .json.time path from '/<dirname>/' on: the data root moved on 2026-12-21, the tail did not."""
    i = path.find("/" + dirname + "/")
    return path[i + 1:] if i >= 0 else None


def main(mode, out, dirs):
    assert mode in ("count", "extract"), mode
    for d in dirs:
        name = os.path.basename(os.path.normpath(d))
        if "w2n_hard" in name or "z2h" in name:
            sys.exit(f"refused: {name} is the blind set or its run")
    names = {os.path.basename(os.path.normpath(d)): d for d in dirs}
    starts, peak_tok = defaultdict(list), {}
    for line in journal():
        m = STARTED.search(line)
        if m:
            for n in names:
                k = tail_key(m.group(2), n)
                if k:
                    starts[k].append(m.group(1))
            continue
        m = CONSUMED.search(line)
        if m:
            peak_tok[m.group(1)] = m.group(2) if mode == "extract" else "present"
    report, peaks = {"window": [SINCE, UNTIL], "dirs": {}}, {}
    for n, d in names.items():
        c = Counter()
        for line in open(os.path.join(d, "exits.txt")):
            kind, s, t, sd, label, _stamp = line.split()
            k = f"{n}/{kind}/{s}/{t}_{sd}.json.time"
            sc = starts.get(k, [])
            c["jobs"] += 1
            if len(sc) > 1:
                c["several_scopes"] += 1  # reported; the last scope (the final launch) is used
            if sc and sc[-1] in peak_tok:
                cls = "matched"
            elif sc and label == "ok":
                cls = "below_threshold"
            else:
                cls = "unrecoverable"
                c["unrecoverable_no_started_line" if not sc else "unrecoverable_nonok_no_peak"] += 1
            c[cls] += 1
            if mode == "extract":
                peaks[f"{n} {kind} {s} {t} {sd}"] = {
                    "label": label, "class": cls, "scope": sc[-1] if sc else None,
                    "peak_mib": mib(peak_tok[sc[-1]]) if cls == "matched" else None}
        row = {k: c.get(k, 0) for k in ("jobs", "matched", "below_threshold", "unrecoverable",
                                        "unrecoverable_no_started_line", "unrecoverable_nonok_no_peak", "several_scopes")}
        row["recoverable"] = row["unrecoverable"] == 0
        report["dirs"][n] = row
    if mode == "extract":
        report["peaks"] = peaks
    with open(out, "w") as f:
        json.dump(report, f, indent=1)
    print(json.dumps(report["dirs"]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
