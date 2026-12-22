#!/bin/bash
# Start guard for the CT S1B smoke (coordinator's slot 25.11.2026: after Z4 step 0's EXIT probe, deadline 20:30 UTC, card free by
# 21:00). Not part of the frozen code: it only decides WHEN run_ct_s1b_3070.sh (frozen, unchanged) starts.
# Starts the smoke only when (1) no container named claude-* runs and (2) the vision llama-server runs AND answers a real chat
# request (the state the previous job's EXIT probe leaves behind). Checks every 60 s; gives up without starting at 20:15 UTC.
B=$(cd "$(dirname "$0")" && pwd); LOG=$B/runs/wait.log; mkdir -p "$B/runs"
say() { echo "$(date -u +%FT%T) $*" >> "$LOG"; }
GIVEUP=$(date -u -d "2026-11-25T20:15:00Z" +%s)
EARLIEST=$(date -u -d "2026-11-25T18:00:00Z" +%s)  # Z3-G, Z1 probe and Z4 step 0 come first; gaps between them must not trigger
say "waiting for: not before 18:00 UTC, no claude-* container, llama-server up and answering; give up at 20:15 UTC"
while [ "$(date -u +%s)" -lt "$GIVEUP" ]; do
  busy=$(docker ps --format '{{.Names}}' | grep '^claude-' | tr '\n' ' ')
  up=$(docker ps --format '{{.Names}}' | grep -x llama-server)
  if [ "$(date -u +%s)" -ge "$EARLIEST" ] && [ -z "$busy" ] && [ -n "$up" ]; then
    r=$(curl -s -m 60 http://127.0.0.1:8000/v1/chat/completions -H 'Content-Type: application/json' \
      -d '{"messages":[{"role":"user","content":"Reply with the single word OK."}],"chat_template_kwargs":{"enable_thinking":false}}')
    if echo "$r" | grep -q '"content"'; then
      say "conditions met (no claude-* container; llama-server probe OK) -> starting smoke"
      "$B/run_ct_s1b_3070.sh" 2026-11-25T20:30:00Z 0 smoke
      say "smoke runner returned $?"
      exit 0
    fi
  fi
  sleep 60
done
say "GAVE UP at 20:15 UTC: conditions not met (busy='$busy', llama-server='$up'); smoke NOT started"
