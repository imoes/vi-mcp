#!/bin/bash
# qread3 stage 5, Amendment 1: one Qwen4 writing block with write_q_s5.py, unchanged.
# Before and after the block it records /health, /props and /slots, and writes one line for each to WRITER_DIR/record.md.
# usage: QWEN4_BASE=<server base URL> DATA=<data dir> block_s5.sh NAME TAG PROMPTS_FILE UNTIL_UTC PARALLEL [LIMIT]
# Run it from research/philosophy/. The server's address comes only from the environment, so no host name is in the repository.
set -u
NAME=$1; TAG=$2; PROMPTS=$3; UNTIL=$4; PAR=$5; LIMIT=${6:-}
D=${DATA:-$HOME/Dev/data}/qread3s5; O=$D/run_q; B=${QWEN4_BASE:?set QWEN4_BASE}
VENV_SITE=${VENV_SITE:-$HOME/Dev/code/vi-mcp/.venv/lib/python3.12/site-packages}
snap() {
  curl -sS -m 20 "$B/props" -o "$O/props_${NAME}_$1.json"
  curl -sS -m 20 "$B/slots" -o "$O/slots_${NAME}_$1.json"
  echo "  $1 $(date -u +%FT%TZ) health $(curl -sS -m 20 "$B/health") props $(sha256sum "$O/props_${NAME}_$1.json" | cut -c1-16)" \
       "slots $(sha256sum "$O/slots_${NAME}_$1.json" | cut -c1-16)" \
       "$(grep -o '"speculative.types":"[^"]*"' "$O/slots_${NAME}_$1.json" | sort -u | tr '\n' ' ')" \
       "busy $(grep -o '"is_processing":true' "$O/slots_${NAME}_$1.json" | grep -c .)" >> "$O/record.md"
}
echo "- block $NAME: write $TAG $(basename "$(dirname "$PROMPTS")")/$(basename "$PROMPTS") until $UNTIL parallel $PAR limit ${LIMIT:-none}" >> "$O/record.md"
snap start
systemd-run --user --scope -q -p MemoryMax=6G -p MemorySwapMax=0 env OMP_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$VENV_SITE" \
  /usr/bin/python3.12 -B qread3s5/write_q_s5.py write "$TAG" "$D/train/worlds_train.jsonl" "$PROMPTS" "$O" "$B" "$UNTIL" \
  qwen4-35b-a3b b12977-1579b0254 "$PAR" $LIMIT >> "$O/blocks.out" 2>> "$O/blocks.err"
echo "  end exit $?" >> "$O/record.md"
snap end
