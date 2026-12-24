#!/bin/bash
# Attempt 2 (PREREG_Z13_SMALL_2 §4): X1 seeds one after another into runs/a2x with the W3′ extra rows; stops at the first unclean run.
# The only extra arguments allowed are the two attempt-2 files below, checked by sha before every seed.
set -u
SEQLOG=<data root>/z13small-x/runs/logs/seq_a2.log
D=<data root>/z13small-x/data/a2
for SEED in "$@"; do
  (cd $D && sha256sum -c --quiet SHA256SUMS) || { echo "$(date -u +%FT%TZ) refused: a2 data sha" >> $SEQLOG; exit 3; }
  <data root>/z13small-x/x_run_a2.sh X1 <data root>/z13small-x/runs/a2x "$SEED" --extra-rows $D/w3_train_rows.jsonl --extra-gazetteer $D/w3_gazetteer.json; RC=$?
  M=<data root>/z13small-x/runs/a2x/X1_seed${SEED}/train_meta.json
  STOP=$(python3 -c "import json;print(json.load(open('$M')).get('stop'))" 2>/dev/null || echo no_meta)
  echo "$(date -u +%FT%TZ) X1 seed $SEED rc $RC stop $STOP (a2, extra rows)" >> $SEQLOG
  if [ "$RC" != 0 ] || [ "$STOP" != None ]; then echo "$(date -u +%FT%TZ) a2 sequence stopped" >> $SEQLOG; exit 1; fi
done
echo "$(date -u +%FT%TZ) a2 X1 sequence done" >> $SEQLOG
