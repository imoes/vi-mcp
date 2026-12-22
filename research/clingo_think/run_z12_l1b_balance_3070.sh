#!/bin/bash
# Z12 lever 1b balance check: the frozen S2 eval (s2.py eval) of CT-S2's GR adapters, seeds 0-2, on data/testD7F4. Nothing is trained.
# usage: run_z12_l1b_balance_3070.sh DEADLINE_UTC   (in the ct-z12-l1 job directory; output runs_s2f4/GR_s<S>.json)
# Refuses on a hash mismatch, a running claude-* container or a running llama-server; starts and stops no vision server.
# No counts are printed: the outputs go unread to the coordinator. Log: runs_s2f4/queue.log (UTC).
B=$(cd "$(dirname "$0")" && pwd); O=$B/runs_s2f4; LOG=$O/queue.log; mkdir -p "$O"; NAME=claude-ct-z12-l1
DL=$(date -u -d "$1" +%s) || exit 2
S2=<data root>/ct-s2-main/runs
SHA=(542e764e2ce8d0c0ce46f96312cadb399c455951d819cd9ad8118c5c408ea783 a476b5f52631e0825525f9ffcb730b65926df0ad3aa53d18a8d3910221ad46ea d8d19b37eaf9166df24b79a56ee1612f57e9f58d620395f3d346eed4d5dfe520)
say() { echo "$(date -u +%FT%T) $*" >> "$LOG"; }
cd "$B" && sha256sum -c --quiet code.sha256 >> "$LOG" 2>&1 || { say "HASH-MISMATCH code.sha256"; exit 1; }
(cd data && sha256sum -c --quiet DATA_Z12_L1.sha256) >> "$LOG" 2>&1 || { say "HASH-MISMATCH data"; exit 1; }
docker ps --format '{{.Names}}' | grep -qE '^claude-|^llama-server$' && { say "refuse: a claude-* container or llama-server runs"; exit 1; }
WATCHDOG_LOG=watchdog_z12_l1b.log "$B/watchdog_ct_s2_3070.sh" "$(date -u -d @$DL +%FT%TZ)" "$(date -u -d @$((DL + 60)) +%FT%TZ)" "$NAME" &
WD=$!; trap 'kill $WD 2>/dev/null' EXIT
say "queue start, deadline $(date -u -d @$DL +%FT%T) (watchdog pid $WD)"
R="docker run --rm --name $NAME --gpus all --shm-size 2g -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -v $B:/w -v $S2:/s2:ro -v <data root>/claude-ft-bench/hf:/root/.cache/huggingface -w /w claude-ft-bench:cuda-gcc"
for s in 0 1 2; do
  [ "$(date -u +%s)" -lt "$DL" ] || { say "deadline reached; GR:$s not started"; break; }
  o=runs_s2f4/GR_s$s.json
  [ -f "$o" ] && { say "skip GR:$s: $o exists"; continue; }
  say "start GR:$s"
  $R sh -c "echo '${SHA[$s]}  /s2/GR_s$s/adapter/adapter_model.safetensors' | sha256sum -c --quiet && python s2.py eval --arm GR --adapter /s2/GR_s$s/adapter --data data --files testD7F4 --out $o.part && mv $o.part $o" >> "$O/GR_s$s.out" 2>&1
  rc=$?; say "end GR:$s exit=$rc"
  [ $rc -eq 0 ] && sha256sum "$o" >> "$O/SHA256SUMS"
done
say "queue end"
