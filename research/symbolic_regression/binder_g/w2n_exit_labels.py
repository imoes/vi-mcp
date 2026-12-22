"""Label table for the non-ok exits of a w2n_stage0.py run, from the user journal (written after PREREG_Z2_W2N's freeze).

Why: the frozen runner (w2n_stage0.py at 55c0ef84) maps only the return codes 124/137/143. Python's subprocess returns -N when its
child dies by signal N, so a scope killed at MemoryMax was labelled "exit-15". This script does not change any result: a run without
a result file is CENSOR in w2n_score.py whatever its label. It only names each non-ok exit correctly, with the journal line as evidence.

For each non-ok line of OUT_DIR/exits.txt it finds the systemd user scope whose "Started" line names the run's .json.time path, then
that scope's "Failed with result '...'" line. Final label:
  wall     the runner already said wall (timeout exit 124);
  memory   the scope failed with result 'oom-kill';
  other    anything else (named with the journal result, or "no-journal-line").
usage: w2n_exit_labels.py OUT_DIR SINCE   (SINCE in journalctl syntax, host local time, e.g. "2026-12-10 22:30")
writes OUT_DIR/exits_labels.txt: "<kind> <set> <task> <seed> <runner label> <final label> <scope> <journal result>"
"""
import os
import re
import subprocess
import sys


def main(out, since):
    j = subprocess.run(["journalctl", "--user", "--since", since, "--no-pager", "-o", "short-iso"],
                       capture_output=True, text=True, check=True).stdout.splitlines()
    started, failed = {}, {}
    for line in j:
        m = re.search(r"Started (run-[\w-]+\.scope) .*?-o (\S+\.json\.time) ", line)
        if m:
            started[m.group(2)] = m.group(1)
        m = re.search(r"(run-[\w-]+\.scope): Failed with result '([^']+)'", line)
        if m:
            failed[m.group(1)] = m.group(2)
    rows = []
    with open(os.path.join(out, "exits.txt")) as f:
        for line in f:
            kind, s, t, sd, st, _stamp = line.split()
            if st == "ok":
                continue
            tpath = os.path.join(out, kind, s, f"{t}_{sd}.json.time")
            scope = started.get(tpath, "-")
            res = failed.get(scope, "no-journal-line")
            final = "wall" if st == "wall" else ("memory" if res == "oom-kill" else "other")
            rows.append(f"{kind} {s} {t} {sd} {st} {final} {scope} {res}")
    with open(os.path.join(out, "exits_labels.txt"), "w") as f:
        f.write("\n".join(rows) + "\n")
    counts = {}
    for r in rows:
        counts[r.split()[5]] = counts.get(r.split()[5], 0) + 1
    print(f"non-ok {len(rows)}: {counts}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
