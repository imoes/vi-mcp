#!/bin/bash
# attempt 2 (PREREG_Z13_SMALL_2), derived from x_run.sh: only the repo path differs. usage: x_run_a2.sh ARM OUTDIR SEED [extra args]; logs go to $(dirname OUTDIR)/logs, an existing log refuses the run
# Logs GPU memory every 1 s and compute apps every 1 s; a compute app other than the training pid kills the run (stop rule).
set -u
ARM=$1; OUT=$2; SEED=$3; shift 3
TAG=$(basename "$OUT")_${ARM}_s${SEED}
LOGDIR=$(dirname "$OUT")/logs; mkdir -p "$LOGDIR"; LOG="$LOGDIR/${TAG}.log"
if [ -e "$LOG" ]; then echo "refused: log exists $LOG" >&2; exit 22; fi
FREE_GB=$(df -BG --output=avail <data root> | tail -1 | tr -dc 0-9)
if [ "$FREE_GB" -lt 20 ]; then echo "stop disk_free_gb $FREE_GB" >> "$LOG"; exit 20; fi
if [ -n "$(nvidia-smi --query-compute-apps=pid --format=csv,noheader)" ]; then echo "stop gpu_busy_before_start" >> "$LOG"; exit 21; fi
nvidia-smi --query-gpu=timestamp,memory.used,utilization.gpu --format=csv -l 1 > "$LOGDIR/${TAG}_smi.csv" 2>&1 &
SMI=$!
cd <data root>/z13small-x/repo-a2-2b936a13
T0=$(date +%s.%N); echo "start $(date -u +%FT%TZ) disk_free_gb $FREE_GB" > "$LOG"
OMP_NUM_THREADS=4 HF_HUB_OFFLINE=1 HF_HOME=<data root>/z13small-x/hf-home Z13SMALL_MODELS=<data root>/z13small-x/models \
  nice -n 10 <data root>/z13small-x/venv/bin/python -I scripts/z13small_dev_train.py train "$ARM" "$OUT" --seed "$SEED" \
  --rows <data root>/z13small-x/data/clean_v8/rows_clean.jsonl --families <data root>/z13small-x/data/teacher/families.json \
  --device cuda "$@" >> "$LOG" 2>&1 &
PY=$!
echo "pid $PY" >> "$LOG"
( while kill -0 $PY 2>/dev/null; do
    A=$(nvidia-smi --query-compute-apps=pid,process_name,used_memory --format=csv,noheader)
    echo "$(date -u +%T) $A" | tr '\n' ' '; echo
    F=$(echo "$A" | cut -d, -f1 | tr -d ' ' | grep -v "^$PY\$" | grep -v '^$')
    if [ -n "$F" ]; then echo "STOP foreign_compute_app $F $(date -u +%FT%TZ)" >> "$LOG"; kill -TERM $PY; break; fi
    sleep 1; done ) > "$LOGDIR/${TAG}_apps.txt" 2>&1 &
APPS=$!
wait $PY; RC=$?
T1=$(date +%s.%N)
kill $SMI 2>/dev/null; wait $APPS 2>/dev/null; wait $SMI 2>/dev/null
echo "end $(date -u +%FT%TZ) rc $RC wall_s $(echo "$T1 - $T0" | bc)" >> "$LOG"
PEAK=$(awk -F', ' 'NR>1 && $2 ~ /MiB/ {gsub(/ MiB/,"",$2); if ($2+0>m) m=$2+0} END {print m}' "$LOGDIR/${TAG}_smi.csv")
echo "smi_peak_mib $PEAK" >> "$LOG"
exit $RC
