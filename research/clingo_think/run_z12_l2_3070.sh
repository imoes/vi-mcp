#!/bin/bash
# PREREG_CT_Z12_L2 runner on the RTX 3070: vote against repair, evaluation only, on the stored CT-S2 GR adapters (seeds 0, 1, 2).
# - Refuses unless code.sha256 (S2), data/DATA_S2.sha256 and CODE_Z12_L2.sha256 check, the three GR runs have adapter/ and eval.json,
#   and no claude-* container runs.
# - Stops the vision llama-server if it runs (logged with UTC time), restarts and probes it on exit (logged), as run_ct_s2_3070.sh.
# - Hard limit LIMIT_S (prereg: 3 h) through watchdog_ct_s2_3070.sh on the container name claude-ct-z12-l2; no new job starts after
#   the limit. One container at a time: smoke (16 testI items, unscored), then GR_s0, GR_s1, GR_s2.
# - Outputs in runs_z12_l2/ (never inside runs/GR_s*): smoke.json, GR_s{0,1,2}.vote.json, *.out, run.log, SHA256SUMS.
# usage: run_z12_l2_3070.sh JOB_DIR LIMIT_S        e.g. run_z12_l2_3070.sh <data root>/…/ct-s2-main 10800
B=$1; LIM=$2; NAME=claude-ct-z12-l2; O=runs_z12_l2
[ -n "$LIM" ] || { echo "usage: $0 JOB_DIR LIMIT_S"; exit 2; }
cd "$B" || exit 2; mkdir -p "$O"; LOG=$B/$O/run.log
say() { echo "$(date -u +%FT%T) $*" >> "$LOG"; }
sha256sum -c --quiet code.sha256 >> "$LOG" 2>&1 || { say "HASH-MISMATCH code.sha256"; exit 1; }
(cd data && sha256sum -c --quiet DATA_S2.sha256) >> "$LOG" 2>&1 || { say "HASH-MISMATCH data"; exit 1; }
sha256sum -c --quiet CODE_Z12_L2.sha256 >> "$LOG" 2>&1 || { say "HASH-MISMATCH CODE_Z12_L2.sha256"; exit 1; }
for s in 0 1 2; do
  [ -d runs/GR_s$s/adapter ] && [ -f runs/GR_s$s/eval.json ] || { say "refuse: runs/GR_s$s lacks adapter/ or eval.json"; exit 1; }
  [ -f "$O/GR_s$s.vote.json" ] && { say "refuse: $O/GR_s$s.vote.json exists"; exit 1; }
done
docker ps --format '{{.Names}}' | grep -q '^claude-' && { say "refuse: a claude-* container runs"; exit 1; }
say "hashes OK (code.sha256, DATA_S2.sha256, CODE_Z12_L2.sha256)"
WAS_RUNNING=0
if docker ps --format '{{.Names}}' | grep -qx llama-server; then WAS_RUNNING=1; fi
WD=""
restart() {
  [ -n "$WD" ] && kill "$WD" 2>/dev/null
  [ "$WAS_RUNNING" = 1 ] || { say "llama-server was not running before; left as is"; return; }
  docker start llama-server >/dev/null; say "llama-server started"
  for i in $(seq 1 60); do
    r=$(curl -s -m 60 http://127.0.0.1:8000/v1/chat/completions -H 'Content-Type: application/json' \
      -d '{"messages":[{"role":"user","content":"Reply with the single word OK."}],"chat_template_kwargs":{"enable_thinking":false}}')
    if echo "$r" | grep -q '"content"'; then say "llama-server probe OK: $(echo "$r" | grep -o '"content":"[^"]*"' | head -1)"; return; fi
    sleep 10
  done
  say "llama-server probe FAILED after 10 min"
}
trap restart EXIT
if [ "$WAS_RUNNING" = 1 ]; then docker stop llama-server >/dev/null; say "llama-server stopped"; fi
t0=$(date -u +%s); END=$((t0 + LIM))
WATCHDOG_LOG=watchdog_z12_l2.log "$B/watchdog_ct_s2_3070.sh" "$(date -u -d @$END +%FT%TZ)" "$(date -u -d @$((END + 60)) +%FT%TZ)" "$NAME" &
WD=$!
say "start (hard limit ${LIM}s until $(date -u -d @$END +%FT%TZ), watchdog pid $WD)"
R="docker run --rm --name $NAME --gpus all --shm-size 2g -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -v $B:/w -v <data root>/claude-ft-bench/hf:/root/.cache/huggingface -w /w claude-ft-bench:cuda-gcc"
$R python z12_vote.py smoke --run runs/GR_s0 --data data --out $O/smoke.json >> "$B/$O/smoke.out" 2>&1
say "smoke exit=$? ($(( $(date -u +%s) - t0 ))s)"
for s in 0 1 2; do
  [ "$(date -u +%s)" -lt "$END" ] || { say "limit reached; GR_s$s not started"; break; }
  t1=$(date -u +%s); say "start GR_s$s"
  $R python z12_vote.py run --run runs/GR_s$s --data data --files testD5,testD7 --out $O/GR_s$s.vote.json >> "$B/$O/GR_s$s.out" 2>&1
  say "end GR_s$s exit=$? ($(( $(date -u +%s) - t1 ))s)"
done
(cd "$O" && sha256sum *.json > SHA256SUMS); say "sha256 of $O/*.json written to $O/SHA256SUMS"
