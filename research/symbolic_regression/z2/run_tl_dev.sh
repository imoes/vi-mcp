#!/bin/bash
# DEVELOPMENT worker (g8h is development material; decides nothing): binder-G2 (frozen, unchanged) over worlds augmented with a
# teacher library (z2/tl_helpers.py -> z2/tl_tasks.py) for every (task, seed) whose teacher rows in TEACHER.jsonl are 8 samples
# with none verified. usage: run_tl_dev.sh TASKS_PY OUTDIR TB_DIR TEACHER.jsonl [MORE_TEACHER.jsonl ...]
#   Helpers come from all given teacher files' samples of that pair. A pair with no kept helper is the TB run itself (the same
#   binder on the same worlds): its TB result file is copied, marked reused_tb, and not rerun.
# Limits as run_binder_z2.sh: one scope per run, MemoryMax=4G, no swap, nice 19, OMP 1, timeout 3600 s, one retry; start only with
# MemAvailable >= 16 GB and load < 28 (host rule). Start at most 4 workers. Log: OUTDIR/exits.txt.
cd "$(dirname "$0")/.." || exit 1
T=$1; O=$2; TB=$3; shift 3; TJ=("$@")
P=${PY:-python3}
TT=$(realpath z2/tl_tasks.py); TA=$(realpath "$T")
mkdir -p "$O/.claims"
TASKS=$($P -c "import importlib.util; s=importlib.util.spec_from_file_location('bt','$T'); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); print(' '.join(sorted(m.TASKS)))")
for s in 0 1 2 3 4 5 6 7 8 9; do for t in $TASKS; do
  [ -f "$O/${t}_$s.json" ] && continue
  $P -c "
import json,sys
rs=[json.loads(l) for l in open('${TJ[0]}')]; rs=[r for r in rs if r['task']=='$t' and r['seed']==$s]
sys.exit(0 if len(rs)==8 and not any(r.get('verified') for r in rs) else 1)" || continue
  mkdir "$O/.claims/${t}_$s" 2>/dev/null || continue
  "$P" z2/tl_helpers.py "$T" "$t" "$s" "$O/${t}_$s.tl.json" "${TJ[@]}" > "$O/${t}_$s.tl.log" 2>&1 || { echo "$t $s helpers-failed" >> "$O/exits.txt"; continue; }
  n=$($P -c "import json; print(len(json.load(open('$O/${t}_$s.tl.json'))['helpers']))")
  if [ "$n" = 0 ]; then
    $P -c "import json; d=json.load(open('$TB/${t}_$s.json')); d['reused_tb']=True; json.dump(d, open('$O/${t}_$s.json','w'))" \
      && echo "$t $s reused_tb $(date -u +%FT%TZ)" >> "$O/exits.txt"
    continue
  fi
  for try in 1 2; do
    while [ "$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo)" -lt 16 ] || \
          [ "$(awk '{print int($1)}' /proc/loadavg)" -ge 28 ]; do sleep 60; done
    Z2_TL_BASE="$TA" Z2_TL_FILE="$(realpath "$O/${t}_$s.tl.json")" OMP_NUM_THREADS=1 \
      systemd-run --user --scope --quiet -p MemoryMax=4G -p MemorySwapMax=0 \
      nice -n 19 timeout 3600 "$P" binder_g/binder_g2.py "$TT" "$t" "$s" "$O/${t}_$s.json" > "$O/${t}_${s}.try$try.log" 2>&1
    e=$?; echo "$t $s helpers=$n try=$try exit=$e $(date -u +%FT%TZ)" >> "$O/exits.txt"
    [ -f "$O/${t}_$s.json" ] && break
  done
done; done
echo "WORKER DONE $$ $(date -u +%FT%TZ)" >> "$O/exits.txt"
