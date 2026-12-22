#!/bin/bash
# PREREG_CT_Z12_L1B_PROBE runner (RTX 3070): the two stage-1 adapters on dataP/testPROBE.jsonl, first try only. Job directory: stage 1's, plus this runner
# and dataP/ (testPROBE.jsonl, audit.json; SHA256). usage: run_z12_l1b_probe_3070.sh DEADLINE_UTC     Prints no counts. Log: runs/queue.log (UTC).
B=$(cd "$(dirname "$0")" && pwd); LOG=$B/runs/queue.log; NAME=claude-ct-z12-l1b
DL=$(date -u -d "$1" +%s) || exit 2
say() { echo "$(date -u +%FT%T) $*" >> "$LOG"; }
check() { (cd "$B/$1" && sha256sum -c --quiet "$2") >> "$LOG" 2>&1 || { say "HASH-MISMATCH $1/$2"; exit 1; }; }
check . code.sha256; check . CODE_Z12_L1B_RUN.sha256; check dataP SHA256
docker ps --format '{{.Names}}' | grep -qE '^claude-|^llama-server$' && { say "refuse: a claude-* container or llama-server runs"; exit 1; }
cd "$B" || exit 1
WATCHDOG_LOG=watchdog.log "$B/watchdog_ct_s2_3070.sh" "$(date -u -d @$DL +%FT%TZ)" "$(date -u -d @$((DL + 60)) +%FT%TZ)" "$NAME" &
WD=$!; trap 'kill $WD 2>/dev/null' EXIT
say "probe queue start, deadline $(date -u -d @$DL +%FT%T) (watchdog pid $WD)"
R="docker run --rm --name $NAME --gpus all --shm-size 2g -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -v $B:/w -v <data root>/claude-ft-bench/hf:/root/.cache/huggingface -w /w claude-ft-bench:cuda-gcc"
for a in PP PR; do
  [ "$(date -u +%s)" -lt "$DL" ] || { say "deadline reached; probe $a not started"; break; }
  o=runs/probe_$a.json
  [ -f "$o" ] && { say "skip probe $a: $o exists"; continue; }
  say "start probe $a"
  $R sh -c "grep -F ' runs/${a}_s0/adapter/' runs/SHA256SUMS | sha256sum -c --quiet && python z12_l1b_eval.py eval --arm GR --adapter runs/${a}_s0/adapter --data dataP --files testPROBE --no-repair --out $o.part && mv $o.part $o" >> "runs/probe_$a.out" 2>&1
  rc=$?; say "end probe $a exit=$rc"; [ $rc -eq 0 ] && sha256sum "$o" >> runs/SHA256SUMS
done
say "probe queue end"
