#!/bin/bash
# PREREG_CT_EI_DRAFT pre-check P3 stage B on the RTX 3070 (released by the user 2026-12-09, "2 ja", relayed by the coordinator).
# Generation only (nothing is trained or scored here): ei_p3b_qwen.py, GR seed 0 start adapter (sha checked inside), 200 family-4
# training questions (p3b_questions.jsonl, sha checked here), greedy + K = 8 at T = 1.0. One container, one process.
# Refuses while a claude-* container or llama-server runs. Hard stop by watchdog 75 min after the start. Log: out/p3b.log (UTC).
# Outputs go to the coordinator unread, with sha256 (out/SHA256SUMS).
B=$(cd "$(dirname "$0")" && pwd); mkdir -p "$B/out" "$B/runs"; LOG=$B/out/p3b.log; NAME=claude-ei-p3b
ADAPTER=<data root>/ct-s2-main/runs/GR_s0/adapter
say() { echo "$(date -u +%FT%T) $*" >> "$LOG"; }
if docker ps --format '{{.Names}}' | grep -qE '^claude-|^llama-server$'; then say "refuse: a claude-* container or llama-server runs"; exit 1; fi
(cd "$B/data" && sha256sum -c --quiet p3b_questions.sha256) >> "$LOG" 2>&1 || { say "HASH-MISMATCH p3b_questions"; exit 1; }
STOP_AT=$(date -u -d "+75 min" +%FT%TZ); KILL_AT=$(date -u -d "+76 min" +%FT%TZ)
WATCHDOG_LOG=watchdog_p3b.log "$B/watchdog_ct_s2_3070.sh" "$STOP_AT" "$KILL_AT" "$NAME" &
WD=$!; trap 'kill $WD 2>/dev/null' EXIT
say "p3b start, stop at $STOP_AT (watchdog pid $WD)"
docker run --rm --name $NAME --gpus all --shm-size 2g -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 \
  -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -v "$B":/k -v $ADAPTER:/adapter:ro \
  -v <data root>/claude-ft-bench/hf:/root/.cache/huggingface -w /k/clingo_think claude-ft-bench:cuda-gcc \
  python ei_p3b_qwen.py --items /k/data/p3b_questions.jsonl --adapter /adapter --seed 0 --out /k/out/p3b_s0.jsonl \
  >> "$B/out/p3b.out" 2>&1
RC=$?
say "p3b end exit=$RC"
(cd "$B/out" && sha256sum p3b_s0.jsonl p3b_s0.jsonl.meta.json p3b.out > SHA256SUMS 2>> "$LOG")
say "sha256 written"
