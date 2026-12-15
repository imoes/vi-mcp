#!/bin/bash
# qread3 stage 5, Amendment 3: the LLM-server part of the joiner plan, with write_q_s5.py unchanged.
# Steps, in this order, each at 3 parallel and each ending at UNTIL_UTC by the writer's own rule:
#   1. j_audit_q   Qwen4's audit of every kept Q text   (write_q_s5.py audit Q;  refused unless run_q/sample.txt exists)
#   2. j_audit_q3  Qwen4's audit of every kept Q3 text  (write_q_s5.py audit Q3)
#   3. j_dev       Qwen4 writes the 120 dev worlds      (write_q_s5.py write D, worlds_dev.jsonl, prompts_D.jsonl)
# A step that exits non-zero ends the night: the steps after it do not start, and the exit is logged.
# Before and after every step: /health, /props and /slots, one line each in run_q/record.md (as block_s5.sh writes them).
# usage: QWEN4_BASE=<server base URL> DATA=<data dir> night_j_s5.sh UNTIL_UTC   (run from research/philosophy/)
# The server's address comes only from the environment, so no host name is in the repository.
set -u
UNTIL=$1
D=${DATA:-$HOME/Dev/data}/qread3s5; O=$D/run_q; B=${QWEN4_BASE:?set QWEN4_BASE}
VENV_SITE=${VENV_SITE:-$HOME/Dev/code/vi-mcp/.venv/lib/python3.12/site-packages}
MODEL=qwen4-35b-a3b; BUILD=b12977-1579b0254
snap() {
  curl -sS -m 20 "$B/props" -o "$O/props_$1_$2.json"
  curl -sS -m 20 "$B/slots" -o "$O/slots_$1_$2.json"
  echo "  $2 $(date -u +%FT%TZ) health $(curl -sS -m 20 "$B/health") props $(sha256sum "$O/props_$1_$2.json" | cut -c1-16)" \
       "slots $(sha256sum "$O/slots_$1_$2.json" | cut -c1-16)" \
       "$(grep -o '"speculative.types":"[^"]*"' "$O/slots_$1_$2.json" | sort -u | tr '\n' ' ')" \
       "busy $(grep -o '"is_processing":true' "$O/slots_$1_$2.json" | grep -c .)" >> "$O/record.md"
}
step() {  # NAME then write_q_s5.py's arguments
  local name=$1; shift
  echo "- $(date -u +%FT%TZ) amend3 step $name: write_q_s5.py $1 $2 until $UNTIL parallel 3" >> "$O/record.md"
  snap "$name" start
  systemd-run --user --scope -q -p MemoryMax=6G -p MemorySwapMax=0 env OMP_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$VENV_SITE" \
    /usr/bin/python3.12 -B qread3s5/write_q_s5.py "$@" >> "$O/j_blocks.out" 2>> "$O/j_blocks.err"
  local rc=$?
  echo "  end exit $rc" >> "$O/record.md"
  snap "$name" end
  return $rc
}
step j_audit_q audit Q "$D/train/worlds_train.jsonl" "$O" "$B" "$UNTIL" "$MODEL" "$BUILD" 3 &&
step j_audit_q3 audit Q3 "$D/train/worlds_train.jsonl" "$O" "$B" "$UNTIL" "$MODEL" "$BUILD" 3 &&
step j_dev write D "$D/train/worlds_dev.jsonl" "$D/train/prompts_D.jsonl" "$O" "$B" "$UNTIL" "$MODEL" "$BUILD" 3
rc=$?
echo "- $(date -u +%FT%TZ) amend3 night ends, exit $rc; server released" >> "$O/record.md"
exit $rc
