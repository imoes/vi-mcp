#!/bin/bash
# CT S2 calibration pilot on the RTX 3070 (PREREG_CT_S2 draft, section "Calibration pilot"; user decision "Ja, trainierter Pilot").
# UNSCORED. Run once, detached, from the job directory (code + data/{mid,hard,easy}, code.sha256, data/DATA_S2PILOT.sha256).
# 1. waits: not before START (coordinator's slot, Sat 28.11 11:00 UTC), no claude-* or z13-2-* container, the vision llama-server answering
#    (if it is up); gives up at 18:00 UTC;
# 2. checks code and data hashes; stops the llama-server (restart + probe in the EXIT trap);
# 3. GPU smoke (unscored): audit of every setting; each arm D, Diter, G, GR trains 3 steps on "mid" and evaluates 8 pilot items;
# 4. calibration: arm G, seed 90, 1 epoch on <setting>, eval of the 300 pilotD5 items (first try only, --no-repair);
#    p = first-try semantic share. "mid" first; p in [0.40, 0.70] -> S* = mid; p > 0.70 -> "hard" next; p < 0.40 -> "easy" next;
#    S* = the setting whose p is closest to 0.55 among those run. A run starts only if it ends (worst case EST s) before 21:00 UTC.
# Log: runs/pilot.log (UTC); result: runs/pilot_result.json.
B=$(cd "$(dirname "$0")" && pwd); LOG=$B/runs/pilot.log; mkdir -p "$B/runs"; cd "$B" || exit 1
say() { echo "$(date -u +%FT%T) $*" >> "$LOG"; }
# START_AT: earlier start offered by the coordinator (28.11 09:13 UTC: Z13-2 ended early, 3070 free); all other interlocks unchanged.
START=$(date -u -d "${START_AT:-2026-11-28T11:00:00Z}" +%s); GIVEUP=$(date -u -d "2026-11-28T18:00:00Z" +%s)
SLOT_END=$(date -u -d "2026-11-28T21:00:00Z" +%s); EST=9000
say "waiting: not before 11:00 UTC 28.11, no claude-* or z13-2-* container, llama-server answering (if up); give up 18:00 UTC"
probe() { curl -s -m 60 http://127.0.0.1:8000/v1/chat/completions -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"Reply with the single word OK."}],"chat_template_kwargs":{"enable_thinking":false}}'; }
while :; do
  now=$(date -u +%s); [ "$now" -ge "$GIVEUP" ] && { say "GAVE UP: conditions not met by 18:00 UTC"; exit 1; }
  if [ "$now" -ge "$START" ]; then
    busy=$(docker ps --format '{{.Names}}' | grep -E '^(claude-|z13-2-)' | tr '\n' ' ')
    up=$(docker ps --format '{{.Names}}' | grep -x llama-server); ok=1
    [ -n "$up" ] && { probe | grep -q '"content"' || ok=0; }
    [ -z "$busy" ] && [ "$ok" = 1 ] && break
  fi
  sleep 60
done
sha256sum -c --quiet code.sha256 >> "$LOG" 2>&1 || { say "HASH-MISMATCH code"; exit 1; }
(cd data && sha256sum -c --quiet DATA_S2PILOT.sha256) >> "$LOG" 2>&1 || { say "HASH-MISMATCH data"; exit 1; }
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
for st in mid hard easy; do
  $R python s2.py audit --data data/$st >> runs/audit.out 2>&1; say "audit $st exit=$? $(tr -d '\n ' < data/$st/audit.json | cut -c1-300)"
done
for arm in D Diter G GR; do  # GPU smoke, unscored
  $R sh -c "python s2.py train --arm $arm --seed 90 --data data/mid --out runs/smoke_$arm --max-steps 3 && python s2.py eval --arm $arm --adapter runs/smoke_$arm/adapter --data data/mid --out runs/smoke_$arm/eval.json --files pilotD5 --limit 8" >> runs/smoke_$arm.out 2>&1
  say "smoke $arm exit=$? $(tail -1 runs/smoke_$arm/train.log 2>/dev/null) $(grep -E "^$arm pilotD5" runs/smoke_$arm.out | tail -1)"
done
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
run_setting mid || { say "pilot mid failed; stop"; exit 1; }
p=$(pshare mid); nxt=$(python3 -c "p=$p;print('' if 0.40<=p<=0.70 else ('hard' if p>0.70 else 'easy'))")
[ -n "$nxt" ] && run_setting "$nxt"
python3 - <<'EOF' >> "$LOG"
import json, os
ps = {}
for st in ("mid", "hard", "easy"):
    f = f"runs/pilot_{st}/eval.json"
    if os.path.exists(f):
        s = json.load(open(f))["sets"]["pilotD5"]; ps[st] = s["solved"].get("none", 0) / s["n"]
best = min(ps, key=lambda k: abs(ps[k] - 0.55))
res = {"p": ps, "S_star": best, "in_range": 0.40 <= ps[best] <= 0.70}
json.dump(res, open("runs/pilot_result.json", "w"))
print("PILOT RESULT", json.dumps(res))
EOF
say "pilot done"
