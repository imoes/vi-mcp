#!/bin/bash
# Z1 predicate-directed recovery (PLAN_Z1_pdr.md), GPU slot on the 3070 host: the reads of arm D (the solver-named fact as answer prefix),
# N2 (RE2 re-read, no prefix) and X (a seeded random relation), 103 items each, with reader A1 (mounted read-only). No training.
# Run with setsid nohup:  z1_slot_pdr.sh GIVE_UP_ISO HARD_END_ISO [KIT_DIR]   (KIT_DIR = W, default /data1/claude-wikt/z1pdr)
# Kit W: reask_read.py, qread_rows.py, items_D.json, items_N2.json, items_X.json, expected_pdr.sha256 (their sha256, from PLAN_Z1_pdr.sha256
# and ITEMS_Z1_pdr.sha256).
# Start conditions as z1_slot_distract.sh: nvidia-smi answers, no claude-* container, no z3q.py, no GPU compute process, 5 GB free disk.
# Pins: expected_pdr.sha256, A1's adapter sha256, image id, base-model snapshot.
# reask_read.py resumes by id, so a rerun goes on after the last finished read.
set -u
W=${3:-/data1/claude-wikt/z1pdr}; LOG=$W/slot_pdr.log; HF=/data1/claude-ft-bench/hf; A1=/data1/claude-wikt/z1distract/out/sft
A1_SHA=bcc086ca4daa17ac7e6756d366da4550d5003f8035a622372025d497b8090d04
GIVE_UP=$(date -u -d "$1" +%s); HARD_END=$(date -u -d "$2" +%s)
IMG=claude-ft-bench:cuda-gcc
IMG_ID=sha256:cd9009f18d7086fca324ac4600222302d321364d966bba727764983459be0c84
SNAP=c1899de289a04d12100db370d81485cdf75e47ca
NAME=claude-z1-pdr
log() { echo "$(date -u +%FT%TZ) $*" >> $LOG; }
trap 'docker rm -f $NAME >/dev/null 2>&1; kill ${SMI:-0} 2>/dev/null; log "z1_slot_pdr exit"' EXIT
log "waiting (give up $1, hard end $2)"
while :; do
  [ $(date -u +%s) -ge $GIVE_UP ] && { log "GAVE UP: nothing started"; exit 1; }
  smi=$(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader 2>&1); rc=$?
  z3=$(pgrep -f '[z]3q\.py' | wc -l); cc=$(docker ps --format '{{.Names}}' | grep -c '^claude-')
  apps=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null | grep -c .)
  free=$(df --output=avail -BG /data1 | tail -1 | tr -dc 0-9)
  log "check: nvidia_smi_rc=$rc ($smi) z3q=$z3 claude_containers=$cc gpu_compute_apps=$apps free_GB=$free"
  [ $rc = 0 ] && [ $z3 = 0 ] && [ $cc = 0 ] && [ $apps = 0 ] && [ $free -ge 5 ] && break
  sleep 60
done
cd $W && sha256sum -c expected_pdr.sha256 >> $LOG 2>&1 || { log "HASH-MISMATCH"; exit 1; }
a=$(sha256sum $A1/adapter_model.safetensors 2>&1 | cut -d' ' -f1); [ "$a" = "$A1_SHA" ] || { log "A1-ADAPTER-MISMATCH $a"; exit 1; }
id=$(docker image inspect --format '{{.Id}}' $IMG 2>&1); [ "$id" = "$IMG_ID" ] || { log "IMAGE-MISMATCH $id"; exit 1; }
s=$(cat $HF/hub/models--Qwen--Qwen3-0.6B/refs/main 2>&1); [ "$s" = "$SNAP" ] || { log "SNAPSHOT-MISMATCH $s"; exit 1; }
log "pins ok"
( while :; do nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits >> $W/memory.log 2>/dev/null; sleep 5; done ) & SMI=$!
run() {  # NAME COMMAND...: one container step, output readable for all
  n=$1; shift
  left=$(( HARD_END - $(date -u +%s) )); [ $left -le 60 ] && { log "no time left before $n"; exit 1; }
  log "$n start"; t0=$(date -u +%s)
  timeout $left docker run --rm --name $NAME --gpus all --shm-size 2g -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 -v $W:/o -v $HF:/root/.cache/huggingface -v $A1:/a1:ro -w /o $IMG \
    bash -c '"$@"; rc=$?; chmod -R a+rwX /o/reads 2>/dev/null; exit $rc' x "$@" >> $W/$n.log 2>&1
  rc=$?; secs=$(( $(date -u +%s) - t0 )); log "$n exit=$rc seconds=$secs"
  [ $rc = 0 ] || exit 1
}
mkdir -p $W/reads
for arm in D N2 X; do run read_$arm python reask_read.py items_$arm.json reads/$arm.jsonl /a1; done
for f in reads/*.jsonl; do log "lines $f $(wc -l < $f)"; done
(sha256sum reads/*.jsonl) >> $LOG
log "ALL DONE, peak memory $(sort -n memory.log | tail -1) MiB"
