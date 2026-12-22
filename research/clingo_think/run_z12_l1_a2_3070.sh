#!/bin/bash
# PREREG_CT_Z12_L1_AMEND2 runner (RTX 3070): eval only. The frozen S2 eval (s2.py eval) of the existing full-run adapters on
# dataW/test*.jsonl (testD7F4W: Claude author set, testD7F4G: GPT author set, Amendment 2b; every test file there). Nothing is trained.
# Job directory: s2.py, s2_score.py, s2_data.py, z3q.py, s1a_common.py, ct_s0.py, clingo_run_portable.py + code.sha256 (the S2 code
# hashes, unchanged), watchdog_ct_s2_3070.sh, this runner + CODE_Z12_L1_A2_RUN.sha256, data/ with DATA_Z12_L1.sha256.
# usage: run_z12_l1_a2_3070.sh DEADLINE_UTC JOB...  JOB = GR:S | D:S   adapter runs/<arm>P_s<S>/adapter (must have its eval.json)
# - output runs_a2/<arm>P_s<S>.json; refuses an existing output; the budget is the arm's of data/audit.json (copied to dataW).
# - Hard kill at DEADLINE_UTC by watchdog_ct_s2_3070.sh on the container name claude-ct-z12-l1; no job starts after it.
# - The vision llama-server is stopped once (logged) and restarted + probed on exit (logged).
# - No counts line: results are read only after the coordinator's recount. Log: runs_a2/queue.log (UTC).
B=$(cd "$(dirname "$0")" && pwd); LOG=$B/runs_a2/queue.log; mkdir -p "$B/runs_a2"; NAME=claude-ct-z12-l1
DL=$(date -u -d "$1" +%s) || exit 2; shift
say() { echo "$(date -u +%FT%T) $*" >> "$LOG"; }
cd "$B" && sha256sum -c --quiet code.sha256 >> "$LOG" 2>&1 || { say "HASH-MISMATCH code.sha256"; exit 1; }
sha256sum -c --quiet CODE_Z12_L1_A2_RUN.sha256 >> "$LOG" 2>&1 || { say "HASH-MISMATCH CODE_Z12_L1_A2_RUN.sha256"; exit 1; }
(cd data && sha256sum -c --quiet DATA_Z12_L1.sha256) >> "$LOG" 2>&1 || { say "HASH-MISMATCH data"; exit 1; }
(cd dataW && sha256sum -c --quiet DATA_Z12_L1_A2.sha256) >> "$LOG" 2>&1 || { say "HASH-MISMATCH dataW"; exit 1; }
docker ps --format '{{.Names}}' | grep -q '^claude-' && { say "refuse: a claude-* container runs"; exit 1; }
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
WATCHDOG_LOG=watchdog_z12_l1_a2.log "$B/watchdog_ct_s2_3070.sh" "$(date -u -d @$DL +%FT%TZ)" "$(date -u -d @$((DL + 60)) +%FT%TZ)" "$NAME" &
WD=$!
say "queue start, deadline $(date -u -d @$DL +%FT%T) (watchdog pid $WD), jobs: $*"
R="docker run --rm --name $NAME --gpus all --shm-size 2g -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -v $B:/w -v <data root>/claude-ft-bench/hf:/root/.cache/huggingface -w /w claude-ft-bench:cuda-gcc"
for job in "$@"; do
  [ "$(date -u +%s)" -lt "$DL" ] || { say "deadline reached; $job not started"; break; }
  arm=${job%%:*}; s=${job#*:}; d=runs/${arm}P_s$s; o=runs_a2/${arm}P_s$s.json
  case $arm in D|GR) ;; *) say "unknown job $job"; continue;; esac
  [ -f "$d/eval.json" ] || { say "skip $job: $d/eval.json missing (adapter not finished)"; continue; }
  [ -f "$o" ] && { say "skip $job: $o exists"; continue; }
  say "start $job"
  $R sh -c "python s2.py eval --arm $arm --adapter $d/adapter --data dataW --out $o.part && mv $o.part $o" >> "$B/runs_a2/${arm}P_s$s.out" 2>&1
  rc=$?; say "end $job exit=$rc"
  [ $rc -eq 0 ] && $R sh -c "sha256sum $o" >> "$B/runs_a2/SHA256SUMS"
done
say "queue end"
