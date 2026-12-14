#!/bin/bash
# Z1 step 1 GPU slot on the 3070 host (PLAN_Z1_step1.md), run with setsid nohup:
#   z1_slot_1.sh small    GIVE_UP_ISO HARD_END_ISO   -> R3r (adapter, 0-shot) then base (2-shot) greedy reads of all fresh5 questions
#   z1_slot_1.sh teacher8 GIVE_UP_ISO HARD_END_ISO   -> Qwen3-8B Q4_K_M served locally: P1 smoke test on 2 TRAIN paragraphs, then the
#                                                       cells 8-P0 and 8-P1 on the teacher subset S (ids_S.json)
# Starts only when ALL hold: no claude-* container; no z3q.py; no GPU compute process except the vision llama-server; the vision
# server answers a real chat request. Gives up at GIVE_UP. Input hashes are checked against expected_1.sha256 before the GPU is used.
# Reads end at HARD_END (question boundary for the teacher reads; a timeout for the 0.6B reads, which resume). The EXIT trap ALWAYS
# removes this script's containers, restarts the vision server (if this script stopped it) and probes it with a real chat request.
# Everything is logged with UTC times to $W/slot_1.log.
set -u
MODE=$1; W=/data1/claude-wikt/z1step1; LOG=$W/slot_1.log
GIVE_UP=$(date -u -d "$2" +%s); HARD_END=$(date -u -d "$3" +%s); HARD_ISO="$3"
log() { echo "$(date -u +%FT%TZ) [$MODE] $*" >> $LOG; }
chat_probe() {
  curl -s -m 120 localhost:8000/v1/chat/completions -H 'Content-Type: application/json' \
    -d '{"messages":[{"role":"user","content":"Reply with exactly: OK"}],"chat_template_kwargs":{"enable_thinking":false}}' \
    2>/dev/null | python3 -c "import json,sys
try:
    r = json.load(sys.stdin); print(repr(r['choices'][0]['message']['content']), r['choices'][0]['finish_reason'])
except Exception:
    pass"
}
stopped_vision=0
restore() {
  docker rm -f claude-z1-s1-small claude-z1-s1-8b >/dev/null 2>&1 && log "step 1 containers removed"
  if [ $stopped_vision = 1 ]; then
    docker start llama-server >/dev/null 2>&1 && log "vision llama-server started" || log "vision llama-server start FAILED"
    answer=""
    for i in $(seq 40); do answer=$(chat_probe); [ -n "$answer" ] && break; sleep 15; done
    if [ -n "$answer" ]; then log "vision chat probe OK: $answer"; else log "vision chat probe FAILED after 10 min"; fi
  fi
  log "z1_slot_1 exit"
}
trap restore EXIT
log "waiting (give up $2, hard end $3)"
while :; do
  [ $(date -u +%s) -ge $GIVE_UP ] && { log "GAVE UP: start conditions not met before $2; nothing started"; exit 1; }
  z3=$(pgrep -f '[z]3q\.py' | wc -l)
  cc=$(docker ps --format '{{.Names}}' | grep -c '^claude-')
  vis=$(docker ps --format '{{.Names}}' | grep -c '^llama-server$')
  vpid=$(docker top llama-server -eo pid 2>/dev/null | tail -n +2 | tr '\n' '|'); other=0
  for p in $(nvidia-smi --query-compute-apps=pid --format=csv,noheader); do echo "|$vpid" | grep -q "|$p|" || other=$((other+1)); done
  probe=""; [ $z3 = 0 ] && [ $cc = 0 ] && [ $vis = 1 ] && [ $other = 0 ] && probe=$(chat_probe)
  log "check: z3q=$z3 claude_containers=$cc vision_running=$vis non_vision_gpu_apps=$other probe=${probe:-none}"
  [ -n "$probe" ] && break
  sleep 60
done
log "start conditions met; GPU before: $(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader)"
cd $W && sha256sum -c expected_1.sha256 >> $LOG 2>&1 || { log "HASH-MISMATCH"; exit 1; }
docker stop llama-server >/dev/null && stopped_vision=1 && log "VISION STOPPED"
if [ "$MODE" = small ]; then
  for run in "r3r --adapter /adapter --shots 0" "base --shots 2"; do
    set -- $run; name=$1; shift
    left=$(( HARD_END - $(date -u +%s) )); [ $left -le 60 ] && { log "no time left before $name"; exit 1; }
    log "reader $name start, timeout ${left}s"
    timeout $left docker run --rm --name claude-z1-s1-small --gpus all --shm-size 2g -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 \
      -v $W:/o -v /data1/claude-wikt/kitR3r/out/sft:/adapter:ro -v /data1/claude-ft-bench/hf:/root/.cache/huggingface -w /o \
      claude-ft-bench:cuda-gcc python q1_read_v2.py dev_fresh5_400.json read_fresh5_$name.jsonl --per-type 100 --seed 11 "$@" \
      > $W/reader_$name.log 2>&1
    rc=$?
    log "reader $name exit=$rc ($( [ $rc = 124 ] && echo 'HARD_END reached' || echo done)); questions read: $(wc -l < $W/read_fresh5_$name.jsonl 2>/dev/null || echo 0)"
    [ $rc = 0 ] || exit 1
  done
elif [ "$MODE" = teacher8 ]; then
  docker run -d --name claude-z1-s1-8b --user $(id -u):$(id -g) --gpus all -p 127.0.0.1:18094:8080 -v ~/vifacts/models:/m:ro \
    ghcr.io/ggml-org/llama.cpp:server-cuda -m /m/Qwen3-8B-Q4_K_M.gguf --host 0.0.0.0 --port 8080 --n-gpu-layers 99 \
    --ctx-size 8192 --parallel 1 --flash-attn on --jinja >/dev/null || { log "8B start failed"; exit 1; }
  for i in $(seq 60); do curl -s -m 5 localhost:18094/health | grep -q ok && break; sleep 5; done
  curl -s -m 5 localhost:18094/health | grep -q ok || { log "8B not healthy"; exit 1; }
  log "8B ready; GPU: $(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader)"
  python3 -I q1_read_teacher1.py smoke_train2.json smoke_P1.jsonl --ids smoke_ids.json --url http://127.0.0.1:18094 --prompt P1 \
    > $W/smoke.log 2>&1
  log "P1 smoke on 2 TRAIN paragraphs exit=$?; $(python3 -c "import json
for l in open('smoke_P1.jsonl'):
    r = json.loads(l)
    for d in r['reads']: print(d['title'], len(d['triples']), 'triples', 'loop' if d['stats'].get('stopped_repetition') else '')" 2>&1 | tr '\n' ';')"
  for p in P0 P1; do
    log "cell 8-$p start"
    python3 -I q1_read_teacher1.py dev_fresh5_400.json teacher8_$p.jsonl --ids ids_S.json --url http://127.0.0.1:18094 --prompt $p \
      --stop-at "$HARD_ISO" > $W/teacher8_$p.log 2>&1
    log "cell 8-$p exit=$?; last line: $(tail -1 $W/teacher8_$p.log); questions read: $(wc -l < $W/teacher8_$p.jsonl 2>/dev/null || echo 0)"
  done
fi
