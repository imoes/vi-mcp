#!/bin/bash
# PREREG_Z2_TR repair worker. usage: run_repair_tr.sh TASKS_PY TEACHER_JSONL OUTDIR
# Runs z2/repair_tr.py (cap 600) for every (task, seed 0-9) whose teacher rows are 8 and none verified. Start one worker per allowed
# process (at most 4 in total on the host); workers share the job list through atomic claim directories. Each run: its own scope
# MemoryMax=4G, no swap, nice 19, OMP_NUM_THREADS=1, timeout 3600 s. A run without result file is rerun once (try 2); if that fails
# too it counts as CENSOR (score_z2tr.py lists it). Log: OUTDIR/exits.txt. Interpreter: $PY (a Python with clingo 5.8.3).
cd "$(dirname "$0")/.." || exit 1
T=$1; TJ=$2; O=$3
P=${PY:-python3}
mkdir -p "$O/.claims"
PAIRS=$($P -c "
import json
rs={}
for l in open('$TJ'):
    r=json.loads(l); rs.setdefault((r['task'], r['seed']), []).append(r)
for (t, s), v in sorted(rs.items()):
    if len(v) == 8 and not any(r.get('verified') for r in v): print(t, s)")
echo "$PAIRS" | while read -r t s; do
  [ -z "$t" ] && continue
  [ -f "$O/${t}_$s.json" ] && continue
  mkdir "$O/.claims/${t}_$s" 2>/dev/null || continue
  for try in 1 2; do
    systemd-run --user --scope --quiet -p MemoryMax=4G -p MemorySwapMax=0 env OMP_NUM_THREADS=1 nice -n 19 timeout 3600 \
      "$P" z2/repair_tr.py "$T" "$TJ" "$t" "$s" "$O/${t}_$s.json" --cap 600 > "$O/${t}_$s.log" 2>&1
    echo "$t $s try=$try exit=$? $(date -u +%FT%TZ)" >> "$O/exits.txt"
    [ -f "$O/${t}_$s.json" ] && break
  done
done
echo "WORKER DONE $$ $(date -u +%FT%TZ)" >> "$O/exits.txt"
