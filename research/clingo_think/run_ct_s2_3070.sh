#!/bin/bash
# PREREG_CT_S2 runner (scored, Qwen part) for the RTX 3070 (8 GB), derived from run_ct_s1b_3070.sh. Run from the job directory on
# the GPU host that holds s2.py, s2_score.py, z3q.py, s1a_common.py, ct_s0.py, clingo_run_portable.py, code.sha256 and data/
# (DATA_S2.sha256). Before the first job the token audit runs once (s2.py audit -> data/audit.json: the frozen per-arm budgets).
# usage: [START_BY=UTC] run_ct_s2_3070.sh DEADLINE_UTC EST JOB...   JOB = smoke | probe | D:S | Diter:S | G:S | GR:S
#   EST = seconds for every job, or per arm "D=9000,Diter=14400,G=9000,GR=12600" (worst case per job). With START_BY set (coordinator's slot
#   rule of 25.11.2026: a job starts only if its worst case ends before the slot's end), a job starts only if now + EST <= START_BY;
#   without it, EST + 20 % must end before DEADLINE_UTC. DEADLINE_UTC is the hard kill time (watchdog).
#   smoke: arm G, seed 0, 30 steps + eval of 32 items per test file — NOT scored, for the GPU-hour estimate.
#   probe: arm GR, seed 0, 3 steps on the 48 longest GR rows (memory probe, PREREG_CT_S1B_AMEND1) — NOT scored.
# A job starts only if EST_SECONDS (+20 %) ends before DEADLINE_UTC; every job is killed at the deadline at the latest (technical
# failure: rerun later from scratch, named). If the vision llama-server runs, it is stopped once and restarted + probed in the EXIT
# trap. Outputs: runs/<job>/ (train.log, train_done.json, adapter/, eval.json) + runs/SHA256SUMS; log: runs/queue.log (UTC).
B=$(cd "$(dirname "$0")" && pwd); LOG=$B/runs/queue.log; mkdir -p "$B/runs"
DL=$(date -u -d "$1" +%s); [ "$DL" -lt "$(date -u +%s)" ] && DL=$((DL + 86400)); EST=$2; shift 2
SB=""; [ -n "$START_BY" ] && SB=$(date -u -d "$START_BY" +%s)
est_of() { case $EST in *=*) echo "$EST" | tr ',' '\n' | sed -n "s/^$1=//p";; *) echo "$EST";; esac; }
say() { echo "$(date -u +%FT%T) $*" >> "$LOG"; }
cd "$B" && sha256sum -c --quiet code.sha256 >> "$LOG" 2>&1 || { say "HASH-MISMATCH code"; exit 1; }
(cd data && sha256sum -c --quiet DATA_S2.sha256) >> "$LOG" 2>&1 || { say "HASH-MISMATCH data"; exit 1; }
WAS_RUNNING=0
if docker ps --format '{{.Names}}' | grep -qx llama-server; then WAS_RUNNING=1; fi
restart() {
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
say "queue start, deadline $(date -u -d @$DL +%FT%T), est ${EST}s per job, jobs: $*"
if [ "$WAS_RUNNING" = 1 ]; then docker stop llama-server >/dev/null; say "llama-server stopped"; fi
R="docker run --rm --name claude-ct-s2 --gpus all --shm-size 2g -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -v $B:/w -v <data root>/claude-ft-bench/hf:/root/.cache/huggingface -w /w claude-ft-bench:cuda-gcc"
if [ ! -f "$B/data/audit.json" ]; then
  $R python s2.py audit --data data >> "$B/runs/audit.out" 2>&1; arc=$?; say "audit exit=$arc $(tr -d '\n ' < "$B/data/audit.json" 2>/dev/null | cut -c1-300)"
  [ $arc -eq 0 ] || { say "audit failed; stop"; exit 1; }
  sha256sum "$B/data/audit.json" >> "$B/runs/SHA256SUMS"
fi
for job in "$@"; do
  if [ "$job" = smoke ]; then arm=G; s=0; d=runs/smoke; extra_t="--max-steps 30"; extra_e="--limit 32"
  elif [ "$job" = probe ]; then  # Amendment 1: memory probe, the 48 longest GR rows (3 steps), training only, NOT scored
    say "start probe"; timeout $((DL - $(date -u +%s))) $R sh -c "python s2.py train --arm GR --seed 0 --data data --out runs/probe --max-steps 3 --longest-probe" >> "$B/runs/probe.out" 2>&1; prc=$?
    say "end probe exit=$prc $(tail -1 $B/runs/probe/train.log 2>/dev/null)"; continue
  else arm=${job%%:*}; s=${job#*:}; d=runs/${arm}_s$s; extra_t=""; extra_e=""; fi
  case $arm in D|Diter|G|GR) ;; *) say "unknown job $job"; continue;; esac
  now=$(date -u +%s); left=$((DL - now))
  if [ -f "$B/$d/eval.json" ]; then say "skip $job: done"; continue; fi
  e=$(est_of "$arm"); [ -z "$e" ] && { say "skip $job: no estimate for arm $arm"; continue; }
  if [ "$job" != smoke ] && [ -n "$SB" ] && [ $((now + e)) -gt "$SB" ]; then say "skip $job: worst case ${e}s does not end before $(date -u -d @$SB +%T) (waits for the next slot)"; continue; fi
  if [ "$job" != smoke ] && [ -z "$SB" ] && [ $((e * 12 / 10)) -gt $left ]; then say "skip $job: estimate ${e}s +20 % does not fit (${left}s left)"; continue; fi
  if [ -d "$B/$d" ]; then $R sh -c "rm -rf $d"; say "removed unfinished $d (technical failure earlier; rerun from scratch)"; fi
  say "start $job"
  c="python s2.py train --arm $arm --seed $s --data data --out $d $extra_t && python s2.py eval --arm $arm --adapter $d/adapter --data data --out $d/eval.json $extra_e"
  timeout $left $R sh -c "$c" >> "$B/runs/${job/:/_s}.out" 2>&1; rc=$?
  say "end $job exit=$rc"
  if [ $rc -eq 0 ]; then
    say "counts $job $(python3 -c "import json;r=json.load(open('$B/$d/eval.json'));print({k:(v['n'],v['solved'],v['budget_hits']) for k,v in r['sets'].items()}, 'eval_s', r['seconds'])") train $(python3 -c "import json;r=json.load(open('$B/$d/train_done.json'));print(r['steps'],'steps',r['seconds'],'s')")"
    $R sh -c "find $d -type f | sort | xargs sha256sum" >> "$B/runs/SHA256SUMS"
  fi
done
say "queue end"
