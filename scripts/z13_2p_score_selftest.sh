#!/bin/sh
# Self-test of scripts/z13_2p_score.py on a KNOWN result before it touches Z13-2P data (coordinator request 29.11.2026).
# Input: the pseudonymised Z13-2 rows of the examiner artifact (RESULTS/z13_2/; no internal names). The test feeds Z13-2's arms into
# the Z13-2P scorer's slots, so the recomputed 27B H1 must equal Z13-2's difference, with the Z13-2P seed.
# usage: PY=python3 sh scripts/z13_2p_score_selftest.sh ARTIFACT_RESULTS_DIR OUT.json   (cwd: repository root)
set -eu
export PYTHONDONTWRITEBYTECODE=1
PY=${PY:-python3}; X=$1/z13_2; O=$2
$PY scripts/z13_2p_score.py --items $X/test_items.jsonl --p1 $X/test_items.jsonl --p2 $X/test_items.jsonl \
  --s-t $X/test_s.jsonl --s-p1 $X/test_s_unres.jsonl --s-p2 $X/test_s.jsonl \
  --rf-t $X/test_rf.jsonl --rf-p1 $X/test_rk.jsonl --rf-p2 $X/test_rf.jsonl \
  --ss-t $X/test_s_small.jsonl --ss-p1 $X/test_s_small.jsonl --ss-p2 $X/test_s_small.jsonl \
  --rfs-t $X/test_rf_small.jsonl --rfs-p1 $X/test_rf_small.jsonl --rfs-p2 $X/test_rf_small.jsonl \
  --s-27b $X/test_s.jsonl --rf-27b $X/test_rf.jsonl --out "$O"
# Expected (29.11.2026): the 27B H1 recomputed = +26.12 points, CI [20.23, 32.17] with seed "z13-2p-2026"
# (Z13-2's frozen scorer gives the same +26.12 with CI [20.21, 32.26] under its own seed "z13-2-2026").
# The whole output file is deterministic: sha256 ff6a1bfbec1a4588e11217b96cb3e2c73771726c9952ae5b4161aca4966a442d (29.11.2026,
# on the artifact rows; the same content as on the internal rows, compared as canonical JSON).
$PY -c "
import json, sys
o = json.load(open(sys.argv[1]))
h = o['T2']['z13_2_27b_H1_recomputed']
ok = h['diff_points'] == 26.12 and h['ci95_points'] == [20.23, 32.17] and h['n'] == 490
print('selftest', 'PASS' if ok else 'FAIL', h['diff_points'], h['ci95_points'])
sys.exit(0 if ok else 1)
" "$O"
