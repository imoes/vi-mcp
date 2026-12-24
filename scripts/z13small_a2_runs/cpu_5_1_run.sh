#!/bin/bash
# PREREG_Z13_SMALL_2 §5.1: CPU eligibility of X1-2 and X1-L with the seed-1 model on dev2, production host, coordinator slot 14:00–15:00Z.
set -u
B=/var/tmp/z13small-cpu-a2; cd $B/code
log(){ echo "$(date -u +%FT%TZ) $*" | tee -a $B/logs/run.log; }
check(){ L=$(cut -d" " -f1-3 /proc/loadavg); H=$(curl -s -m 5 http://127.0.0.1:8765/health); D=$(docker ps --format "{{.Names}} {{.Status}}" | grep -E "^llama-" | tr "\n" ";"); log "$1 load=[$L] health=[$H] vi-mcp=$(systemctl is-active vi-mcp) llama=[$D]"; }
for ARM in X1-2 X1-L; do
  L1=$(cut -d" " -f1 /proc/loadavg); N=$(nproc)
  awk -v l="$L1" -v n="$N" "BEGIN{exit !(l < n)}" || { log "STOP load $L1 >= $N"; exit 3; }
  H=$(curl -s -m 5 http://127.0.0.1:8765/health); case "$H" in ok*) ;; *) log "STOP health [$H]"; exit 4;; esac
  check "pre $ARM"
  setsid -w nohup systemd-run --user --scope -q -p MemoryMax=8G -p MemorySwapMax=0 nice -n 10 env OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 HF_HUB_OFFLINE=1 HF_HOME=$B/hf-home \
    ../venv/bin/python -I scripts/z13small_a2.py cpu ../dev2 ../out_$ARM --x-dir ../X1_seed1 --model-sha 146fee55c345ac86a820e8b374a879020f4a8112bcc22018787874e5c245f904 --arm $ARM --warmup 20 \
    > $B/logs/cpu_$ARM.log 2>&1 < /dev/null
  rc=$?; log "end $ARM rc=$rc $(tail -1 $B/logs/cpu_$ARM.log | cut -c1-300)"
  check "post $ARM"
  [ $rc -eq 0 ] || exit 5
done
cd $B && sha256sum out_X1-2/latency.jsonl out_X1-2/cpu.json out_X1-L/latency.jsonl out_X1-L/cpu.json | tee -a logs/run.log
log "done"
