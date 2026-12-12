#!/bin/bash
# Z1 bridge check, stage 1 (PREREG_Z1_bridge.md): the existing question-aware reader (adapter out/sft, sha256 b1ea8b8d…) reads the
# 400 new chain questions and the controls a2, c2, d2. Reads only: no training, no new model. Greedy, thinking off, no token cap
# (qread_read.py, unchanged since the gate run: its sha256 is pinned).
# Run with setsid nohup on the 3070 host:  z1_slot_bridge.sh GIVE_UP_ISO HARD_END_ISO
# Start conditions as z1_slot_qread.sh: nvidia-smi answers, no claude-* container, no z3q.py, no GPU compute process, 5 GB free disk.
# Pins: expected_bridge.sha256 (reader code, inputs, adapter), image id, base-model snapshot. A finished read is skipped on rerun
# (qread_read.py resumes by id).
set -u
W=/data1/claude-wikt/z1qread; LOG=$W/slot_bridge.log; HF=/data1/claude-ft-bench/hf
GIVE_UP=$(date -u -d "$1" +%s); HARD_END=$(date -u -d "$2" +%s)
IMG=claude-ft-bench:cuda-gcc
IMG_ID=sha256:cd9009f18d7086fca324ac4600222302d321364d966bba727764983459be0c84
SNAP=c1899de289a04d12100db370d81485cdf75e47ca
NAME=claude-z1-bridge
log() { echo "$(date -u +%FT%TZ) $*" >> $LOG; }
trap 'docker rm -f $NAME >/dev/null 2>&1; kill ${SMI:-0} 2>/dev/null; log "z1_slot_bridge exit"' EXIT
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
cd $W && sha256sum -c bridge/expected_bridge.sha256 >> $LOG 2>&1 || { log "HASH-MISMATCH"; exit 1; }
id=$(docker image inspect --format '{{.Id}}' $IMG 2>&1); [ "$id" = "$IMG_ID" ] || { log "IMAGE-MISMATCH $id"; exit 1; }
s=$(cat $HF/hub/models--Qwen--Qwen3-0.6B/refs/main 2>&1); [ "$s" = "$SNAP" ] || { log "SNAPSHOT-MISMATCH $s"; exit 1; }
log "pins ok"
( while :; do nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits >> $W/bridge/memory.log 2>/dev/null; sleep 5; done ) & SMI=$!
run() {  # NAME COMMAND...: one container step, output readable for all
  n=$1; shift
  left=$(( HARD_END - $(date -u +%s) )); [ $left -le 60 ] && { log "no time left before $n"; exit 1; }
  log "$n start"; t0=$(date -u +%s)
  timeout $left docker run --rm --name $NAME --gpus all --shm-size 2g -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 -v $W:/o -v $HF:/root/.cache/huggingface -w /o $IMG \
    bash -c '"$@"; rc=$?; chmod -R a+rwX /o/bridge/reads 2>/dev/null; exit $rc' x "$@" >> $W/bridge/$n.log 2>&1
  rc=$?; secs=$(( $(date -u +%s) - t0 )); log "$n exit=$rc seconds=$secs"
  [ $rc = 0 ] || exit 1
}
mkdir -p $W/bridge/reads
run read_new python qread_read.py bridge/items_new.json bridge/reads/new.jsonl out/sft
for k in a c d; do run read_$k python qread_read.py bridge/$k.json bridge/reads/$k.jsonl out/sft; done
for f in new a c d; do log "lines $f $(wc -l < bridge/reads/$f.jsonl)"; done
(sha256sum bridge/reads/*.jsonl) >> $LOG
log "ALL DONE, peak memory $(sort -n bridge/memory.log | tail -1) MiB"
