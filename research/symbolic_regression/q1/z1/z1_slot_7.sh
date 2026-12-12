#!/bin/bash
# Z1 fresh7, GPU slot on the 3070 host (PREREG_Z1_fresh7.md): the 0.6B list reads. Run with setsid nohup:  z1_slot_7.sh GIVE_UP_ISO HARD_END_ISO
# Same start conditions and pins as z1_slot_6.sh (mode small): nvidia-smi answers, no claude-* container, no z3q.py, no GPU compute process; input hashes,
# image id, the R3r adapter's sha256 inside the container, the base model's snapshot. Vision server untouched. Inference only.
# A rerun resumes: q1_read_v2.py skips the questions it has read.
set -u
W=/data1/claude-wikt/z1fresh7; LOG=$W/slot_7.log; HF=/data1/claude-ft-bench/hf
GIVE_UP=$(date -u -d "$1" +%s); HARD_END=$(date -u -d "$2" +%s)
IMG=claude-ft-bench:cuda-gcc
IMG_ID=sha256:cd9009f18d7086fca324ac4600222302d321364d966bba727764983459be0c84
ADAPTER_DIR=/data1/claude-wikt/kitR3r/out/sft
ADAPTER_SHA=f94be8b97527433dcdd8a390193ee67a130e20f593b66931dedf05c1b015d002
SNAP=c1899de289a04d12100db370d81485cdf75e47ca
log() { echo "$(date -u +%FT%TZ) $*" >> $LOG; }
trap 'docker rm -f claude-z1-s7-small >/dev/null 2>&1; log "z1_slot_7 exit"' EXIT
log "waiting (give up $1, hard end $2)"
while :; do
  [ $(date -u +%s) -ge $GIVE_UP ] && { log "GAVE UP: nothing started"; exit 1; }
  smi=$(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader 2>&1); rc=$?
  z3=$(pgrep -f '[z]3q\.py' | wc -l); cc=$(docker ps --format '{{.Names}}' | grep -c '^claude-')
  apps=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null | grep -c .)
  log "check: nvidia_smi_rc=$rc ($smi) z3q=$z3 claude_containers=$cc gpu_compute_apps=$apps"
  [ $rc = 0 ] && [ $z3 = 0 ] && [ $cc = 0 ] && [ $apps = 0 ] && break
  sleep 60
done
cd $W && sha256sum -c expected_7.sha256 >> $LOG 2>&1 || { log "HASH-MISMATCH"; exit 1; }
id=$(docker image inspect --format '{{.Id}}' $IMG 2>&1); [ "$id" = "$IMG_ID" ] || { log "IMAGE-MISMATCH $id"; exit 1; }
s=$(cat $HF/hub/models--Qwen--Qwen3-0.6B/refs/main 2>&1); [ "$s" = "$SNAP" ] || { log "SNAPSHOT-MISMATCH $s"; exit 1; }
a=$(docker run --rm -v $ADAPTER_DIR:/adapter:ro $IMG sha256sum /adapter/adapter_model.safetensors 2>&1 | cut -d' ' -f1)
[ "$a" = "$ADAPTER_SHA" ] || { log "ADAPTER-MISMATCH $a"; exit 1; }
log "pins ok"
for run in "r3r --adapter /adapter --shots 0" "base --shots 2"; do
  set -- $run; name=$1; shift
  left=$(( HARD_END - $(date -u +%s) )); [ $left -le 60 ] && { log "no time left before $name"; exit 1; }
  log "reader $name start"
  timeout $left docker run --rm --name claude-z1-s7-small --gpus all --shm-size 2g -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 \
    -v $W:/o -v $ADAPTER_DIR:/adapter:ro -v $HF:/root/.cache/huggingface -w /o \
    $IMG python q1_read_v2.py dev_fresh7_800.json read_fresh7_$name.jsonl --per-type 200 --seed 11 "$@" >> $W/reader_$name.log 2>&1
  rc=$?; log "reader $name exit=$rc rows=$(wc -l < $W/read_fresh7_$name.jsonl 2>/dev/null || echo 0)"
  [ $rc = 0 ] || exit 1
done
