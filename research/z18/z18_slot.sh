#!/bin/bash
# Z18 (PREREG_Z18.md §8 step 4): one GPU slot on the 3070 host, booked through the coordinator; slots are split by arm.
#   slot 1: train R1.7 (Qwen3-1.7B) and R0.6 (Qwen3-0.6B), seeds 1-3, each followed by its reader inference over all item files
#   slot 2: train E1.7 (Qwen3-1.7B), seeds 1-3, each followed by its label inference per bench
# Run with setsid nohup:  z18_slot.sh SLOT GIVE_UP_ISO HARD_END_ISO [KIT_DIR] [HF_CACHE]
# Kit W (default $HOME/z18): z18_train.py, training_runtime.py, z18_infer.py, data/r_train.jsonl, data/e_train.jsonl,
#   items/items_{pronto,proverh,folio,pw,easy,medium}.jsonl (no gold labels), expected_z18_slot.sha256 (their sha256, from
#   PREREG_Z18.sha256 and the data step).
# Training: LoRA r16 (alpha 32), lr 1e-4, weight decay 0.01, 3 epochs, bf16, batch R 16 / E 4 (z18_train.py), seed = 1, 2, 3.
# Start conditions: nvidia-smi answers, no claude-* container, no GPU compute process, 20 GB free disk. Pins: the sha256 file and
# the image id. A finished step is skipped on a rerun (adapter present / .done marker). A failed step stops the slot; it is not
# retried without the coordinator's release.
set -u
SLOT=$1; W=${4:-$HOME/z18}; HF=${5:-$HOME/.cache/huggingface}; LOG=$W/slot_z18_$SLOT.log
GIVE_UP=$(date -u -d "$2" +%s); HARD_END=$(date -u -d "$3" +%s)
IMG=claude-ft-bench:cuda-gcc
IMG_ID=sha256:cd9009f18d7086fca324ac4600222302d321364d966bba727764983459be0c84
NAME=claude-z18-$SLOT
BENCHES="pronto proverh folio pw easy medium"
log() { echo "$(date -u +%FT%TZ) $*" >> $LOG; }
trap 'docker rm -f $NAME >/dev/null 2>&1; kill ${SMI:-0} 2>/dev/null; log "z18_slot $SLOT exit"' EXIT
case $SLOT in 1|2|smoke) ;; *) echo "SLOT must be 1, 2 or smoke"; exit 2;; esac
log "waiting (give up $2, hard end $3)"
while :; do
  [ $(date -u +%s) -ge $GIVE_UP ] && { log "GAVE UP: nothing started"; exit 1; }
  smi=$(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader 2>&1); rc=$?
  cc=$(docker ps --format '{{.Names}}' | grep -c '^claude-')
  apps=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null | grep -c .)
  free=$(df --output=avail -BG $W | tail -1 | tr -dc 0-9)
  log "check: nvidia_smi_rc=$rc ($smi) claude_containers=$cc gpu_compute_apps=$apps free_GB=$free"
  [ $rc = 0 ] && [ $cc = 0 ] && [ $apps = 0 ] && [ $free -ge 20 ] && break
  sleep 60
done
cd $W && sha256sum -c expected_z18_slot.sha256 >> $LOG 2>&1 || { log "HASH-MISMATCH"; exit 1; }
id=$(docker image inspect --format '{{.Id}}' $IMG 2>&1); [ "$id" = "$IMG_ID" ] || { log "IMAGE-MISMATCH $id"; exit 1; }
log "pins ok"
( while :; do nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits >> $W/memory_$SLOT.log 2>/dev/null; sleep 5; done ) & SMI=$!
run() {  # STEP_NAME WORKDIR COMMAND...: one container step
  n=$1; d=$2; shift 2
  left=$(( HARD_END - $(date -u +%s) )); [ $left -le 60 ] && { log "no time left before $n"; exit 1; }
  log "$n start"; t0=$(date -u +%s)
  timeout $left docker run --rm --name $NAME --gpus all --shm-size 2g --network none -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 \
    -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -e Z18_BATCH=${Z18_BATCH:-0} -v $W:/o -v $HF:/root/.cache/huggingface -w /o/$d $IMG \
    bash -c '"$@"; rc=$?; chmod -R a+rwX /o/kits /o/out 2>/dev/null; exit $rc' x "$@" >> $W/logs/$n.log 2>&1
  rc=$?; secs=$(( $(date -u +%s) - t0 )); log "$n exit=$rc seconds=$secs"
  [ $rc = 0 ] || exit 1
}
train() {  # ARM BASE DATA BATCH SEED
  arm=$1; base=$2; data=$3; batch=$4; seed=$5; k=kits/${arm}_s$seed
  [ -f $W/$k/out/sft/adapter_model.safetensors ] && { log "$arm s$seed already trained, skipped"; return; }
  mkdir -p $W/$k/split && cp $W/training_runtime.py $W/z18_train.py $W/$k/ && cp $W/$data $W/$k/split/train.jsonl
  printf '{"base_model": "%s"}\n' "$base" > $W/$k/run.json
  Z18_BATCH=$batch run tok_${arm}_s$seed $k python z18_train.py --stage sft --tokenizer-only
  Z18_BATCH=$batch run train_${arm}_s$seed $k python z18_train.py --stage sft --lora-rank 16 --epochs 3 --lr 1e-4 --seed $seed
}
mkdir -p $W/kits $W/out $W/logs
if [ $SLOT = smoke ]; then
  # smoke stage (synthetic data only, z18_data.py smoke): token audit, preflight and 1 epoch on 64 rows for both bases, then reader
  # and label inference on 4 synthetic items. Shows the chain runs and records max_length / max_new_tokens in out/*.meta.json.
  for spec in "S1.7 Qwen/Qwen3-1.7B" "S0.6 Qwen/Qwen3-0.6B"; do
    set -- $spec; arm=$1; base=$2; k=kits/${arm}_smoke
    mkdir -p $W/$k/split && cp $W/training_runtime.py $W/z18_train.py $W/$k/ && cp $W/data/smoke_train.jsonl $W/$k/split/train.jsonl
    printf '{"base_model": "%s"}\n' "$base" > $W/$k/run.json
    Z18_BATCH=16 run smoke_tok_$arm $k python z18_train.py --stage sft --tokenizer-only
    Z18_BATCH=16 run smoke_pre_$arm $k python z18_train.py --stage sft --preflight
    Z18_BATCH=16 run smoke_train_$arm $k python z18_train.py --stage sft --lora-rank 16 --epochs 1 --lr 1e-4 --seed 1
    run smoke_fol_$arm . python z18_infer.py reader $base $k/out/sft out/smoke_fol_$arm.jsonl items/items_smoke.jsonl
    run smoke_label_$arm . python z18_infer.py label $base $k/out/sft out/smoke_label_$arm.jsonl items/items_smoke.jsonl
  done
elif [ $SLOT = 1 ]; then
  for spec in "R1.7 Qwen/Qwen3-1.7B" "R0.6 Qwen/Qwen3-0.6B"; do
    set -- $spec; arm=$1; base=$2
    for s in 1 2 3; do
      train $arm $base data/r_train.jsonl 16 $s
      [ -f $W/out/fol_${arm}_s$s.done ] && { log "fol_${arm}_s$s already done"; continue; }
      run fol_${arm}_s$s . python z18_infer.py reader $base kits/${arm}_s$s/out/sft out/fol_${arm}_s$s.jsonl \
        $(for b in $BENCHES; do printf 'items/items_%s.jsonl ' $b; done)
      touch $W/out/fol_${arm}_s$s.done
    done
  done
else
  for s in 1 2 3; do
    train E1.7 Qwen/Qwen3-1.7B data/e_train.jsonl 4 $s
    for b in $BENCHES; do
      [ -f $W/out/label_E1.7_s${s}_$b.done ] && continue
      run label_E1.7_s${s}_$b . python z18_infer.py label Qwen/Qwen3-1.7B kits/E1.7_s$s/out/sft out/label_E1.7_s${s}_$b.jsonl items/items_$b.jsonl
      touch $W/out/label_E1.7_s${s}_$b.done
    done
  done
fi
for f in $W/out/*.jsonl; do log "lines $(basename $f) $(wc -l < $f)"; done
(cd $W && sha256sum out/*.jsonl kits/*/out/sft/adapter_model.safetensors) >> $LOG
log "ALL DONE slot $SLOT, peak memory $(sort -n $W/memory_$SLOT.log | tail -1) MiB"
