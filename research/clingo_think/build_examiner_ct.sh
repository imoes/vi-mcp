#!/bin/bash
# Build the CT part of the examiner artifact (SPEC: <artifact>/SPEC.md, gate <artifact>/check_clean.sh). Local only, never pushed.
# usage: build_examiner_ct.sh OUT_DIR KITS_CLONE CT_DATA_DIR
#   OUT_DIR      e.g. <artifact>/p3_division/ct (must not exist)
#   KITS_CLONE   a clone of the exchange repository (CT kits and results; synthetic data only)
#   CT_DATA_DIR  the analysis host's CT data directory (items_s0a.jsonl, s0a_shard*.jsonl, s1a/, s1b/, s1b_results/all, s2main/c2)
# Copies are byte-identical except the runner shell scripts, whose endpoints and host paths become environment variables
# (listed with original and new sha256 in SANITISED.md).
set -euo pipefail
OUT=$1; K=$2; D=$3
HERE=$(cd "$(dirname "$0")" && pwd); REPO=$(cd "$HERE/../.." && pwd)
[ -e "$OUT" ] && { echo "exists: $OUT"; exit 2; }
mkdir -p "$OUT"/{PLANS,CODE/research/clingo_think,CODE/research/symbolic_regression/z3,CODE/kits,RESULTS,DATA}

# ---- PLANS: every pre-registration + sha file, plan, proposal, task files, research diary
cp "$HERE"/PREREG_CT_*.md "$HERE"/PREREG_CT_*.sha256 "$HERE"/PROPOSAL_CT_S2.md "$HERE"/DIARY.md "$OUT/PLANS/"
sed -e 's/session-af/the CT session/' -e 's/session-40 setup/a peer session'"'"'s setup/' "$HERE/PLAN_CT.md" > "$OUT/PLANS/PLAN_CT.md"
for t in TASK-CT-S1A TASK-CT-S1B TASK-CT-S2A-CAL TASK-CT-S2A-CAL2 TASK-CT-S2A-DIAG; do cp "$K/$t.md" "$OUT/PLANS/"; done
cp "$REPO/docs/DISPUTATION_P3.md" "$OUT/PLANS/"

# ---- CODE: the CT directory's code and sha files, the three z3 modules it imports, and every stage kit's frozen code copy
for f in "$HERE"/*.py "$HERE"/*.sh "$HERE"/*.sha256; do
  b=$(basename "$f"); case $b in PREREG_*|build_examiner_ct.sh) continue;; esac; cp "$f" "$OUT/CODE/research/clingo_think/"
done
for m in gen_traces_synth.py gpt.py z3q.py; do cp "$REPO/research/symbolic_regression/z3/$m" "$OUT/CODE/research/symbolic_regression/z3/"; done
for k in ct-s1a ct-s1b ct-s2a-cal ct-s2a-cal2 ct-s2a-diag; do
  mkdir -p "$OUT/CODE/kits/$k"; find "$K/$k" -maxdepth 1 -type f -exec cp {} "$OUT/CODE/kits/$k/" \;
done
# sanitise endpoints and host paths in shell scripts (frozen runner included; recorded in SANITISED.md)
{
  echo "# Sanitised files (endpoints and host paths replaced by environment variables)"
  echo
  echo "| file | original sha256 | artifact sha256 |"
  echo "|---|---|---|"
} > "$OUT/SANITISED.md"
for f in $(grep -rlE 'http://127\.0\.0\.1:8000|<data root>/claude-ft-bench/hf|/home/[a-z]+/Dev/data/ct/watch|~/z13-2/' "$OUT/CODE" || true); do
  o=$(sha256sum "$f" | cut -d' ' -f1)
  sed -i -E -e 's#http://127\.0\.0\.1:8000#${VISION_LLM_URL}#g' -e 's#<data root>/claude-ft-bench/hf#${HF_CACHE_DIR}#g' \
         -e 's#/home/[a-z]+/Dev/data/ct/watch#${CT_WATCH_DIR}#g' -e 's#~/z13-2/#${OTHER_QUEUE_MARKER_DIR}/#g' "$f"
  echo "| ${f#$OUT/} | $o | $(sha256sum "$f" | cut -d' ' -f1) |" >> "$OUT/SANITISED.md"
done
cat >> "$OUT/SANITISED.md" <<'EOF'

Placeholders:

| variable | meaning | needed to reproduce the paper's numbers? |
|---|---|---|
| `VISION_LLM_URL` | the GPU host's own vision llama-server, stopped before and probed after a CT queue | no; only the GPU runners use it |
| `HF_CACHE_DIR` | Hugging Face cache mounted into the training container (Qwen3-0.6B weights) | only for rerunning S1B/S2 training |
| `CT_WATCH_DIR` | local working clone of the exchange repository (stop_before_F.sh) | no |
| `OTHER_QUEUE_MARKER_DIR` | marker files of another project's GPU queue the CT waiter waits for | no |

Because the frozen runner run_ct_s2_3070.sh is sanitised, `sha256sum -c CODE_S2.sha256` reports it as changed; every other
frozen file (s2.py, s2_score.py, s2_data.py, s1a_common.py, ct_s0.py, clingo_run_portable.py, z3q.py) is byte-identical.
EOF

# ---- DATA: synthetic problems in full
mkdir -p "$OUT"/DATA/{s0,s1a,s1b,s2,a2cal,a2cal2,a2diag}
cp "$D/items_s0a.jsonl" "$OUT/DATA/s0/"
cp "$D"/s1a/* "$OUT/DATA/s1a/"; cp "$D"/s1b/* "$OUT/DATA/s1b/"; cp "$D"/s2main/c2/* "$OUT/DATA/s2/"; cp "$HERE/DATA_S2.sha256" "$OUT/DATA/s2/"
cp "$K"/ct-s2a-cal/data/* "$OUT/DATA/a2cal/"; cp "$K"/ct-s2a-cal2/data/* "$OUT/DATA/a2cal2/"; cp -r "$K"/ct-s2a-diag/data/. "$OUT/DATA/a2diag/"

# ---- RESULTS: per-item records and run files as produced (logs included; sanitised by the gate check below)
mkdir -p "$OUT"/RESULTS/{s0,s1a,s1b,a2cal,a2cal2,a2diag,a2diag_rescore,checker,reanalysis}
cp "$D"/s0a_shard0.jsonl "$D"/s0a_shard1.jsonl "$HERE/RESULT_CT_S0.txt" "$OUT/RESULTS/s0/"
cp -r "$K"/results/ct-s1a-3060/. "$OUT/RESULTS/s1a/"; cp "$HERE/RESULT_CT_S1A.txt" "$OUT/RESULTS/s1a/"
cp "$D"/s1b_results/all/*.eval.json "$OUT/RESULTS/s1b/"; cp "$D"/s1b_results/3070/SHA256SUMS "$OUT/RESULTS/s1b/SHA256SUMS.3070"
for r in GR_s2 G_s2 D_s2; do cp "$K/results/ct-s1b-3060/$r/SHA256SUMS" "$OUT/RESULTS/s1b/SHA256SUMS.3060.$r"; done
cp "$HERE/RESULT_CT_S1B.txt" "$OUT/RESULTS/s1b/"
cp -r "$K"/results/ct-s2a-cal-3060/. "$OUT/RESULTS/a2cal/"; cp -r "$K"/results/ct-s2a-cal2-3060/. "$OUT/RESULTS/a2cal2/"
cp -r "$K"/results/ct-s2a-diag-3060/. "$OUT/RESULTS/a2diag/"; cp -r "$K"/results/ct-s2a-diag-3060-rescore/. "$OUT/RESULTS/a2diag_rescore/"
cp "$HERE"/results_checker/*.json "$OUT/RESULTS/checker/"; cp "$HERE"/results_p3/*.json "$OUT/RESULTS/reanalysis/"
python3 "$OUT/CODE/research/clingo_think/make_paired_ct.py" "$OUT"
echo "built $OUT"
