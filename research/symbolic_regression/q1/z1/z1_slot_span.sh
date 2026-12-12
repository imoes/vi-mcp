#!/bin/bash
# Z1 span chooser (PLAN_Z1_span.md), GPU slot on the 3070 host: arm U (DeBERTa-v3-base with a seeded untrained span head, seed 0),
# then arm T trained with seeds 1, 2, 3 (span_train.py; 33,059 TRAIN rows, 2 epochs each), each writing start/end logits for the
# 1,000 gate rows. No generation, no Qwen.
# Run with setsid nohup:  z1_slot_span.sh GIVE_UP_ISO HARD_END_ISO [KIT_DIR]   (KIT_DIR = W, default $HOME/z1span)
# Kit W: span_train.py, train_rows.jsonl, gate_rows.jsonl, model/config.json, model/model.safetensors, expected_span.sha256 (their
# sha256, from PLAN_Z1_span.sha256 and DATA_Z1_span.sha256).
# Start conditions as z1_slot_pdr.sh: nvidia-smi answers, no claude-* container, no z3q.py, no GPU compute process, 5 GB free disk.
# Pins: expected_span.sha256, image id. A step that finished (out/<ARM>/log.json present) is skipped on a rerun.
# Amendment 11.12.2026 (coordinator release 14:21:42Z): PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True after T3 died with a
# CUDA OOM from fragmentation at 14:20:27Z; it changes only the CUDA allocator. U, T1 and T2 ran without it.
set -u
W=${3:-$HOME/z1span}; LOG=$W/slot_span.log
GIVE_UP=$(date -u -d "$1" +%s); HARD_END=$(date -u -d "$2" +%s)
IMG=claude-ft-bench:cuda-gcc
IMG_ID=sha256:cd9009f18d7086fca324ac4600222302d321364d966bba727764983459be0c84
NAME=claude-z1-span
log() { echo "$(date -u +%FT%TZ) $*" >> $LOG; }
trap 'docker rm -f $NAME >/dev/null 2>&1; kill ${SMI:-0} 2>/dev/null; log "z1_slot_span exit"' EXIT
log "waiting (give up $1, hard end $2)"
while :; do
  [ $(date -u +%s) -ge $GIVE_UP ] && { log "GAVE UP: nothing started"; exit 1; }
  smi=$(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader 2>&1); rc=$?
  z3=$(pgrep -f '[z]3q\.py' | wc -l); cc=$(docker ps --format '{{.Names}}' | grep -c '^claude-')
  apps=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null | grep -c .)
  free=$(df --output=avail -BG $W | tail -1 | tr -dc 0-9)
  log "check: nvidia_smi_rc=$rc ($smi) z3q=$z3 claude_containers=$cc gpu_compute_apps=$apps free_GB=$free"
  [ $rc = 0 ] && [ $z3 = 0 ] && [ $cc = 0 ] && [ $apps = 0 ] && [ $free -ge 5 ] && break
  sleep 60
done
cd $W && sha256sum -c expected_span.sha256 >> $LOG 2>&1 || { log "HASH-MISMATCH"; exit 1; }
id=$(docker image inspect --format '{{.Id}}' $IMG 2>&1); [ "$id" = "$IMG_ID" ] || { log "IMAGE-MISMATCH $id"; exit 1; }
log "pins ok"
( while :; do nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits >> $W/memory.log 2>/dev/null; sleep 5; done ) & SMI=$!
run() {  # NAME COMMAND...: one container step, output readable for all
  n=$1; shift
  [ -f $W/out/$n/log.json ] && { log "$n already done, skipped"; return; }
  left=$(( HARD_END - $(date -u +%s) )); [ $left -le 60 ] && { log "no time left before $n"; exit 1; }
  log "$n start"; t0=$(date -u +%s)
  timeout $left docker run --rm --name $NAME --gpus all --shm-size 2g --network none -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -v $W:/o -w /o $IMG \
    bash -c '"$@"; rc=$?; chmod -R a+rwX /o/out 2>/dev/null; exit $rc' x "$@" >> $W/$n.log 2>&1
  rc=$?; secs=$(( $(date -u +%s) - t0 )); log "$n exit=$rc seconds=$secs"
  [ $rc = 0 ] || exit 1
}
mkdir -p $W/out
run U python span_train.py untrained gate_rows.jsonl model 0 out/U
for s in 1 2 3; do run T$s python span_train.py train train_rows.jsonl gate_rows.jsonl model $s out/T$s; done
for f in out/*/gate_logits.jsonl; do log "lines $f $(wc -l < $f)"; done
(sha256sum out/*/gate_logits.jsonl out/*/log.json) >> $LOG
log "ALL DONE, peak memory $(sort -n memory.log | tail -1) MiB"
