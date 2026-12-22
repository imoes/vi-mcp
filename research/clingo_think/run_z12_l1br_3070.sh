#!/bin/bash
# PREREG_CT_Z12_L1BR runner (RTX 3070), in stage 1's job directory plus: this runner + CODE_Z12_L1BR_RUN.sha256; dataR/ (testL1B, testL1BR, testT7, testD7F4,
# testD7, audit.json; SHA256), dataP/ (the probe; SHA256), P2/ (train_GR.jsonl; SHA256). usage: run_z12_l1br_3070.sh DEADLINE_UTC JOB...
# JOB = base:PR | base:PP | base:GRP (existing seed-0 adapters on testL1BR, first try) | P2:0 (train, eval, probe). Only seed 0 is released.
# Hard stop at DEADLINE_UTC by the watchdog; refuses a hash mismatch, a running claude-* container or llama-server. Prints no counts. Log: runs/queue.log (UTC).
B=$(cd "$(dirname "$0")" && pwd); LOG=$B/runs/queue.log; NAME=claude-ct-z12-l1b; L1=<data root>/ct-z12-l1/runs
DL=$(date -u -d "$1" +%s) || exit 2; shift
say() { echo "$(date -u +%FT%T) $*" >> "$LOG"; }
check() { (cd "$B/$1" && sha256sum -c --quiet "$2") >> "$LOG" 2>&1 || { say "HASH-MISMATCH $1/$2"; exit 1; }; }
check . code.sha256; check . CODE_Z12_L1B_RUN.sha256; check . CODE_Z12_L1BR_RUN.sha256; check dataR SHA256; check dataP SHA256
docker ps --format '{{.Names}}' | grep -qE '^claude-|^llama-server$' && { say "refuse: a claude-* container or llama-server runs"; exit 1; }
WATCHDOG_LOG=watchdog.log "$B/watchdog_ct_s2_3070.sh" "$(date -u -d @$DL +%FT%TZ)" "$(date -u -d @$((DL + 60)) +%FT%TZ)" "$NAME" &
WD=$!; trap 'kill $WD 2>/dev/null' EXIT
say "repair queue start, deadline $(date -u -d @$DL +%FT%T) (watchdog pid $WD), jobs: $*"
cd "$B" || exit 1
R="docker run --rm --name $NAME --gpus all --shm-size 2g -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -v $B:/w -v $L1:/l1:ro -v <data root>/claude-ft-bench/hf:/root/.cache/huggingface -w /w claude-ft-bench:cuda-gcc"
E1="python z12_l1b_eval.py eval --arm GR"
for job in "$@"; do
  [ "$(date -u +%s)" -lt "$DL" ] || { say "deadline reached; $job not started"; break; }
  case $job in
    base:PR|base:PP|base:GRP)
      a=${job#*:}; o=runs/r_base_$a.json; ad=runs/${a}_s0/adapter; [ "$a" = GRP ] && ad=/l1/GRP_s0/adapter
      [ -f "$o" ] && { say "skip $job: $o exists"; continue; }
      say "start $job"
      $R sh -c "sha256sum $ad/adapter_model.safetensors >> runs/adapters.sha256 && $E1 --adapter $ad --data dataR --files testL1BR --no-repair --out $o.part && mv $o.part $o" >> "runs/r_base_$a.out" 2>&1
      rc=$?; say "end $job exit=$rc"; [ $rc -eq 0 ] && sha256sum "$o" >> runs/SHA256SUMS;;
    P2:0)
      d=runs/P2_s0; check P2 SHA256
      [ -f "$d/eval.json" ] && { say "skip $job: $d/eval.json exists"; continue; }
      if [ -d "$d" ]; then $R sh -c "rm -rf $d"; say "removed unfinished $d (rerun from scratch)"; fi
      say "start $job"
      $R sh -c "python s2.py train --arm GR --seed 0 --data P2 --out $d && $E1 --adapter $d/adapter --data dataR --files testL1B,testL1BR,testT7,testD7F4,testD7 --out $d/eval.json.part && $E1 --adapter $d/adapter --data dataP --files testPROBE --no-repair --out $d/probe.json && mv $d/eval.json.part $d/eval.json" >> runs/P2_s0.out 2>&1
      rc=$?; say "end $job exit=$rc"; [ $rc -eq 0 ] && $R sh -c "find $d -type f | sort | xargs sha256sum" >> runs/SHA256SUMS;;
    *) say "unknown job $job";;
  esac
done
say "repair queue end"
