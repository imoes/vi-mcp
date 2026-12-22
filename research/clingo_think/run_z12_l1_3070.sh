#!/bin/bash
# PREREG_CT_Z12_L1 runner (RTX 3070): the frozen S2 code (s2.py train / eval / audit) on the lever-1 data directory.
# Job directory: s2.py, s2_score.py, s2_data.py, z3q.py, s1a_common.py, ct_s0.py, clingo_run_portable.py + code.sha256 (the S2 code
# hashes, unchanged), watchdog_ct_s2_3070.sh, this runner + CODE_Z12_L1_RUN.sha256, data/ with DATA_Z12_L1.sha256.
# usage: run_z12_l1_3070.sh DEADLINE_UTC JOB...     JOB = audit | GR:S | D:S     (arm GR = GR-P, D = D-P of the prereg)
# - audit: s2.py audit --data data (per-arm budgets -> data/audit.json); run once, before DATA_Z12_L1.sha256 is completed.
# - GR:S / D:S: train + eval as run_ct_s2_3070.sh does; outputs runs/<arm>P_s<S>/; refuses an existing eval.json.
# - Hard kill at DEADLINE_UTC by watchdog_ct_s2_3070.sh on the container name claude-ct-z12-l1; no job starts after it.
# - The vision llama-server is stopped once (logged) and restarted + probed on exit (logged).
# - No counts line: results are read only after the coordinator's recount. Log: runs/queue.log (UTC).
B=$(cd "$(dirname "$0")" && pwd); LOG=$B/runs/queue.log; mkdir -p "$B/runs"; NAME=claude-ct-z12-l1
DL=$(date -u -d "$1" +%s) || exit 2; shift
say() { echo "$(date -u +%FT%T) $*" >> "$LOG"; }
cd "$B" && sha256sum -c --quiet code.sha256 >> "$LOG" 2>&1 || { say "HASH-MISMATCH code.sha256"; exit 1; }
sha256sum -c --quiet CODE_Z12_L1_RUN.sha256 >> "$LOG" 2>&1 || { say "HASH-MISMATCH CODE_Z12_L1_RUN.sha256"; exit 1; }
if [ "$*" != audit ]; then
  (cd data && sha256sum -c --quiet DATA_Z12_L1.sha256) >> "$LOG" 2>&1 || { say "HASH-MISMATCH data"; exit 1; }
fi
docker ps --format '{{.Names}}' | grep -q '^claude-' && { say "refuse: a claude-* container runs"; exit 1; }
WAS_RUNNING=0
if docker ps --format '{{.Names}}' | grep -qx llama-server; then WAS_RUNNING=1; fi
WD=""
restart() {
  [ -n "$WD" ] && kill "$WD" 2>/dev/null
  [ "$WAS_RUNNING" = 1 ] || { say "llama-server was not running before; left as is"; return; }
  docker start llama-server >/dev/null; say "llama-server started"
  for i in $(seq 1 60); do
    r=$(curl -s -m 60 http://127.0.0.1:8000/v1/chat/completions -H 'Content-Type: application/json' \
      -d '{"messages":[{"role":"user","content":"Reply with the single word OK."}],"chat_template_kwargs":{"enable_thinking":false}}')
    if echo "$r" | grep -q '"content"'; then say "llama-server probe OK: $(echo "$r" | grep -o '"content":"[^"]*"' | head -1)"; return; fi
    sleep 10
  done
  say "llama-server probe FAILED after 10 min"
}
trap restart EXIT
if [ "$WAS_RUNNING" = 1 ]; then docker stop llama-server >/dev/null; say "llama-server stopped"; fi
WATCHDOG_LOG=watchdog_z12_l1.log "$B/watchdog_ct_s2_3070.sh" "$(date -u -d @$DL +%FT%TZ)" "$(date -u -d @$((DL + 60)) +%FT%TZ)" "$NAME" &
WD=$!
say "queue start, deadline $(date -u -d @$DL +%FT%T) (watchdog pid $WD), jobs: $*"
R="docker run --rm --name $NAME --gpus all --shm-size 2g -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -v $B:/w -v <data root>/claude-ft-bench/hf:/root/.cache/huggingface -w /w claude-ft-bench:cuda-gcc"
for job in "$@"; do
  [ "$(date -u +%s)" -lt "$DL" ] || { say "deadline reached; $job not started"; break; }
  if [ "$job" = audit ]; then
    [ -f data/audit.json ] && { say "skip audit: data/audit.json exists"; continue; }
    say "start audit"; $R python s2.py audit --data data >> "$B/runs/audit.out" 2>&1; say "end audit exit=$?"; continue
  fi
  arm=${job%%:*}; s=${job#*:}; d=runs/${arm}P_s$s
  case $arm in D|GR) ;; *) say "unknown job $job"; continue;; esac
  [ -f "$d/eval.json" ] && { say "skip $job: $d/eval.json exists"; continue; }
  if [ -d "$d" ]; then $R sh -c "rm -rf $d"; say "removed unfinished $d (technical failure earlier; rerun from scratch)"; fi
  say "start $job"
  $R sh -c "python s2.py train --arm $arm --seed $s --data data --out $d && python s2.py eval --arm $arm --adapter $d/adapter --data data --out $d/eval.json" >> "$B/runs/${arm}P_s$s.out" 2>&1
  rc=$?; say "end $job exit=$rc"
  [ $rc -eq 0 ] && $R sh -c "find $d -type f | sort | xargs sha256sum" >> "$B/runs/SHA256SUMS"
done
say "queue end"
