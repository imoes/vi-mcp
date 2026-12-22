#!/bin/bash
# CT S1A: keep the optional F block from starting (coordinator 25.11.2026: F waits for the user). The 3060 runner checks
# STOP-CT-S1A.md before EVERY job, so the file must land after GR_s9 has started and before it ends. GR_s9 starts right after the
# runner's "G_s9 done" push; this watcher sees that commit, waits 5 min (the runner pulls within seconds after its push), then
# pushes STOP-CT-S1A.md. It stops itself after pushing, or if F results or a STOP file appear first.
W=<data root>/ct/watch; R=$W/kits; LOG=$W/stop_before_F.log
say() { echo "$(date -u +%FT%T) $*" >> "$LOG"; }
[ -d "$R/.git" ] || gh repo clone imoes/vi-ft-kits "$R" -- -q
say "watching for 'ct-s1a-3060: G_s9 done'"
while true; do
  git -C "$R" pull -q --rebase 2>>"$LOG"
  if [ -e "$R/STOP-CT-S1A.md" ]; then say "STOP file already present; exiting"; exit 0; fi
  if [ -d "$R/results/ct-s1a-3060/F_s0" ]; then say "F_s0 results exist already; too late, exiting (report this)"; exit 1; fi
  if git -C "$R" log --format=%s | grep -qx 'ct-s1a-3060: G_s9 done'; then
    say "G_s9 done seen; waiting 300 s so GR_s9 has started"; sleep 300
    git -C "$R" pull -q --rebase 2>>"$LOG"
    printf '# STOP-CT-S1A\n\nWritten %s UTC by the CT session (watcher): the coordinator decided on 25.11.2026 that the optional F block\nwaits for the user. The runner finishes GR_s9 and stops before F_s0. Delete this file to run the F block.\n' "$(date -u +%FT%T)" > "$R/STOP-CT-S1A.md"
    git -C "$R" add STOP-CT-S1A.md && git -C "$R" commit -q -m "STOP-CT-S1A: stop before the optional F block (waits for the user)"
    for i in 1 2 3; do git -C "$R" pull -q --rebase && git -C "$R" push -q && { say "STOP pushed $(git -C "$R" rev-parse --short HEAD)"; exit 0; }; sleep 20; done
    say "PUSH FAILED"; exit 2
  fi
  sleep 300
done
