#!/bin/bash
# PREREG_CT_S1B_AMEND3 deployment on the RTX 3070 (run once, detached, from the job directory). Not part of the scored code.
# 1. waits until today's queue (started 2026-11-27T06:00) has ended and its EXIT trap is done (queue.log), and no claude-*
#    container runs (D:1 must finish on the code it started with);
# 2. swaps in the fixed s1b.py and code.sha256 (uploaded as s1b_amend3.py / code.sha256.amend3; the frozen file is kept as
#    s1b_frozen_amend1.py) and checks code.sha256;
# 3. GPU check (gpu_check_amend3.py, not scored): frozen and fixed s1b.py, G_s0's adapter, memory fraction 0.5 (fixed code
#    inconclusive -> once more at 0.4); the vision llama-server is stopped for it and started again afterwards;
# 4. only if the fixed code passes: run_ct_s1b_3070.sh reruns G:0 from scratch with today's slot rule (START_BY 21:00 UTC).
# Log: runs/amend3.log (UTC).
B=$(cd "$(dirname "$0")" && pwd); LOG=$B/runs/amend3.log; cd "$B" || exit 1
say() { echo "$(date -u +%FT%T) $*" >> "$LOG"; }
GIVEUP=$(date -u -d "2026-11-27T18:30:00Z" +%s)  # G worst case 9,000 s must end before 21:00 UTC
say "waiting for today's queue end (queue.log), its llama-server restart, and no claude-* container; give up at 18:30 UTC"
while :; do
  [ "$(date -u +%s)" -ge "$GIVEUP" ] && { say "GAVE UP at 18:30 UTC: queue not ended; nothing changed (guard reruns G:0 on 28.11 only after the swap — do it by hand)"; exit 1; }
  ended=$(awk '$1>="2026-11-27T06:00:11" && /queue end/' runs/queue.log | tail -1)
  trap_done=$(awk '$1>="2026-11-27T06:00:11" && /llama-server probe|llama-server was not running/' runs/queue.log | tail -1)
  busy=$(docker ps --format '{{.Names}}' | grep '^claude-' | tr '\n' ' ')
  if [ -n "$ended" ] && [ -n "$trap_done" ] && [ -z "$busy" ]; then break; fi
  sleep 60
done
say "queue ended: '$ended' / '$trap_done'"
cp -p s1b.py s1b_frozen_amend1.py && cp s1b_amend3.py s1b.py && cp code.sha256.amend3 code.sha256
if sha256sum -c --quiet code.sha256 >> "$LOG" 2>&1; then say "fixed code in place, code.sha256 OK ($(sha256sum s1b.py | cut -c1-16))"
else say "HASH-MISMATCH after the swap; stop"; exit 1; fi
WAS=0; docker ps --format '{{.Names}}' | grep -qx llama-server && WAS=1
[ "$WAS" = 1 ] && { docker stop llama-server >/dev/null; say "llama-server stopped for the GPU check"; }
mkdir -p runs/amend3_check
C="docker run --rm --name claude-ct-s1b-check --gpus all --shm-size 2g -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 -v $B:/w -v <data root>/claude-ft-bench/hf:/root/.cache/huggingface -w /w claude-ft-bench:cuda-gcc"
check() {  # $1 = s1b file, $2 = fraction, $3 = name
  timeout 1800 $C python gpu_check_amend3.py "$1" runs/G_s0/adapter "$2" "runs/amend3_check/$3.json" >> runs/amend3_check/$3.out 2>&1
  say "check $3 ($1, fraction $2): $(tail -1 runs/amend3_check/$3.out | cut -c1-400)"
}
check s1b_frozen_amend1.py 0.5 frozen_0.5
check s1b.py 0.5 fixed_0.5
P=$(python3 -c "import json;r=json.load(open('runs/amend3_check/fixed_0.5.json'));print('pass' if r['pass'] else ('nooom' if not r['oom_seen'] else 'fail'))" 2>/dev/null)
if [ "$P" = nooom ]; then check s1b.py 0.4 fixed_0.4
  P=$(python3 -c "import json;r=json.load(open('runs/amend3_check/fixed_0.4.json'));print('pass' if r['pass'] else 'fail')" 2>/dev/null); fi
[ "$WAS" = 1 ] && { docker start llama-server >/dev/null; say "llama-server started again (the runner stops and restarts + probes it)"; sleep 30; }
if [ "$P" != pass ]; then say "GPU CHECK NOT PASSED ($P): no rerun; tell the coordinator and the user"; exit 1; fi
say "GPU check passed -> rerun G:0 from scratch on the fixed code (slot rule START_BY 21:00 UTC)"
START_BY=2026-11-27T21:00:00Z ./run_ct_s1b_3070.sh 2026-11-27T20:55:00Z "D=7200,G=9000,GR=16200" G:0
say "runner returned $?"
