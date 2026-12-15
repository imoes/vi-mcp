#!/bin/bash
# qread3 stage 5, Amendment 3 addendum: the exact test command of control_s5.py. Run from research/philosophy/ (the directory above qread3s5/).
# DATA: the data directory (default $HOME/Dev/data); VENV_SITE: the vi-mcp venv's site-packages (clingo); DRY_DIR: the dry draw.
set -u
DATA=${DATA:-$HOME/Dev/data}
VENV_SITE=${VENV_SITE:-$HOME/Dev/code/vi-mcp/.venv/lib/python3.12/site-packages}
DRY_DIR=${DRY_DIR:-$DATA/qread3s5/dry2}
exec systemd-run --user --scope -q -p MemoryMax=8G -p MemorySwapMax=0 env OMP_NUM_THREADS=4 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$VENV_SITE" \
  /usr/bin/python3.12 -B qread3s5/test_control_s5.py "$DATA/kit41/c7_score/in/kollektiv120.py" "$DATA/qread3/calls_qread3.jsonl" "$DRY_DIR"
