#!/bin/bash
# STAGE 2 FIX COPY (docs/PREREG_Z2_W2N_amendment_stage2.md): identical to g8f_gp2_run.sh (sha256 f93a9bf5...) except that each run
# starts binder_g/w2n_fix_gp2.py (the solver fix, then the frozen gp2_arms_d1.py unchanged) instead of gp2_arms_d1.py.
LAUNCH=$(cd "$(dirname "$0")" && pwd)/w2n_fix_gp2.py
# gp2 U comparator worker for PREREG_portfolio_g8f (frozen gp2_arms_d1.py of G8d-1, unchanged, policy U, budget 15,000).
# usage: g8f_gp2_run.sh W CODE CUTOFF_UTC   (W = work dir holding blind_tasks.py, g8f.sha256, jobs_g8f_U.txt, runs/; CODE = the frozen
# G8d-1 code dir with d1.sha256, whose clingo copy is CODE/../../clingo_copy as in G8d-1/g8e; CUTOFF e.g. 2026-11-23T21:15)
# Start one worker per allowed process. Per job: 1 thread, nice, 4 GB scope, cap min(14400 s, seconds to CUTOFF); no start within
# 600 s of CUTOFF. A job stopped by the CUTOFF is no try: its claim is released and it reruns from scratch later (log "window").
# A failed run is retried once at 4 GB; a job killed by memory (exit 137) both times gets one run at 8 GB; then it is CENSOR.
W=$1; CODE=$2; CUT=$(date -u -d "$3" +%s); PY=${PY:-python3}
mkdir -p "$W/runs"; cd "$CODE" || exit 1
sha256sum -c d1.sha256 > "$W/runs/hashcheck_code.txt" 2>&1 || { echo "HASH-MISMATCH code" >> "$W/runs/exits.txt"; exit 1; }
(cd "$W" && sha256sum -c g8f.sha256 > runs/hashcheck_g8f.txt 2>&1) || { echo "HASH-MISMATCH g8f" >> "$W/runs/exits.txt"; exit 1; }
mkdir -p "$W/runs/.claims"
while read t s pol; do
  [ -f "$W/runs/${t}_${s}_$pol.json" ] && continue
  mkdir "$W/runs/.claims/${t}_$s" 2>/dev/null || continue
  codes=""
  for mem in 4G 4G 8G; do
    [ "$mem" = 8G ] && [ "$codes" != " 137 137" ] && break
    left=$(( CUT - $(date -u +%s) ))
    if [ $left -lt 600 ]; then rmdir "$W/runs/.claims/${t}_$s"; echo "$t $s $pol window-no-start $(date -u +%FT%TZ)" >> "$W/runs/exits.txt"; exit 0; fi
    cap=$(( left < 14400 ? left : 14400 ))
    PYTHONPATH=$CODE/../../clingo_copy OMP_NUM_THREADS=1 timeout $cap systemd-run --user --scope -q -p MemoryMax=$mem -p MemorySwapMax=0 \
      nice -n 10 $PY $LAUNCH $t $s $W/runs --policy $pol --tasks-module $W --budget 15000 > $W/runs/${t}_${s}_$pol.out 2>&1
    e=$?
    if [ $e -eq 124 ] && [ $cap -lt 14400 ]; then rmdir "$W/runs/.claims/${t}_$s"; echo "$t $s $pol window-stop $(date -u +%FT%TZ)" >> "$W/runs/exits.txt"; exit 0; fi
    echo "$t $s $pol mem=$mem exit=$e $(date -u +%FT%TZ)" >> "$W/runs/exits.txt"; codes="$codes $e"
    [ $e -eq 0 ] && break
  done
done < "$W/jobs_g8f_U.txt"
echo "WORKER DONE $$ $(date -u +%FT%TZ)" >> "$W/runs/exits.txt"
