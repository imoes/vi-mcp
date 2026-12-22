#!/bin/bash
# PREREG_CT_Z12_L1B runner (RTX 3070), stage 1 only. Job directory: the frozen S2 code + code.sha256, watchdog_ct_s2_3070.sh, z12_l1b_eval.py,
# this runner + CODE_Z12_L1B_RUN.sha256; dataT/ (testL1B, testT7, testD7F4, testD7, testD7F4W, audit.json; SHA256), PR/ and PP/ (train_GR.jsonl; SHA256).
# usage: run_z12_l1b_3070.sh DEADLINE_UTC JOB...   JOB = gate:0|1|2 (existing GR-P adapters on testL1B) | PR:0 | PP:0 (train + eval, seed 0)
# Hard stop at DEADLINE_UTC by the watchdog on the container; refuses a hash mismatch, a running claude-* container or llama-server, an existing
# output, and any seed but 0 for training (stage 2 is not released). Prints no counts. Log: runs/queue.log (UTC).
B=$(cd "$(dirname "$0")" && pwd); LOG=$B/runs/queue.log; mkdir -p "$B/runs"; NAME=claude-ct-z12-l1b; L1=<data root>/ct-z12-l1/runs
DL=$(date -u -d "$1" +%s) || exit 2; shift
say() { echo "$(date -u +%FT%T) $*" >> "$LOG"; }
check() { (cd "$B/$1" && sha256sum -c --quiet "$2") >> "$LOG" 2>&1 || { say "HASH-MISMATCH $1/$2"; exit 1; }; }
check . code.sha256; check . CODE_Z12_L1B_RUN.sha256; check dataT SHA256
docker ps --format '{{.Names}}' | grep -qE '^claude-|^llama-server$' && { say "refuse: a claude-* container or llama-server runs"; exit 1; }
WATCHDOG_LOG=watchdog.log "$B/watchdog_ct_s2_3070.sh" "$(date -u -d @$DL +%FT%TZ)" "$(date -u -d @$((DL + 60)) +%FT%TZ)" "$NAME" &
WD=$!; trap 'kill $WD 2>/dev/null' EXIT
say "queue start, deadline $(date -u -d @$DL +%FT%T) (watchdog pid $WD), jobs: $*"
cd "$B" || exit 1
R="docker run --rm --name $NAME --gpus all --shm-size 2g -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -v $B:/w -v $L1:/l1:ro -v <data root>/claude-ft-bench/hf:/root/.cache/huggingface -w /w claude-ft-bench:cuda-gcc"
for job in "$@"; do
  [ "$(date -u +%s)" -lt "$DL" ] || { say "deadline reached; $job not started"; break; }
  case $job in
    gate:0|gate:1|gate:2)
      s=${job#*:}; o=runs/gate_GRP_s$s.json
      [ -f "$o" ] && { say "skip $job: $o exists"; continue; }
      say "start $job"
      $R sh -c "sha256sum /l1/GRP_s$s/adapter/adapter_model.safetensors >> runs/adapters.sha256 && python z12_l1b_eval.py eval --arm GR --adapter /l1/GRP_s$s/adapter --data dataT --files testL1B --out $o.part && mv $o.part $o" >> "runs/gate_GRP_s$s.out" 2>&1
      rc=$?; say "end $job exit=$rc"; [ $rc -eq 0 ] && sha256sum "$o" >> runs/SHA256SUMS;;
    PR:0|PP:0)
      a=${job%:*}; d=runs/${a}_s0
      check "$a" SHA256
      [ -f "$d/eval.json" ] && { say "skip $job: $d/eval.json exists"; continue; }
      if [ -d "$d" ]; then $R sh -c "rm -rf $d"; say "removed unfinished $d (rerun from scratch)"; fi
      say "start $job"
      $R sh -c "python s2.py train --arm GR --seed 0 --data $a --out $d && python z12_l1b_eval.py eval --arm GR --adapter $d/adapter --data dataT --files testL1B,testT7,testD7F4,testD7,testD7F4W --out $d/eval.json.part && mv $d/eval.json.part $d/eval.json" >> "runs/${a}_s0.out" 2>&1
      rc=$?; say "end $job exit=$rc"; [ $rc -eq 0 ] && $R sh -c "find $d -type f | sort | xargs sha256sum" >> runs/SHA256SUMS;;
    *) say "unknown job $job";;
  esac
done
say "queue end"
