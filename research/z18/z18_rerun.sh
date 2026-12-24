#!/bin/bash
# Z18 Amendment 1 (PREREG_Z18_AMEND1.md): rerun the oom rows of every main output at batch size 1, one fresh container per file.
# Run with setsid nohup after slot 2 has ended, in a slot booked through the coordinator:
#   bash z18_rerun.sh GIVE_UP_ISO HARD_END_ISO [KIT_DIR] [HF_CACHE]
# The kit additionally holds z18_rerun.py (sha256 in PREREG_Z18_AMEND1.sha256). Originals in out/ are never written: each file is
# prepared into rerun/ (all rows except the oom rows), the frozen z18_infer.py (via z18_rerun.py infer, batch 1) appends the oom
# keys, and finalize writes rerun/final/<name> with the original oom row for every key the rerun did not reach before HARD_END.
# Same container flags as z18_slot.sh: image pin, --network none, HF_HUB_OFFLINE=1, the same allocator setting.
set -u
W=${3:-$HOME/z18}; HF=${4:-$HOME/.cache/huggingface}; LOG=$W/rerun_z18.log
GIVE_UP=$(date -u -d "$1" +%s); HARD_END=$(date -u -d "$2" +%s)
IMG=claude-ft-bench:cuda-gcc
IMG_ID=sha256:cd9009f18d7086fca324ac4600222302d321364d966bba727764983459be0c84
NAME=claude-z18-rerun
BENCHES="pronto proverh folio pw easy medium"
log() { echo "$(date -u +%FT%TZ) $*" >> $LOG; }
trap 'docker rm -f $NAME >/dev/null 2>&1; log "z18_rerun exit"' EXIT
log "waiting (give up $1, hard end $2)"
while :; do
  [ $(date -u +%s) -ge $GIVE_UP ] && { log "GAVE UP: nothing started"; exit 1; }
  smi=$(nvidia-smi --query-gpu=memory.used,utilization.gpu --format=csv,noheader 2>&1); rc=$?
  cc=$(docker ps --format '{{.Names}}' | grep -c '^claude-')
  apps=$(nvidia-smi --query-compute-apps=pid --format=csv,noheader 2>/dev/null | grep -c .)
  log "check: nvidia_smi_rc=$rc ($smi) claude_containers=$cc gpu_compute_apps=$apps"
  [ $rc = 0 ] && [ $cc = 0 ] && [ $apps = 0 ] && break
  sleep 60
done
cd $W && sha256sum -c expected_z18_rerun.sha256 >> $LOG 2>&1 || { log "HASH-MISMATCH"; exit 1; }
id=$(docker image inspect --format '{{.Id}}' $IMG 2>&1); [ "$id" = "$IMG_ID" ] || { log "IMAGE-MISMATCH $id"; exit 1; }
log "pins ok"
mkdir -p $W/rerun/final $W/logs
step() {  # STEP_NAME GPU(0|1) COMMAND...: one container. A GPU step ends at HARD_END (rows written so far are kept); CPU steps
  n=$1; g=$2; shift 2  # (prepare, finalize) get 600 s each and also run after HARD_END, so every file gets its final form
  if [ $g = 1 ]; then
    left=$(( HARD_END - $(date -u +%s) )); [ $left -le 30 ] && { log "no time left before $n"; return 1; }
    gpu="--gpus all"
  else
    left=600; gpu=""
  fi
  log "$n start"; t0=$(date -u +%s)
  timeout $left docker run --rm --name $NAME $gpu --shm-size 2g --network none -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 \
    -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -v $W:/o -v $HF:/root/.cache/huggingface -w /o $IMG \
    bash -c '"$@"; rc=$?; chmod -R a+rwX /o/rerun 2>/dev/null; exit $rc' x "$@" >> $W/logs/$n.log 2>&1
  rc=$?; log "$n exit=$rc seconds=$(( $(date -u +%s) - t0 ))"; return $rc
}
for f in $(cd $W/out && ls fol_R*_s?.jsonl label_E1.7_s?_*.jsonl 2>/dev/null); do
  b=${f%.jsonl}
  step prep_$b 0 python z18_rerun.py prepare out/$f rerun/$f || { log "prepare failed for $f: file not rerun"; continue; }
  n=$(grep -h -o '"oom_removed": [0-9]*' $W/logs/prep_$b.log | tail -1 | tr -dc 0-9)
  [ -z "$n" ] && { log "no oom count for $f: not rerun"; n=0; }
  log "oom rows in $f: $n"
  if [ "$n" -gt 0 ]; then
    case $b in
      fol_R1.7_s?) base=Qwen/Qwen3-1.7B; arm=R1.7; s=${b#fol_R1.7_s}
        step rerun_$b 1 python z18_rerun.py infer reader $base kits/${arm}_s$s/out/sft rerun/$f \
          $(for x in $BENCHES; do printf 'items/items_%s.jsonl ' $x; done) ;;
      fol_R0.6_s?) base=Qwen/Qwen3-0.6B; arm=R0.6; s=${b#fol_R0.6_s}
        step rerun_$b 1 python z18_rerun.py infer reader $base kits/${arm}_s$s/out/sft rerun/$f \
          $(for x in $BENCHES; do printf 'items/items_%s.jsonl ' $x; done) ;;
      label_E1.7_s*) rest=${b#label_E1.7_s}; s=${rest%%_*}; bench=${rest#*_}
        step rerun_$b 1 python z18_rerun.py infer label Qwen/Qwen3-1.7B kits/E1.7_s$s/out/sft rerun/$f items/items_$bench.jsonl ;;
    esac
  fi
  step final_$b 0 python z18_rerun.py finalize out/$f rerun/$f rerun/final/$f
  grep -h '^{' $W/logs/final_$b.log | tail -1 | sed "s/^/$(date -u +%FT%TZ) finalize $f /" >> $LOG
done
(cd $W && sha256sum rerun/final/*.jsonl) >> $LOG
log "ALL DONE rerun"
