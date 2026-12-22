#!/bin/bash
# Start guard for the 9 scored CT S1B runs in the coordinator's slots (assigned 25.11.2026): 27.11 and 28.11, 06:00-21:00 UTC each.
# Not part of the frozen protocol: it only decides WHEN run_ct_s1b_3070.sh starts. Per day: wait until 06:00 UTC; then wait until
# no container named claude-* runs and the vision llama-server, if it runs, answers a real chat request (the state the previous
# job's EXIT probe leaves). Then the runner with the coordinator's rules: a job starts only if its worst case ends by 21:00
# (GR 4.5 h -> by 16:30, G 2.5 h -> by 18:30, D 2 h -> by 19:00); every job is killed at 20:55 at the latest. Order: GR, G, D
# (seeds 0-1; seed 2 on the RTX 3060, Amendment 2); finished jobs are skipped, so day 2 continues where day 1 stopped. No start after 16:30 if the card stays busy.
B=$(cd "$(dirname "$0")" && pwd); LOG=$B/runs/wait.log; mkdir -p "$B/runs"
say() { echo "$(date -u +%FT%T) $*" >> "$LOG"; }
JOBS="GR:0 GR:1 G:0 G:1 D:0 D:1"  # PREREG_CT_S1B_AMEND2: seed 2 of every arm runs on the RTX 3060
for DAY in 2026-11-27 2026-11-28; do
  OPEN=$(date -u -d "${DAY}T06:00:00Z" +%s); LAST=$(date -u -d "${DAY}T19:00:00Z" +%s)
  say "day $DAY: waiting for 06:00 UTC, then no claude-* container and llama-server answering (if up); last start 19:00 UTC"
  while [ "$(date -u +%s)" -lt "$OPEN" ]; do sleep 60; done
  started=0
  while [ "$(date -u +%s)" -lt "$LAST" ]; do
    busy=$(docker ps --format '{{.Names}}' | grep '^claude-' | tr '\n' ' ')
    up=$(docker ps --format '{{.Names}}' | grep -x llama-server)
    ok=1
    if [ -n "$up" ]; then
      r=$(curl -s -m 60 http://127.0.0.1:8000/v1/chat/completions -H 'Content-Type: application/json' \
        -d '{"messages":[{"role":"user","content":"Reply with the single word OK."}],"chat_template_kwargs":{"enable_thinking":false}}')
      echo "$r" | grep -q '"content"' || ok=0
    fi
    if [ -z "$busy" ] && [ "$ok" = 1 ]; then
      say "day $DAY: conditions met (no claude-* container; llama-server '${up:-not running}') -> runner"
      START_BY="${DAY}T21:00:00Z" "$B/run_ct_s1b_3070.sh" "${DAY}T20:55:00Z" "D=7200,G=9000,GR=16200" $JOBS
      say "day $DAY: runner returned $?"; started=1; break
    fi
    sleep 60
  done
  [ "$started" = 1 ] || say "day $DAY: NOT started by 19:00 UTC (busy='$busy', llama-server='$up', probe ok=$ok)"
done
n=$(ls "$B"/runs/{D,G,GR}_s[01]/eval.json 2>/dev/null | wc -l)
say "slots over: $n of 6 3070 runs have eval.json"
