#!/bin/bash
# PREREG_CT_Z12_L1BR_AMEND2 runner (RTX 3070): the stress set, first try only. usage: run_z12_l1br_stress_3070.sh DEADLINE_UTC ARM...   ARM = PR | PP | GRP | P2
# dataS/ (testSTRESS.jsonl, audit.json; SHA256) in the job directory. Prints no counts. Log: runs/queue.log (UTC).
B=$(cd "$(dirname "$0")" && pwd); LOG=$B/runs/queue.log; NAME=claude-ct-z12-l1b
DL=$(date -u -d "$1" +%s) || exit 2; shift
say() { echo "$(date -u +%FT%T) $*" >> "$LOG"; }
check() { (cd "$B/$1" && sha256sum -c --quiet "$2") >> "$LOG" 2>&1 || { say "HASH-MISMATCH $1/$2"; exit 1; }; }
check . code.sha256; check . CODE_Z12_L1B_RUN.sha256; check dataS SHA256
docker ps --format '{{.Names}}' | grep -qE '^claude-|^llama-server$' && { say "refuse: a claude-* container or llama-server runs"; exit 1; }
cd "$B" || exit 1
WATCHDOG_LOG=watchdog.log "$B/watchdog_ct_s2_3070.sh" "$(date -u -d @$DL +%FT%TZ)" "$(date -u -d @$((DL + 60)) +%FT%TZ)" "$NAME" &
WD=$!; trap 'kill $WD 2>/dev/null' EXIT
say "stress queue start, deadline $(date -u -d @$DL +%FT%T) (watchdog pid $WD)"
R="docker run --rm --name $NAME --gpus all --shm-size 2g -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -v $B:/w -v <data root>/ct-z12-l1/runs:/l1:ro -v <data root>/claude-ft-bench/hf:/root/.cache/huggingface -w /w claude-ft-bench:cuda-gcc"
for a in "$@"; do
  [ "$(date -u +%s)" -lt "$DL" ] || { say "deadline reached; stress $a not started"; break; }
  ad=runs/${a}_s0/adapter; [ "$a" = GRP ] && ad=/l1/GRP_s0/adapter
  o=runs/stress_$a.json
  [ -f "$o" ] && { say "skip stress $a: $o exists"; continue; }
  say "start stress $a"
  $R sh -c "sha256sum $ad/adapter_model.safetensors >> runs/adapters.sha256 && python z12_l1b_eval.py eval --arm GR --adapter $ad --data dataS --files testSTRESS --no-repair --out $o.part && mv $o.part $o" >> "runs/stress_$a.out" 2>&1
  rc=$?; say "end stress $a exit=$rc"; [ $rc -eq 0 ] && sha256sum "$o" >> runs/SHA256SUMS
done
say "stress queue end"
