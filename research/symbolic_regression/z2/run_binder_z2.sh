#!/bin/bash
# PREREG_Z2_HY binder worker for arms TB | TH | TF. usage: run_binder_z2.sh ARM TASKS_PY OUTDIR [TEACHER_JSONL]
#   TB: binder_g2.py (frozen) on every task x seeds 0-9.
#   TH: binder_g/binder_g3_prior.py (frozen) --prior <teacher prior> --k0 3, only for (task, seed) where the teacher wrote K=8 samples
#       and none is verified (teacher_z2.py rows); the prior is built first by prior_from_teacher.py (OUTDIR/<t>_<s>.prior.json).
#   TF: z2/binder_g3_prior_filter.py, the same pairs and priors as TH.
# Start one worker per allowed process (at most 4); workers share the job list through atomic claim directories. Each run: its own
# scope MemoryMax=4G, no swap, nice 19, OMP_NUM_THREADS=1, timeout 3600 s (the g8f binder wall limit). A run without result file is
# rerun once (try 2); if that fails too it counts as CENSOR. Log: OUTDIR/exits.txt. Before each start: MemAvailable >= 8 GB.
cd "$(dirname "$0")/.." || exit 1
ARM=$1; T=$2; O=$3; TJ=$4
P=${PY:-python3}
mkdir -p "$O/.claims"
TASKS=$($P -c "import importlib.util; s=importlib.util.spec_from_file_location('bt','$T'); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); print(' '.join(sorted(m.TASKS)))")
needs_fallback() {  # $1 task, $2 seed: 8 teacher rows and none verified
  $P -c "
import json,sys
rs=[json.loads(l) for l in open('$TJ')]; rs=[r for r in rs if r['task']=='$1' and r['seed']==$2]
sys.exit(0 if len(rs)==8 and not any(r.get('verified') for r in rs) else 1)"
}
for s in 0 1 2 3 4 5 6 7 8 9; do for t in $TASKS; do
  [ -f "$O/${t}_$s.json" ] && continue
  if [ "$ARM" != TB ]; then needs_fallback "$t" "$s" || continue; fi
  mkdir "$O/.claims/${t}_$s" 2>/dev/null || continue
  case $ARM in
    TB) cmd=("$P" binder_g/binder_g2.py "$T" "$t" "$s" "$O/${t}_$s.json");;
    TH|TF)
      "$P" z2/prior_from_teacher.py "$TJ" "$T" "$t" "$s" "$O/${t}_$s.prior.json" || { echo "$t $s prior-failed" >> "$O/exits.txt"; continue; }
      solver=binder_g/binder_g3_prior.py; [ "$ARM" = TF ] && solver=z2/binder_g3_prior_filter.py
      cmd=("$P" "$solver" "$T" "$t" "$s" "$O/${t}_$s.json" --prior "$O/${t}_$s.prior.json" --k0 3);;
    *) echo "unknown arm $ARM"; exit 2;;
  esac
  for try in 1 2; do
    while [ "$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo)" -lt 8 ]; do sleep 60; done
    OMP_NUM_THREADS=1 systemd-run --user --scope --quiet -p MemoryMax=4G -p MemorySwapMax=0 nice -n 19 timeout 3600 \
      "${cmd[@]}" > "$O/${t}_${s}.try$try.log" 2>&1
    e=$?; echo "$t $s arm=$ARM try=$try exit=$e $(date -u +%FT%TZ)" >> "$O/exits.txt"
    [ -f "$O/${t}_$s.json" ] && break
  done
done; done
echo "WORKER DONE $$ $(date -u +%FT%TZ)" >> "$O/exits.txt"
