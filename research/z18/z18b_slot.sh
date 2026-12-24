#!/bin/bash
# Z18b (PREREG_Z18B.md §8 step 5): ONE GPU slot on the 3070 host, booked through the coordinator. Inference only, no training:
#   smoke  R1.7 s1 reader and E1.7 s1 label on the 4 synthetic Z18 smoke items (items/items_smoke.jsonl, z18_data.py smoke);
#          a failure stops the slot before any fresh item is read
#   main   readers R1.7 and R0.6, seeds 1-3, over items_pfresh{U,W,A}.jsonl in one pass each (sentences are
#          deduplicated across the three files by z18_infer.py); then E1.7 seeds 1-3, labels over all three
# Run with setsid nohup:  z18b_slot.sh GIVE_UP_ISO HARD_END_ISO [KIT_DIR] [HF_CACHE]
# Kit W (default $HOME/z18b): z18_infer.py (frozen Z18 code, unchanged), kits/<arm>_s<seed>/out/sft/{adapter_model.safetensors,
#   adapter_config.json} (the nine Z18 adapters, copied from the Z18 run), items/items_pfresh{U,W,A}.jsonl (no gold labels),
#   items/items_smoke.jsonl, expected_z18b_slot.sha256 (all of them).
# Start conditions, pins, the no-token-cap inference and the container are those of z18_slot.sh. A failed step stops the slot.
set -u
W=${3:-$HOME/z18b}; HF=${4:-$HOME/.cache/huggingface}; LOG=$W/slot_z18b.log
GIVE_UP=$(date -u -d "$1" +%s); HARD_END=$(date -u -d "$2" +%s)
IMG=claude-ft-bench:cuda-gcc
IMG_ID=sha256:cd9009f18d7086fca324ac4600222302d321364d966bba727764983459be0c84
NAME=claude-z18b
ITEMS="items/items_pfreshU.jsonl items/items_pfreshW.jsonl items/items_pfreshA.jsonl"
log() { echo "$(date -u +%FT%TZ) $*" >> $LOG; }
trap 'docker rm -f $NAME >/dev/null 2>&1; kill ${SMI:-0} 2>/dev/null; log "z18b_slot exit"' EXIT
log "waiting (give up $1, hard end $2)"
while :; do
  [ $(date -u +%s) -ge $GIVE_UP ] && { log "GAVE UP: nothing started"; exit 1; }
  smi=$(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader 2>&1); rc=$?
  cc=$(docker ps --format '{{.Names}}' | grep -c '^claude-')
  apps=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null | grep -c .)
  free=$(df --output=avail -BG $W | tail -1 | tr -dc 0-9)
  log "check: nvidia_smi_rc=$rc ($smi) claude_containers=$cc gpu_compute_apps=$apps free_GB=$free"
  [ $rc = 0 ] && [ $cc = 0 ] && [ $apps = 0 ] && [ $free -ge 5 ] && break
  sleep 60
done
cd $W && sha256sum -c expected_z18b_slot.sha256 >> $LOG 2>&1 || { log "HASH-MISMATCH"; exit 1; }
id=$(docker image inspect --format '{{.Id}}' $IMG 2>&1); [ "$id" = "$IMG_ID" ] || { log "IMAGE-MISMATCH $id"; exit 1; }
log "pins ok"
( while :; do nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits >> $W/memory_z18b.log 2>/dev/null; sleep 5; done ) & SMI=$!
run() {  # STEP_NAME COMMAND...: one container step
  n=$1; shift
  left=$(( HARD_END - $(date -u +%s) )); [ $left -le 60 ] && { log "no time left before $n"; exit 1; }
  log "$n start"; t0=$(date -u +%s)
  timeout $left docker run --rm --name $NAME --gpus all --shm-size 2g --network none -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 \
    -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -v $W:/o -v $HF:/root/.cache/huggingface -w /o $IMG \
    bash -c '"$@"; rc=$?; chmod -R a+rwX /o/out 2>/dev/null; exit $rc' x "$@" >> $W/logs/$n.log 2>&1
  rc=$?; secs=$(( $(date -u +%s) - t0 )); log "$n exit=$rc seconds=$secs"
  [ $rc = 0 ] || exit 1
}
mkdir -p $W/out $W/logs
[ -f $W/out/smoke.done ] || {
  run smoke_fol python z18_infer.py reader Qwen/Qwen3-1.7B kits/R1.7_s1/out/sft out/smoke_fol.jsonl items/items_smoke.jsonl
  run smoke_label python z18_infer.py label Qwen/Qwen3-1.7B kits/E1.7_s1/out/sft out/smoke_label.jsonl items/items_smoke.jsonl
  touch $W/out/smoke.done; }
for spec in "R1.7 Qwen/Qwen3-1.7B" "R0.6 Qwen/Qwen3-0.6B"; do
  set -- $spec; arm=$1; base=$2
  for s in 1 2 3; do
    [ -f $W/out/fol_${arm}_s$s.done ] && { log "fol_${arm}_s$s already done"; continue; }
    run fol_${arm}_s$s python z18_infer.py reader $base kits/${arm}_s$s/out/sft out/fol_${arm}_s$s.jsonl $ITEMS
    touch $W/out/fol_${arm}_s$s.done
  done
done
# Amendment 2: z18_infer.py label takes exactly ONE item file (z18_infer.py:43), so each condition is its own call. All three
# append to the same OUT (z18_infer.py opens OUT with "a" and skips keys already written; the item ids differ by condition), so the
# scorer still reads one label_E1.7_s<seed>.jsonl over U, W and A. OUT.meta.json is rewritten per call; a copy per condition is kept.
for s in 1 2 3; do
  [ -f $W/out/label_E1.7_s$s.done ] && continue
  for c in U W A; do
    run label_E1.7_s${s}_$c python z18_infer.py label Qwen/Qwen3-1.7B kits/E1.7_s$s/out/sft out/label_E1.7_s$s.jsonl items/items_pfresh$c.jsonl
    cp $W/out/label_E1.7_s$s.jsonl.meta.json $W/out/label_E1.7_s$s.$c.meta.json
  done
  touch $W/out/label_E1.7_s$s.done
done
for f in $W/out/*.jsonl; do log "lines $(basename $f) $(wc -l < $f)"; done
(cd $W && sha256sum out/*.jsonl) >> $LOG
log "ALL DONE z18b, peak memory $(sort -n $W/memory_z18b.log | tail -1) MiB"
