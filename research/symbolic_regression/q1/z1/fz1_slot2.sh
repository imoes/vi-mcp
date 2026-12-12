#!/bin/bash
# Z1-F (PREREG_Z1_F.md §3 step 6), slot 2 on the 3070 host: the reads of the fresh 800, inference only.
#   1. R3r and base list reads of all 800 (q1_read_v2.py, the commands and pins of z1_slot_7.sh, file names fresh8)
#   2. A1's reads of the 400 chain items (qread_read.py, adapter bcc086ca…, as z1_slot_distract.sh)
#   3. F logits of the three retrained checkpoints on the 400 chain rows (fz1_logits.py)
# Run with setsid nohup:  fz1_slot2.sh GIVE_UP_ISO HARD_END_ISO      (kit W below, prepared from fz1_open.py's KIT_DIR)
# Kit W: q1_read_v2.py, d0_docs.py, qread_read.py, qread_rows.py, span_train.py, fz1_logits.py, model/config.json,
# model/model.safetensors, dev_fresh8_800.json, items_fresh8.json, rows_fresh8.jsonl, expected_fz1_slot2.sha256 (their sha256),
# expected_fz1_ck.sha256 (the three checkpoints, written at the pin commit, PREREG §3 step 4; checked inside CK).
# Start conditions as z1_slot_7.sh: nvidia-smi answers, no claude-* container, no z3q.py, no GPU compute process, 5 GB free disk.
# Pins: both expected files, image id, base-model snapshot, the R3r adapter's sha256 inside the container, A1's adapter sha256.
# A rerun resumes: q1_read_v2.py and qread_read.py skip what they have read; a logits file with 400 lines is not redone.
set -u
W=$HOME/z1fresh8; LOG=$W/slot_fz1_2.log; HF=/data1/claude-ft-bench/hf; CK=$HOME/z1fz/out
GIVE_UP=$(date -u -d "$1" +%s); HARD_END=$(date -u -d "$2" +%s)
IMG=claude-ft-bench:cuda-gcc
IMG_ID=sha256:cd9009f18d7086fca324ac4600222302d321364d966bba727764983459be0c84
SNAP=c1899de289a04d12100db370d81485cdf75e47ca
R3R=/data1/claude-wikt/kitR3r/out/sft; R3R_SHA=f94be8b97527433dcdd8a390193ee67a130e20f593b66931dedf05c1b015d002
A1=/data1/claude-wikt/z1distract/out/sft; A1_SHA=bcc086ca4daa17ac7e6756d366da4550d5003f8035a622372025d497b8090d04
NAME=claude-z1-fz1-2
log() { echo "$(date -u +%FT%TZ) $*" >> $LOG; }
trap 'docker rm -f $NAME >/dev/null 2>&1; kill ${SMI:-0} 2>/dev/null; log "fz1_slot2 exit"' EXIT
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
cd $W && sha256sum -c expected_fz1_slot2.sha256 >> $LOG 2>&1 || { log "HASH-MISMATCH kit"; exit 1; }
(cd $CK && sha256sum -c $W/expected_fz1_ck.sha256) >> $LOG 2>&1 || { log "HASH-MISMATCH checkpoints"; exit 1; }
id=$(docker image inspect --format '{{.Id}}' $IMG 2>&1); [ "$id" = "$IMG_ID" ] || { log "IMAGE-MISMATCH $id"; exit 1; }
s=$(cat $HF/hub/models--Qwen--Qwen3-0.6B/refs/main 2>&1); [ "$s" = "$SNAP" ] || { log "SNAPSHOT-MISMATCH $s"; exit 1; }
a=$(docker run --rm -v $R3R:/adapter:ro $IMG sha256sum /adapter/adapter_model.safetensors 2>&1 | cut -d' ' -f1)
[ "$a" = "$R3R_SHA" ] || { log "R3R-ADAPTER-MISMATCH $a"; exit 1; }
a=$(sha256sum $A1/adapter_model.safetensors 2>&1 | cut -d' ' -f1); [ "$a" = "$A1_SHA" ] || { log "A1-ADAPTER-MISMATCH $a"; exit 1; }
log "pins ok"
( while :; do nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits >> $W/memory.log 2>/dev/null; sleep 5; done ) & SMI=$!
run() {  # NAME COMMAND...: one container step, output readable for all
  n=$1; shift
  left=$(( HARD_END - $(date -u +%s) )); [ $left -le 60 ] && { log "no time left before $n"; exit 1; }
  log "$n start"; t0=$(date -u +%s)
  timeout $left docker run --rm --name $NAME --gpus all --shm-size 2g --network none -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 \
    -v $W:/o -v $HF:/root/.cache/huggingface -v $R3R:/adapter:ro -v $A1:/a1:ro -v $CK:/ck:ro -w /o $IMG \
    bash -c '"$@"; rc=$?; chmod -R a+rwX /o/out /o/reads_A1 /o/read_fresh8_*.jsonl 2>/dev/null; exit $rc' x "$@" >> $W/$n.log 2>&1
  rc=$?; secs=$(( $(date -u +%s) - t0 )); log "$n exit=$rc seconds=$secs"
  [ $rc = 0 ] || exit 1
}
mkdir -p $W/reads_A1 $W/out/T1 $W/out/T2 $W/out/T3
run reader_r3r python q1_read_v2.py dev_fresh8_800.json read_fresh8_r3r.jsonl --per-type 200 --seed 11 --adapter /adapter --shots 0
run reader_base python q1_read_v2.py dev_fresh8_800.json read_fresh8_base.jsonl --per-type 200 --seed 11 --shots 2
run read_A1 python qread_read.py items_fresh8.json reads_A1/fresh8.jsonl /a1
for s in 1 2 3; do
  f=out/T$s/fresh_logits.jsonl
  [ -f $f ] && [ $(wc -l < $f) -eq 400 ] && { log "T$s logits already done, skipped"; continue; }
  run logits_T$s python fz1_logits.py logits /ck/T$s/model.pt rows_fresh8.jsonl model $f
done
for f in read_fresh8_r3r.jsonl read_fresh8_base.jsonl reads_A1/fresh8.jsonl out/T*/fresh_logits.jsonl; do log "lines $f $(wc -l < $f)"; done
(sha256sum read_fresh8_r3r.jsonl read_fresh8_base.jsonl reads_A1/fresh8.jsonl out/T*/fresh_logits.jsonl) >> $LOG
log "ALL DONE, peak memory $(sort -n memory.log | tail -1) MiB"
