#!/bin/bash
# CT S2 calibration pilot, part 2 on the RTX 3070 (PREREG_CT_S2 amendment draft "calibration part 2", diary 16caa4c; user decision
# "C2 zuerst (Empfohlen)", 28.11.2026). UNSCORED. Run once, detached, from its own job directory (code + data/{c2,c3,c1},
# code.sha256, data/DATA_S2PILOT2.sha256). Part 1 (mid p 0.9833, hard p 0.97) stays in its own directory, unchanged.
# 1. waits: no claude-* or z13-2-* container, the vision llama-server answering (if it is up); gives up after 30 min;
# 2. checks code and data hashes; stops the llama-server (restart + probe in the EXIT trap);
# 3. audit of c2, c3, c1 (token budgets); G smoke on c2 (3 steps, 8 items);
# 4. calibration: arm G, seed 90, 1 epoch on c2; p = first-try semantic share on 300 pilotD5 items (held-out family "arrow");
#    p in [0.40, 0.70] -> done; p > 0.70 -> c3 next; p < 0.40 -> c1 next (at most 2 runs). S* = the setting whose p is closest
#    to 0.55 among ALL pilot runs (mid, hard and the runs here). A run starts only if it ends (worst case EST s) before 21:00 UTC.
# Log: runs/pilot2.log (UTC); result: runs/pilot2_result.json.
B=$(cd "$(dirname "$0")" && pwd); LOG=$B/runs/pilot2.log; mkdir -p "$B/runs"; cd "$B" || exit 1
say() { echo "$(date -u +%FT%T) $*" >> "$LOG"; }
GIVEUP=$(( $(date -u +%s) + 1800 ))
SLOT_END=$(date -u -d "2026-11-28T21:00:00Z" +%s); EST=9000
say "waiting: no claude-* or z13-2-* container, llama-server answering (if up); give up after 30 min"
probe() { curl -s -m 60 http://127.0.0.1:8000/v1/chat/completions -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"Reply with the single word OK."}],"chat_template_kwargs":{"enable_thinking":false}}'; }
while :; do
  now=$(date -u +%s); [ "$now" -ge "$GIVEUP" ] && { say "GAVE UP: conditions not met within 30 min"; exit 1; }
  busy=$(docker ps --format '{{.Names}}' | grep -E '^(claude-|z13-2-)' | tr '\n' ' ')
  up=$(docker ps --format '{{.Names}}' | grep -x llama-server); ok=1
  [ -n "$up" ] && { probe | grep -q '"content"' || ok=0; }
  [ -z "$busy" ] && [ "$ok" = 1 ] && break
  sleep 60
done
sha256sum -c --quiet code.sha256 >> "$LOG" 2>&1 || { say "HASH-MISMATCH code"; exit 1; }
(cd data && sha256sum -c --quiet DATA_S2PILOT2.sha256) >> "$LOG" 2>&1 || { say "HASH-MISMATCH data"; exit 1; }
WAS=0; docker ps --format '{{.Names}}' | grep -qx llama-server && WAS=1
restart() {
  [ "$WAS" = 1 ] || { say "llama-server was not running before; left as is"; return; }
  docker start llama-server >/dev/null; say "llama-server started"
  for i in $(seq 1 60); do r=$(probe); if echo "$r" | grep -q '"content"'; then say "llama-server probe OK"; return; fi; sleep 10; done
  say "llama-server probe FAILED after 10 min"
}
trap restart EXIT
[ "$WAS" = 1 ] && { docker stop llama-server >/dev/null; say "llama-server stopped"; }
R="docker run --rm --name claude-ct-s2 --gpus all --shm-size 2g -e HF_HUB_OFFLINE=1 -e PYTHONUNBUFFERED=1 -e PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True -v $B:/w -v <data root>/claude-ft-bench/hf:/root/.cache/huggingface -w /w claude-ft-bench:cuda-gcc"
say "start (code and data hashes OK)"
for st in c2 c3 c1; do
  $R python s2.py audit --data data/$st >> runs/audit.out 2>&1; say "audit $st exit=$? $(tr -d '\n ' < data/$st/audit.json | cut -c1-300)"
done
$R sh -c "python s2.py train --arm G --seed 90 --data data/c2 --out runs/smoke_G --max-steps 3 && python s2.py eval --arm G --adapter runs/smoke_G/adapter --data data/c2 --out runs/smoke_G/eval.json --files pilotD5 --limit 8" >> runs/smoke_G.out 2>&1  # GPU smoke, unscored
say "smoke G c2 exit=$? $(tail -1 runs/smoke_G/train.log 2>/dev/null) $(grep -E "^G pilotD5" runs/smoke_G.out | tail -1)"
pshare() { python3 -c "import json;r=json.load(open('runs/pilot_$1/eval.json'));s=r['sets']['pilotD5'];print(round(s['solved'].get('none',0)/s['n'],4))"; }
run_setting() {
  st=$1; now=$(date -u +%s)
  [ $((now + EST)) -gt "$SLOT_END" ] && { say "skip pilot $st: worst case ${EST}s does not end before 21:00 UTC"; return 1; }
  say "start pilot G $st (seed 90)"
  $R sh -c "python s2.py train --arm G --seed 90 --data data/$st --out runs/pilot_$st && python s2.py eval --arm G --adapter runs/pilot_$st/adapter --data data/$st --out runs/pilot_$st/eval.json --files pilotD5 --no-repair" >> runs/pilot_$st.out 2>&1
  rc=$?; say "end pilot G $st exit=$rc"
  [ $rc -eq 0 ] || return 1
  say "pilot $st first-try semantic share p=$(pshare $st)"
}
run_setting c2 || { say "pilot c2 failed; stop"; exit 1; }
p=$(pshare c2); nxt=$(python3 -c "p=$p;print('' if 0.40<=p<=0.70 else ('c3' if p>0.70 else 'c1'))")
[ -n "$nxt" ] && run_setting "$nxt"
python3 - <<'PYEOF' >> "$LOG"
import json, os
ps = {"mid": 295 / 300, "hard": 291 / 300}  # part 1 (runs/pilot_result.json of the part-1 directory; recounted by the coordinator)
for st in ("c2", "c3", "c1"):
    f = f"runs/pilot_{st}/eval.json"
    if os.path.exists(f):
        s = json.load(open(f))["sets"]["pilotD5"]; ps[st] = s["solved"].get("none", 0) / s["n"]
best = min(ps, key=lambda k: abs(ps[k] - 0.55))
res = {"p": ps, "S_star": best, "in_range": 0.40 <= ps[best] <= 0.70}
json.dump(res, open("runs/pilot2_result.json", "w"))
print("PILOT2 RESULT", json.dumps(res))
PYEOF
say "pilot2 done"
