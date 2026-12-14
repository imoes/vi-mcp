#!/bin/bash
# qread3 stage 5 (PREREG_qread3_stage5): the exact test command. Run from research/philosophy/ (the directory above qread3s5/).
# DATA: the data directory (default $HOME/Dev/data); VENV_SITE: the vi-mcp venv's site-packages (clingo); DRY_DIR: the dry draw
# (make_worlds_s5.py train output; default $DATA/qread3s5/dry2). Every input is checked against its pin by the programs themselves.
set -u
DATA=${DATA:-$HOME/Dev/data}
VENV_SITE=${VENV_SITE:-$HOME/Dev/code/vi-mcp/.venv/lib/python3.12/site-packages}
DRY_DIR=${DRY_DIR:-$DATA/qread3s5/dry2}
exec systemd-run --user --scope -q -p MemoryMax=8G -p MemorySwapMax=0 env OMP_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$VENV_SITE" \
  /usr/bin/python3.12 -B qread3s5/test_s5.py \
  "$DATA/kit41/c7_score/in/kollektiv120.py" \
  "$DATA/kit41/items/eval_c8_V.jsonl" \
  "$DATA/kit41/items/eval_c8_T.jsonl" \
  "$DATA/kit41/items/eval_c8_M.jsonl" \
  "$DATA/kit42/task/kit42/eval_kit42_N.jsonl" \
  "$DATA/qread3/in/i5_P.jsonl" \
  "$DATA/qread3s2/texts" \
  "$DATA/qread3s2/audit_batches/audit.jsonl" \
  "$DATA/qread3s3/texts" \
  "$DATA/qread3s4/texts" \
  "$DATA/qread3/calls_qread3.jsonl" \
  "$DATA/kit42/build2" \
  "$DRY_DIR"
