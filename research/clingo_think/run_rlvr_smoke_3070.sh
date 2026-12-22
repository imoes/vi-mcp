#!/bin/bash
# PREREG_CT_Z12_RLVR (draft) §8 smoke test on the RTX 3070 (coordinator ack 06.12.2026 ~20:05Z; user decision: no RunPod, own GPU).
# V then R, 20 steps each, seed 90, start adapter CT-S2 GR s0 (read-only mount), training prompts only, NOT scored.
# Kit directory layout: clingo_think/{ct_rlvr.py, ct_rlvr_train.py, s2_score.py}, symbolic_regression/z3/z3q.py, data/train_items.jsonl,
# watchdog_ct_s2_3070.sh. Output: out/<arm>/ (log.jsonl with elapsed_s and peak_mem_gb per step, done.json), out/smoke.log (UTC).
# usage: run_rlvr_smoke_3070.sh STOP_AT KILL_AT      e.g. 2026-12-06T21:05:00Z 2026-12-06T21:06:00Z
# - The vision llama-server is stopped once and restarted + probed on exit (trap), as in run_z12_l1_3070.sh.
# - No arm starts after STOP_AT; the watchdog stops the container at STOP_AT and kills it at KILL_AT.
B=$(cd "$(dirname "$0")" && pwd); mkdir -p "$B/out" "$B/runs"; LOG=$B/out/smoke.log; NAME=claude-rlvr-smoke
STOP=$(date -u -d "$1" +%s) || exit 2; KILL_AT=$2
ADAPTER=<data root>/ct-s2-main/runs/GR_s0/adapter
say() { echo "$(date -u +%FT%T) $*" >> "$LOG"; }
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
WATCHDOG_LOG=watchdog_smoke.log "$B/watchdog_ct_s2_3070.sh" "$1" "$KILL_AT" "$NAME" &
WD=$!
say "smoke start, stop at $1 (watchdog pid $WD)"
R="docker run --rm --name $NAME --gpus all --shm-size 2g -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -v $B:/k -v $ADAPTER:/adapter:ro -v <data root>/claude-ft-bench/hf:/root/.cache/huggingface -w /k/clingo_think claude-ft-bench:cuda-gcc"
for arm in V R; do
  [ "$(date -u +%s)" -lt "$STOP" ] || { say "slot end; arm $arm not started"; break; }
  say "start $arm"
  $R python ct_rlvr_train.py --arm $arm --seed 90 --adapter /adapter --data /k/data --out /k/out/$arm --steps 20 --prompts 200 --smoke \
    >> "$B/out/$arm.out" 2>&1
  say "end $arm exit=$?"
done
say "smoke end"
