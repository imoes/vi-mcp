#!/bin/bash
# PREREG_CT_Z12_RLVR (draft) §3 signal check on three candidate pools (user 07.12.2026: "Erst messen"; reward amended to the semantic
# check, user: "Bedeutung prüfen"). Arm V, 20 steps each, seed 90, GR s0 start adapter, as in the smoke test; training prompts only,
# not scored on test items. The item-only verdict is logged next to it (item_monitor), as a comparison only.
#   P0: train_items.jsonl, depths 1-3 (the current pool)     -> out3/P0
#   P1: train_items.jsonl, depth 3 only                      -> out3/P1
#   P2: fresh_D45 (z12_rlvr_fresh.py, depths 4-5, sha 1b41bd95...) -> out3/P2
# Starts after run_rlvr_measure_3070.sh has logged "measure end"; refuses while a claude-* container or llama-server runs (the Z12 A2
# eval has priority: it is started only when no claude-* container runs, and this runner checks again before each pool).
# Hard stop 60 min after the start. Log: out3/signal.log (UTC).
B=$(cd "$(dirname "$0")" && pwd); mkdir -p "$B/out3" "$B/runs"; LOG=$B/out3/signal.log; NAME=claude-rlvr-signal
ADAPTER=<data root>/ct-s2-main/runs/GR_s0/adapter
say() { echo "$(date -u +%FT%T) $*" >> "$LOG"; }
say "waiting for measure end"
until grep -q "measure end" "$B/out2/measure.log" 2>/dev/null; do sleep 30; done
(cd "$B/data" && sha256sum -c --quiet fresh_items.sha256) >> "$LOG" 2>&1 || { say "HASH-MISMATCH fresh_items"; exit 1; }
STOP_AT=$(date -u -d "+60 min" +%FT%TZ); KILL_AT=$(date -u -d "+61 min" +%FT%TZ)
WATCHDOG_LOG=watchdog_signal.log "$B/watchdog_ct_s2_3070.sh" "$STOP_AT" "$KILL_AT" "$NAME" &
WD=$!; trap 'kill $WD 2>/dev/null' EXIT
say "signal start, stop at $STOP_AT (watchdog pid $WD)"
R="docker run --rm --name $NAME --gpus all --shm-size 2g -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -v $B:/k -v $ADAPTER:/adapter:ro -v <data root>/claude-ft-bench/hf:/root/.cache/huggingface -w /k/clingo_think claude-ft-bench:cuda-gcc"
for spec in "P0::" "P1::3" "P2:/k/data/fresh_items.jsonl:"; do
  p=${spec%%:*}; rest=${spec#*:}; items=${rest%%:*}; depths=${rest#*:}
  if docker ps --format '{{.Names}}' | grep -qE '^claude-|^llama-server$'; then say "refuse $p: a claude-* container or llama-server runs"; break; fi
  extra=""; [ -n "$items" ] && extra="$extra --items $items"; [ -n "$depths" ] && extra="$extra --depths $depths"
  say "start $p ($extra)"
  $R python ct_rlvr_train.py --arm V --seed 90 --adapter /adapter --data /k/data --out /k/out3/$p --steps 20 --prompts 200 --smoke $extra \
    >> "$B/out3/$p.out" 2>&1
  say "end $p exit=$?"
done
say "signal end"
