#!/bin/bash
# qread3 stage 5, Amendment 1: runs the frozen rule for the rest of the Qwen4 window. It chooses nothing that the rule does not fix.
# Steps:
#   1. Wait until the running Q block (LIMIT 1300) has ended.
#   2. The L40 probe (Q, q_l40/prompts_Q.jsonl, LIMIT 60), then the Q3 probe (Q3, prompts_Q3.jsonl, LIMIT 60). Both run at 3 parallel.
#   3. Case (a) if the probe kept >= 6 of its 60 L40 worlds: a cycle of 30-minute blocks [Q L40, Q3, Q3]. Case (b) otherwise: Q3 only.
#   4. After every block, pool_s5.py runs. Once both arms hold both floors, Q3 stops: in case (a) the rest goes to Q L40; in case (b)
#      the writing ends.
# Every block, the probes included, ends by the writer's own UNTIL_UTC. The last block ends at LAST_UNTIL, which is kept before the
# window's hard end, so that the calls in flight and the end snapshot finish before it.
# usage: QWEN4_BASE=<base URL> DATA=<data dir> night_s5.sh LAST_UNTIL_UTC   (run from research/philosophy/)
set -u
LAST=$1
D=${DATA:-$HOME/Dev/data}; S=$D/qread3s5; O=$S/run_q; HERE=qread3s5
VENV_SITE=${VENV_SITE:-$HOME/Dev/code/vi-mcp/.venv/lib/python3.12/site-packages}
PY="systemd-run --user --scope -q -p MemoryMax=6G -p MemorySwapMax=0 env OMP_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$VENV_SITE /usr/bin/python3.12 -B"
log() { echo "- $(date -u +%FT%TZ) night: $*" >> "$O/record.md"; }
epoch() { date -u -d "$1" +%s; }
iso() { date -u -d "@$1" +%FT%TZ; }
pool() {
  $PY $HERE/pool_s5.py "$D/kit41/c7_score/in/kollektiv120.py" "$S/train" "$O" "$D/qread3s2/texts" "$D/qread3s2/audit_batches/audit.jsonl" \
    "$D/qread3s3/texts" "$D/qread3s4/texts" > "$O/pool_$1.json" 2>> "$O/blocks.err"
  local rc=$?
  log "pool after $1 exit $rc sha $(sha256sum "$O/pool_$1.json" | cut -c1-16) $($PY -c "
import json; r = json.load(open('$O/pool_$1.json'))
print('Tq', r['Tq']['by_facts'], r['Tq']['two_or_three'], r['Tq']['three'], 'Tw', r['Tw']['by_facts'], r['Tw']['two_or_three'], r['Tw']['three'], 'hold', r['both_arms_hold'])" 2>&1)"
}
holds() { $PY -c "import json, sys; sys.exit(0 if json.load(open('$O/pool_$1.json'))['both_arms_hold'] else 1)"; }
block() {  # NAME TAG PROMPTS UNTIL [LIMIT]
  if [ "$(epoch "$4")" -le "$(date -u +%s)" ]; then log "block $1 skipped: its end $4 has passed"; return; fi
  bash $HERE/block_s5.sh "$1" "$2" "$3" "$4" 3 ${5:-}
  pool "$1"
}

while pgrep -f "write_q_s5.py write Q .*prompts_Q.jsonl .* 3 1300" > /dev/null; do sleep 30; done
log "the Q block with LIMIT 1300 has ended; L20 decided: $(cat "$O/texts_Q.jsonl" "$O/failed_Q.jsonl" | grep -c '"rung": "L20"')"
pool q_l20to300

block q_l40probe Q "$S/q_l40/prompts_Q.jsonl" "$LAST" 60
k40=$(grep -c '"rung": "L40"' "$O/texts_Q.jsonl"); f40=$(grep -c '"rung": "L40"' "$O/failed_Q.jsonl")
log "L40 probe: kept $k40 failed $f40"
block q3probe Q3 "$S/train/prompts_Q3.jsonl" "$LAST" 60

if [ "$((k40 + f40))" -ge 60 ] && [ "$k40" -ge 6 ]; then CASE=a; CYCLE="L40 Q3 Q3"; else CASE=b; CYCLE="Q3"; fi
log "case ($CASE): L40 probe kept $k40 of $((k40 + f40)); cycle [$CYCLE]"
if [ "$((k40 + f40))" -lt 60 ]; then log "the L40 probe did not decide 60 worlds before its end; the rule's case (a) needs >= 6 of 60, so case (b)"; fi

HELD=no; i=0; last_end=$(epoch "$LAST")
holds q3probe && HELD=yes
while :; do
  now=$(date -u +%s); [ "$now" -ge "$((last_end - 60))" ] && break
  for kind in $CYCLE; do
    now=$(date -u +%s); [ "$now" -ge "$((last_end - 60))" ] && break 2
    end=$((now + 1800)); [ "$end" -gt "$last_end" ] && end=$last_end
    i=$((i + 1))
    if [ "$HELD" = yes ]; then
      if [ "$CASE" = b ]; then log "both floors hold in both arms (pre-audit): Q3 stops; case (b): the writing ends, server released"; break 2; fi
      kind=L40
    fi
    if [ "$kind" = L40 ]; then
      block "b${i}_l40" Q "$S/q_l40/prompts_Q.jsonl" "$(iso $end)"
    else
      block "b${i}_q3" Q3 "$S/train/prompts_Q3.jsonl" "$(iso $end)"
      holds "b${i}_q3" && { [ "$HELD" = no ] && log "both floors hold in both arms (pre-audit) after b${i}_q3"; HELD=yes; }
    fi
  done
done
log "the night ends; last block end $LAST"
