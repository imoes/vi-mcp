#!/bin/bash
# PREREG_Z2_HY arm G: gp2 U on g8h. binder_g/g8f_gp2_run.sh with g8h's files and the coordinator's limits (2026-12-01): nice 19,
# MemoryMax 4G only (no 8 GB third try: a job killed by memory twice is CENSOR), OMP 1. Frozen gp2_arms_d1.py of G8d-1, policy U, budget 15,000.
# usage: run_gp2_g8h.sh W CODE CUTOFF_UTC   (W = work dir holding blind_tasks.py, g8h.sha256, jobs_g8h_U.txt, runs/; CODE = the frozen
# G8d-1 code dir with d1.sha256, whose clingo copy is CODE/../../clingo_copy as in G8d-1/g8e; CUTOFF e.g. 2026-11-23T21:15)
# Start one worker per allowed process. Per job: 1 thread, nice, 4 GB scope, cap min(14400 s, seconds to CUTOFF); no start within
# 600 s of CUTOFF. A job stopped by the CUTOFF is no try: its claim is released and it reruns from scratch later (log "window").
# A failed run is retried once at 4 GB; a job killed by memory (exit 137) both times gets one run at 8 GB; then it is CENSOR.
W=$1; CODE=$2; CUT=$(date -u -d "$3" +%s); PY=${PY:-python3}
mkdir -p "$W/runs"; cd "$CODE" || exit 1
sha256sum -c d1.sha256 > "$W/runs/hashcheck_code.txt" 2>&1 || { echo "HASH-MISMATCH code" >> "$W/runs/exits.txt"; exit 1; }
(cd "$W" && sha256sum -c g8h.sha256 > runs/hashcheck_g8h.txt 2>&1) || { echo "HASH-MISMATCH g8h" >> "$W/runs/exits.txt"; exit 1; }
mkdir -p "$W/runs/.claims"
while read t s pol; do
  [ -f "$W/runs/${t}_${s}_$pol.json" ] && continue
  mkdir "$W/runs/.claims/${t}_$s" 2>/dev/null || continue
  codes=""
  for mem in 4G 4G; do
    left=$(( CUT - $(date -u +%s) ))
    if [ $left -lt 600 ]; then rmdir "$W/runs/.claims/${t}_$s"; echo "$t $s $pol window-no-start $(date -u +%FT%TZ)" >> "$W/runs/exits.txt"; exit 0; fi
    cap=$(( left < 14400 ? left : 14400 ))
    PYTHONPATH=$CODE/../../clingo_copy OMP_NUM_THREADS=1 timeout $cap systemd-run --user --scope -q -p MemoryMax=$mem -p MemorySwapMax=0 \
      nice -n 19 $PY gp2_arms_d1.py $t $s $W/runs --policy $pol --tasks-module $W --budget 15000 > $W/runs/${t}_${s}_$pol.out 2>&1
    e=$?
    if [ $e -eq 124 ] && [ $cap -lt 14400 ]; then rmdir "$W/runs/.claims/${t}_$s"; echo "$t $s $pol window-stop $(date -u +%FT%TZ)" >> "$W/runs/exits.txt"; exit 0; fi
    echo "$t $s $pol mem=$mem exit=$e $(date -u +%FT%TZ)" >> "$W/runs/exits.txt"; codes="$codes $e"
    [ $e -eq 0 ] && break
  done
done < "$W/jobs_g8h_U.txt"
echo "WORKER DONE $$ $(date -u +%FT%TZ)" >> "$W/runs/exits.txt"
