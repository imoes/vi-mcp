#!/bin/bash
# Z1 distractor training (PREREG_Z1_distract.md), GPU slot on the 3070 host: smoke run, training of arm A1, then the reads of both arms
# (A0 = the existing adapter, mounted read-only; A1 = the new one) on the 1,000 gate questions and the controls a3, c3, d3, e3.
# Run with setsid nohup:  z1_slot_distract.sh GIVE_UP_ISO HARD_END_ISO      (from the kit directory W)
# Start conditions as z1_slot_qread.sh: nvidia-smi answers, no claude-* container, no z3q.py, no GPU compute process, 5 GB free disk.
# Pins: expected_distract.sha256 (code, rows, items), A0's adapter sha256, image id, base-model snapshot. No checkpoints.
# A step whose result is there is skipped (qread_read.py resumes by id), so a rerun goes on after the last finished step.
set -u
W=/data1/claude-wikt/z1distract; LOG=$W/slot_distract.log; HF=/data1/claude-ft-bench/hf; A0=/data1/claude-wikt/z1qread/out/sft
A0_SHA=b1ea8b8d1131cedbe507721d0f44329a987afe786c3354959bf86ff4990102da
GIVE_UP=$(date -u -d "$1" +%s); HARD_END=$(date -u -d "$2" +%s)
IMG=claude-ft-bench:cuda-gcc
IMG_ID=sha256:cd9009f18d7086fca324ac4600222302d321364d966bba727764983459be0c84
SNAP=c1899de289a04d12100db370d81485cdf75e47ca
NAME=claude-z1-distract
log() { echo "$(date -u +%FT%TZ) $*" >> $LOG; }
trap 'docker rm -f $NAME >/dev/null 2>&1; kill ${SMI:-0} 2>/dev/null; log "z1_slot_distract exit"' EXIT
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
cd $W && sha256sum -c expected_distract.sha256 >> $LOG 2>&1 || { log "HASH-MISMATCH"; exit 1; }
a=$(sha256sum $A0/adapter_model.safetensors 2>&1 | cut -d' ' -f1); [ "$a" = "$A0_SHA" ] || { log "A0-ADAPTER-MISMATCH $a"; exit 1; }
id=$(docker image inspect --format '{{.Id}}' $IMG 2>&1); [ "$id" = "$IMG_ID" ] || { log "IMAGE-MISMATCH $id"; exit 1; }
s=$(cat $HF/hub/models--Qwen--Qwen3-0.6B/refs/main 2>&1); [ "$s" = "$SNAP" ] || { log "SNAPSHOT-MISMATCH $s"; exit 1; }
log "pins ok"
( while :; do nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits >> $W/memory.log 2>/dev/null; sleep 5; done ) & SMI=$!
run() {  # NAME WORKDIR COMMAND...: one container step, output readable for all
  n=$1; d=$2; shift 2
  left=$(( HARD_END - $(date -u +%s) )); [ $left -le 60 ] && { log "no time left before $n"; exit 1; }
  log "$n start"; t0=$(date -u +%s)
  timeout $left docker run --rm --name $NAME --gpus all --shm-size 2g -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 -v $W:/o -v $HF:/root/.cache/huggingface -v $A0:/a0:ro -w /o/$d $IMG \
    bash -c '"$@"; rc=$?; chmod -R a+rwX /o/out /o/smoke /o/reads_A0 /o/reads_A1 2>/dev/null; exit $rc' x "$@" >> $W/$n.log 2>&1
  rc=$?; secs=$(( $(date -u +%s) - t0 )); log "$n exit=$rc seconds=$secs"
  [ $rc = 0 ] || exit 1
}
mkdir -p $W/reads_A0 $W/reads_A1
TR="python qread_train.py --stage sft --fp32 --lora-rank 64 --seed 42"
if [ ! -s out/sft/adapter_model.safetensors ]; then
  run tokens . $TR --tokenizer-only
  if [ ! -s smoke/out/sft/adapter_model.safetensors ]; then
    : > memory.log
    run smoke smoke $TR --epochs 1
    log "smoke: peak memory $(sort -n memory.log | tail -1) MiB"
    [ $secs -le 420 ] || { log "SMOKE TOO SLOW: 300 rows in $secs s, start included"; exit 1; }
  fi
  run train . $TR --epochs 2
fi
log "A1 adapter $(sha256sum out/sft/adapter_model.safetensors)"
for arm in A0 A1; do
  ad=/a0; [ $arm = A1 ] && ad=out/sft
  run read_${arm}_gate . python qread_read.py items_gate.json reads_$arm/gate.jsonl $ad
  for k in a c d e; do run read_${arm}_$k . python qread_read.py controls/$k.json reads_$arm/$k.jsonl $ad; done
done
for f in reads_A0/*.jsonl reads_A1/*.jsonl; do log "lines $f $(wc -l < $f)"; done
(sha256sum reads_A0/*.jsonl reads_A1/*.jsonl out/sft/adapter_model.safetensors) >> $LOG
log "ALL DONE, peak memory $(sort -n memory.log | tail -1) MiB"
