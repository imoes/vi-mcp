#!/bin/bash
# PREREG_kit37: answers of runs 34, 35 and 35-S43 (stage B adapters, no training) to eval_kit37.jsonl (320 items) on the RTX 3070 host.
# Started by hand only after the coordinator says "3070 free"; never inside the user's night booking 21:30-06:00 UTC.
# The vision llama-server is stopped for the run and restarted in the EXIT trap, then probed with a real chat request (thinking off,
# no token cap). The answer script is resumable: a stop at the deadline keeps every answer written so far.
B=/data1/claude-wikt/kit37
LOG=$B/run.log
IMG=claude-ft-bench:cuda-gcc
DEADLINE=$(date -u -d "$(date -u +%F) 21:20:00" +%s)
log() { echo "$1 $(date -u +%FT%TZ)" >> $LOG; }
now=$(date -u +%H%M)
if [ "$now" -ge 2130 ] || [ "$now" -lt 0600 ]; then log "NIGHT BOOKING (21:30-06:00 UTC) - abort, nothing touched"; exit 1; fi
log "launcher start"
cd $B && sha256sum -c expected.sha256 >> $LOG 2>&1 || { log "HASH-MISMATCH - abort"; exit 1; }
# the slot is ours only if the vision server is up and is the only GPU user; otherwise abort WITHOUT touching it (no trap yet)
if ! docker ps --format '{{.Names}}' | grep -qx 'llama-server'; then log "BUSY: llama-server is not running (another job holds the GPU) - abort, nothing touched"; exit 1; fi
others=$(docker ps --format '{{.Names}}' | grep -vxE 'llama-server|searxng-core|searxng-valkey' | tr '\n' ' ')
if [ -n "$others" ]; then log "BUSY: other containers run: $others- abort, nothing touched"; exit 1; fi
apps=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader | wc -l)
if [ "$apps" -gt 1 ]; then log "BUSY: $apps GPU compute processes - abort, nothing touched"; exit 1; fi
probe() {
  for i in $(seq 1 60); do
    r=$(curl -s -m 60 http://127.0.0.1:8000/v1/chat/completions -H 'Content-Type: application/json' \
        -d '{"messages":[{"role":"user","content":"Reply with the single word OK."}],"chat_template_kwargs":{"enable_thinking":false}}')
    if echo "$r" | grep -q '"choices"'; then log "probe ok: $(echo "$r" | grep -o '"content":"[^"]*"' | head -1)"; return 0; fi
    sleep 10
  done
  log "PROBE FAILED after 10 min"
}
trap 'docker stop -t 30 $(docker ps -q --filter name=claude-ft-k37) >/dev/null 2>&1; docker start llama-server >/dev/null 2>&1; log "llama-server started"; probe; log "launcher exit"' EXIT
docker stop llama-server >/dev/null 2>&1; log "llama-server stopped"
sleep 5
used=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1)
log "gpu memory used after stop: ${used} MiB"
if [ "${used:-9999}" -gt 1000 ]; then log "GPU NOT FREE - abort"; exit 1; fi
( while [ "$(date -u +%s)" -lt "$DEADLINE" ]; do sleep 30; done
  if docker ps --format '{{.Names}}' | grep -q '^claude-ft-k37'; then log "DEADLINE 21:20 - stopping"; docker stop -t 60 $(docker ps -q --filter name=claude-ft-k37) >/dev/null 2>&1; fi ) &
WD=$!
step() {  # name, adapter dir, answers file
  log "$1 start"
  docker run --rm --name claude-ft-k37-$1 --gpus all --shm-size 2g -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 \
    -v $B:/k -v "$2":/adapter:ro -v /data1/claude-ft-bench/hf:/root/.cache/huggingface -w /k $IMG \
    bash -c "python phil_answers_file.py /adapter eval_kit37.jsonl $3" >> $B/$1.log 2>&1
  rc=$?; log "$1 exit=$rc"
  [ $rc -eq 0 ] || { log "STEP FAILED: $1 - abort"; kill $WD 2>/dev/null; exit 1; }
}
step ans34 /data1/claude-ft-bench/kit34/out/logic answers_run34.jsonl
step ans35 /data1/claude-wikt/kit35_run35/out/logic answers_run35.jsonl
step ans43 /data1/claude-wikt/kit35_s43/out/logic answers_run35s43.jsonl
sha256sum answers_run34.jsonl answers_run35.jsonl answers_run35s43.jsonl >> $LOG 2>&1
kill $WD 2>/dev/null
log "ALL DONE"
