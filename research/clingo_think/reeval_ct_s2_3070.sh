#!/bin/bash
# PREREG_CT_S2_AMEND2 "Runs": evaluate again, from its stored adapter, a run whose training finished but whose evaluation aborted
# (G:1, 30.11.2026). Eval only, no retraining; the same image, mounts and command as run_ct_s2_3070.sh:37,57. Operational, NOT part of
# CODE_S2.sha256: it changes no job, estimate, rule or measurement.
# - Refuses unless code.sha256 and data/DATA_S2.sha256 check, the run has train_done.json + adapter/ and no eval.json, and no
#   claude-* container runs.
# - Hard limit (coordinator, 30.11.2026: 2 h): watchdog_ct_s2_3070.sh stops the container LIMIT_S after the start, kills it 60 s later.
#   The container is named claude-ct-s2-reeval, so the runner's watchdogs (exact name claude-ct-s2) never touch it.
# - The vision llama-server is stopped if it runs and restarted + probed on exit, as the runner does.
# - On exit 0, the sha256 lines of every file of the run are appended to runs/SHA256SUMS, as run_ct_s2_3070.sh:62 does. No counts line.
# usage: reeval_ct_s2_3070.sh JOB_DIR RUN ARM LIMIT_S     e.g. reeval_ct_s2_3070.sh <data root>/…/ct-s2-main G_s1 G 7200
# Log: runs/reeval.log (UTC); container output: runs/<RUN>_reeval.out.
B=$1; RUN=$2; ARM=$3; LIM=$4; d=runs/$RUN; NAME=claude-ct-s2-reeval
[ -n "$LIM" ] || { echo "usage: $0 JOB_DIR RUN ARM LIMIT_S"; exit 2; }
cd "$B" || exit 2; LOG=$B/runs/reeval.log
say() { echo "$(date -u +%FT%T) $*" >> "$LOG"; }
sha256sum -c --quiet code.sha256 >> "$LOG" 2>&1 || { say "HASH-MISMATCH code"; exit 1; }
(cd data && sha256sum -c --quiet DATA_S2.sha256) >> "$LOG" 2>&1 || { say "HASH-MISMATCH data"; exit 1; }
[ -f "$d/train_done.json" ] && [ -d "$d/adapter" ] || { say "refuse $RUN: no finished training in $d"; exit 1; }
[ -f "$d/eval.json" ] && { say "refuse $RUN: $d/eval.json exists"; exit 1; }
docker ps --format '{{.Names}}' | grep -q '^claude-' && { say "refuse $RUN: a claude-* container runs"; exit 1; }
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
t0=$(date -u +%s)
WATCHDOG_LOG=watchdog_reeval.log "$B/watchdog_ct_s2_3070.sh" "$(date -u -d @$((t0 + LIM)) +%FT%TZ)" "$(date -u -d @$((t0 + LIM + 60)) +%FT%TZ)" "$NAME" &
WD=$!
say "start reeval $RUN (arm $ARM, eval only from $d/adapter; hard limit ${LIM}s, watchdog pid $WD)"
R="docker run --rm --name $NAME --gpus all --shm-size 2g -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -v $B:/w -v <data root>/claude-ft-bench/hf:/root/.cache/huggingface -w /w claude-ft-bench:cuda-gcc"
$R python s2.py eval --arm "$ARM" --adapter "$d/adapter" --data data --out "$d/eval.json" >> "$B/runs/${RUN}_reeval.out" 2>&1; rc=$?
say "end reeval $RUN exit=$rc ($(( $(date -u +%s) - t0 ))s)"
if [ $rc -eq 0 ] && [ -f "$d/eval.json" ]; then
  $R sh -c "find $d -type f | sort | xargs sha256sum" >> "$B/runs/SHA256SUMS"; say "sha256 of $d appended to runs/SHA256SUMS"
fi
