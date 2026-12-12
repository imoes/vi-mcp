#!/bin/bash
# Z1 plan B, GPU slot on the 3070 host: TRAINS the extractive reader (PREREG_Z1_planb.md). Only after the user's yes. Run with setsid nohup:  z1_slot_planb.sh GIVE_UP_ISO HARD_END_ISO
# Start conditions as z1_slot_6.sh: nvidia-smi answers, no claude-* container, no z3q.py, no GPU compute process; plus 5 GB of free disk. Pins: input hashes, image id.
# The container runs as the calling user, so that the model file can be read afterwards. One model is written, no checkpoints.
set -u
W=/data1/claude-wikt/z1planb; LOG=$W/slot_planb.log
GIVE_UP=$(date -u -d "$1" +%s); HARD_END=$(date -u -d "$2" +%s)
IMG=claude-ft-bench:cuda-gcc
IMG_ID=sha256:cd9009f18d7086fca324ac4600222302d321364d966bba727764983459be0c84
log() { echo "$(date -u +%FT%TZ) $*" >> $LOG; }
trap 'docker rm -f claude-z1-planb >/dev/null 2>&1; log "z1_slot_planb exit"' EXIT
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
cd $W && sha256sum -c expected_planb.sha256 >> $LOG 2>&1 || { log "HASH-MISMATCH"; exit 1; }
id=$(docker image inspect --format '{{.Id}}' $IMG 2>&1); [ "$id" = "$IMG_ID" ] || { log "IMAGE-MISMATCH $id"; exit 1; }
left=$(( HARD_END - $(date -u +%s) )); [ $left -le 600 ] && { log "no time left"; exit 1; }
log "pins ok; training start, at most $left s"
timeout $left docker run --rm --name claude-z1-planb --user $(id -u):$(id -g) --gpus all --shm-size 2g -e HOME=/tmp -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 -v $W:/o -w /o \
  $IMG python planb_train.py kit model out > $W/train_stdout.log 2>&1
rc=$?; log "training exit=$rc last: $(tail -1 $W/out/train.log 2>/dev/null)"
[ $rc = 0 ] && (cd $W && sha256sum out/model/* out/tau.json >> $LOG)
