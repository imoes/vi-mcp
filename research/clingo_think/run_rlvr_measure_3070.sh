#!/bin/bash
# PREREG_CT_Z12_RLVR (draft) §8 measurements on the RTX 3070 (coordinator approval 07.12.2026; the 3070 is free 24 h and the vision
# server stays off by the user's decision of 06.12.2026):
#   (a) rerun of the R arm, 20 steps, seed 90, GR s0 start adapter, with per-sample (R reward, V verdict) pairs -> out2/R/r_v_pairs.jsonl
#   (b) generation throughput at batch 16/64/128 -> out2/gen/genbench.json
# Waits until Z12 L1 W3 has ended AND the vision server has been stopped again (vision_server_stop.log), so it never shares the GPU
# with W3. Starts nothing if a claude-* container runs. No vision-server stop or restart here. Hard stop 45 min after the start.
# Training prompts only; nothing is scored. Log: out2/measure.log (UTC).
B=$(cd "$(dirname "$0")" && pwd); mkdir -p "$B/out2" "$B/runs"; LOG=$B/out2/measure.log; NAME=claude-rlvr-measure
ADAPTER=<data root>/ct-s2-main/runs/GR_s0/adapter; VSTOP=<data root>/vision_server_stop.log
say() { echo "$(date -u +%FT%T) $*" >> "$LOG"; }
say "waiting for the W3 queue end and the vision-server stop"
until grep -q "docker stop rc=" "$VSTOP" 2>/dev/null; do sleep 30; done
say "vision stop seen: $(grep 'docker stop rc=' "$VSTOP" | tail -1)"
docker ps --format '{{.Names}}' | grep -q '^claude-' && { say "refuse: a claude-* container runs"; exit 1; }
docker ps --format '{{.Names}}' | grep -qx llama-server && { say "refuse: llama-server runs"; exit 1; }
STOP_AT=$(date -u -d "+45 min" +%FT%TZ); KILL_AT=$(date -u -d "+46 min" +%FT%TZ)
WATCHDOG_LOG=watchdog_measure.log "$B/watchdog_ct_s2_3070.sh" "$STOP_AT" "$KILL_AT" "$NAME" &
WD=$!; trap 'kill $WD 2>/dev/null' EXIT
say "measure start, stop at $STOP_AT (watchdog pid $WD)"
R="docker run --rm --name $NAME --gpus all --shm-size 2g -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -v $B:/k -v $ADAPTER:/adapter:ro -v <data root>/claude-ft-bench/hf:/root/.cache/huggingface -w /k/clingo_think claude-ft-bench:cuda-gcc"
say "start R rerun"
$R python ct_rlvr_train.py --arm R --seed 90 --adapter /adapter --data /k/data --out /k/out2/R --steps 20 --prompts 200 --smoke \
  >> "$B/out2/R.out" 2>&1
say "end R rerun exit=$?"
say "start genbench"
$R python ct_rlvr_genbench.py --adapter /adapter --data /k/data --out /k/out2/gen >> "$B/out2/gen.out" 2>&1
say "end genbench exit=$?"
say "measure end"
