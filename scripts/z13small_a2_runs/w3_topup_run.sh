#!/bin/bash
# Z13 small attempt 2, step 2 top-up (W3′ Gemma, E1), coordinator's slot 11:50:00–13:50:00Z. Writes everything into this directory.
set -u
cd "$(dirname "$0")"
log(){ echo "$(date -u +%FT%TZ) $*" >> run.log; }
cleanup(){ docker logs z13a2-w3t > server.log 2>&1; docker stop z13a2-w3t >/dev/null 2>&1; docker rm z13a2-w3t >/dev/null 2>&1
  log "container stopped and removed; docker ps -a | grep z13a2: [$(docker ps -a | grep z13a2)]"
  echo "$(date -u +%FT%TZ) container z13a2-w3t removed; reason: the W3′ top-up run (DEVIATIONS_Z13_SMALL_2 E1)" >> TOMBSTONE.txt; }
log "start"
sha256sum -c --quiet brief.sha256 || { log "STOP brief sha"; exit 2; }
apps=$(nvidia-smi --query-compute-apps=pid,process_name --format=csv,noheader); free_gb=$(df -BG --output=avail <data root> | tail -1 | tr -dc 0-9)
{ echo "== nvidia-smi"; nvidia-smi; echo "== compute apps: [$apps]"; echo "== free -g"; free -g; echo "== <data root> avail ${free_gb}G"; } > pre.txt
[ -n "$apps" ] && { log "STOP foreign compute app: $apps"; exit 2; }
[ "$free_gb" -lt 20 ] && { log "STOP disk ${free_gb}G"; exit 2; }
docker run -d --name z13a2-w3t --gpus all -p 127.0.0.1:8099:8000 -v <data root>/dockerapps/llama.cpp/models:/models:ro \
  ghcr.io/ggml-org/llama.cpp:server-cuda-b12973 -m /models/gemma-4-26B-A4B-it-UD-Q4_K_M.gguf --host 0.0.0.0 --port 8000 \
  --ctx-size 65536 --n-gpu-layers 99 --cpu-moe --threads 12 --parallel 1 --flash-attn on --jinja \
  --cache-type-k q8_0 --cache-type-v q8_0 > container.id 2>> run.log || { log "STOP docker run failed"; exit 2; }
log "container $(cat container.id)"
ok=""; for i in $(seq 1 120); do
  h=$(curl -s -m 3 http://127.0.0.1:8099/health); case "$h" in *'"ok"'*) ok=1; break;; esac
  docker ps --format '{{.Names}}' | grep -q z13a2-w3t || break; sleep 5; done
if [ -z "$ok" ]; then log "STOP health not ok within 10 min"; cleanup; exit 5; fi
curl -s -m 10 http://127.0.0.1:8099/props > props.json; log "health ok; props $(python3 -c 'import json; d=json.load(open("props.json")); print(d.get("model_path"), d.get("build_info"))')"
nvidia-smi >> pre.txt
python3 -I request.py > request_result.json 2>> run.log; rc=$?
log "request rc=$rc $(cat request_result.json)"
grep -iE "out of memory|CUDA error|failed to allocate" server.log >/dev/null 2>&1 && log "WARN OOM/CUDA pattern"
cleanup
if [ $rc -eq 0 ]; then sha256sum brief.txt request.json resp.json out.txt props.json > SHA256SUMS; fi
grep -ciE "out of memory|CUDA error" server.log | xargs -I{} sh -c 'echo "$(date -u +%FT%TZ) server.log OOM/CUDA lines: {}" >> run.log'
log "end rc=$rc"
touch DONE
