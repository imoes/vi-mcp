#!/bin/bash
# Z1 levers test, GPU slot on the 3070 host (PREREG_Z1_levers.md §3). A copy of z1_slot_1.sh, changed only where the prereg needs it:
#   - fresh6 inputs; the teacher reads cell 8-P0 only, on ALL questions in the order of teacher_order.json (S first);
#   - pins checked before the GPU is used: input hashes (expected_6.sha256), both image ids, the GGUF's sha256, and the R3r adapter's
#     sha256 INSIDE the container (the file is root-owned) — any mismatch stops the slot before a single read;
#   - nvidia-smi must answer without error (no driver/library mismatch);
#   - the vision server stays off for good (user decision 06.12.2026): no stop/restart; a running vision server is a "busy" GPU.
# Run with setsid nohup, as the user that owns ~/vifacts/models:
#   z1_slot_6.sh small    GIVE_UP_ISO HARD_END_ISO   -> R3r (adapter, 0-shot) then base (2-shot) greedy reads of all fresh6 questions
#   z1_slot_6.sh teacher8 GIVE_UP_ISO HARD_END_ISO   -> Qwen3-8B Q4_K_M served locally, cell 8-P0 on --ids teacher_order.json
# Starts only when ALL hold: no claude-* container; no z3q.py; no GPU compute process; nvidia-smi works. Gives up at GIVE_UP.
# Reads end at HARD_END (question boundary for the teacher; a timeout for the 0.6B reads, which resume). The EXIT trap always removes
# this script's containers. Everything is logged with UTC times to $W/slot_6.log.
set -u
MODE=$1; W=/data1/claude-wikt/z1fresh6; LOG=$W/slot_6.log
GIVE_UP=$(date -u -d "$2" +%s); HARD_END=$(date -u -d "$3" +%s); HARD_ISO="$3"
IMG_SMALL=claude-ft-bench:cuda-gcc
IMG_SMALL_ID=sha256:cd9009f18d7086fca324ac4600222302d321364d966bba727764983459be0c84
IMG_LLAMA=ghcr.io/ggml-org/llama.cpp:server-cuda
IMG_LLAMA_ID=sha256:c6fd6053d3b6a1a54849ab5468971cf3ae03fbf3d72fdfb25a1f862e320cace3
GGUF=$HOME/vifacts/models/Qwen3-8B-Q4_K_M.gguf
GGUF_SHA=d98cdcbd03e17ce47681435b5150e34c1417f50b5c0019dd560e4882c5745785
ADAPTER_DIR=/data1/claude-wikt/kitR3r/out/sft
ADAPTER_SHA=f94be8b97527433dcdd8a390193ee67a130e20f593b66931dedf05c1b015d002
HF=/data1/claude-ft-bench/hf
log() { echo "$(date -u +%FT%TZ) [$MODE] $*" >> $LOG; }
restore() {
  docker rm -f claude-z1-s6-small claude-z1-s6-8b >/dev/null 2>&1 && log "slot 6 containers removed"
  log "z1_slot_6 exit"
}
trap restore EXIT
log "waiting (give up $2, hard end $3)"
while :; do
  [ $(date -u +%s) -ge $GIVE_UP ] && { log "GAVE UP: start conditions not met before $2; nothing started"; exit 1; }
  smi=$(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader 2>&1); smi_rc=$?
  z3=$(pgrep -f '[z]3q\.py' | wc -l)
  cc=$(docker ps --format '{{.Names}}' | grep -c '^claude-')
  apps=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null | grep -c .)
  log "check: nvidia_smi_rc=$smi_rc ($smi) z3q=$z3 claude_containers=$cc gpu_compute_apps=$apps"
  [ $smi_rc = 0 ] && [ $z3 = 0 ] && [ $cc = 0 ] && [ $apps = 0 ] && break
  sleep 60
done
log "start conditions met; GPU before: $smi"
cd $W && sha256sum -c expected_6.sha256 >> $LOG 2>&1 || { log "HASH-MISMATCH (inputs)"; exit 1; }
if [ "$MODE" = small ]; then
  id=$(docker image inspect --format '{{.Id}}' $IMG_SMALL 2>&1)
  [ "$id" = "$IMG_SMALL_ID" ] || { log "IMAGE-MISMATCH $IMG_SMALL: $id"; exit 1; }
  a=$(docker run --rm -v $ADAPTER_DIR:/adapter:ro $IMG_SMALL sha256sum /adapter/adapter_model.safetensors 2>&1 | cut -d' ' -f1)
  [ "$a" = "$ADAPTER_SHA" ] || { log "ADAPTER-MISMATCH: $a"; exit 1; }
  log "pins ok: image $id, adapter $a"
  for run in "r3r --adapter /adapter --shots 0" "base --shots 2"; do
    set -- $run; name=$1; shift
    left=$(( HARD_END - $(date -u +%s) )); [ $left -le 60 ] && { log "no time left before $name"; exit 1; }
    log "reader $name start, timeout ${left}s"
    timeout $left docker run --rm --name claude-z1-s6-small --gpus all --shm-size 2g -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 \
      -v $W:/o -v $ADAPTER_DIR:/adapter:ro -v $HF:/root/.cache/huggingface -w /o \
      $IMG_SMALL python q1_read_v2.py dev_fresh6_400.json read_fresh6_$name.jsonl --per-type 100 --seed 11 "$@" \
      > $W/reader_$name.log 2>&1
    rc=$?
    log "reader $name exit=$rc ($( [ $rc = 124 ] && echo 'HARD_END reached' || echo done)); questions read: $(wc -l < $W/read_fresh6_$name.jsonl 2>/dev/null || echo 0)"
    [ $rc = 0 ] || exit 1
  done
elif [ "$MODE" = teacher8 ]; then
  [ -s $W/teacher_order.json ] || { log "teacher_order.json missing: run z1_levers.py sample first"; exit 1; }
  id=$(docker image inspect --format '{{.Id}}' $IMG_LLAMA 2>&1)
  [ "$id" = "$IMG_LLAMA_ID" ] || { log "IMAGE-MISMATCH $IMG_LLAMA: $id"; exit 1; }
  g=$(sha256sum $GGUF | cut -d' ' -f1)
  [ "$g" = "$GGUF_SHA" ] || { log "GGUF-MISMATCH: $g"; exit 1; }
  log "pins ok: image $id, gguf $g"
  docker run -d --name claude-z1-s6-8b --user $(id -u):$(id -g) --gpus all -p 127.0.0.1:18094:8080 -v $HOME/vifacts/models:/m:ro \
    $IMG_LLAMA_ID -m /m/Qwen3-8B-Q4_K_M.gguf --host 0.0.0.0 --port 8080 --n-gpu-layers 99 \
    --ctx-size 8192 --parallel 1 --flash-attn on --jinja >/dev/null || { log "8B start failed"; exit 1; }
  for i in $(seq 60); do curl -s -m 5 localhost:18094/health | grep -q ok && break; sleep 5; done
  curl -s -m 5 localhost:18094/health | grep -q ok || { log "8B not healthy"; exit 1; }
  log "8B ready; GPU: $(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader)"
  log "cell 8-P0 start"
  python3 -I q1_read_teacher1.py dev_fresh6_400.json teacher8_P0.jsonl --ids teacher_order.json --url http://127.0.0.1:18094 --prompt P0 \
    --stop-at "$HARD_ISO" > $W/teacher8_P0.log 2>&1
  log "cell 8-P0 exit=$?; last line: $(tail -1 $W/teacher8_P0.log); questions read: $(wc -l < $W/teacher8_P0.jsonl 2>/dev/null || echo 0)"
fi
