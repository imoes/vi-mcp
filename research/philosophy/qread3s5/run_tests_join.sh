#!/bin/bash
# qread3 stage 5, Amendment 3: the exact test command of the joiner. Run from research/philosophy/ (the directory above qread3s5/).
# DATA: the data directory (default $HOME/Dev/data); VENV_SITE: the vi-mcp venv's site-packages (clingo).
# Every input is checked against its pin by the programs themselves; WRITER_DIR is only read (the audit stand-in lives in a scratch copy).
set -u
DATA=${DATA:-$HOME/Dev/data}
VENV_SITE=${VENV_SITE:-$HOME/Dev/code/vi-mcp/.venv/lib/python3.12/site-packages}
exec systemd-run --user --scope -q -p MemoryMax=8G -p MemorySwapMax=0 env OMP_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$VENV_SITE" \
  /usr/bin/python3.12 -B qread3s5/test_join_s5.py \
  "$DATA/kit41/c7_score/in/kollektiv120.py" \
  "$DATA/qread3s2/texts" \
  "$DATA/qread3s2/audit_batches/audit.jsonl" \
  "$DATA/qread3s3/texts" \
  "$DATA/qread3s4/texts" \
  "$DATA/qread3/calls_qread3.jsonl" \
  "$DATA/kit42/build2" \
  "$DATA/qread3s5/train" \
  "$DATA/qread3s5/run_q"
