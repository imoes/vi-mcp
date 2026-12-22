#!/bin/bash
# PREREG_CT_Z12_L1B §4: the test author (Gemma) as a llama.cpp server on 127.0.0.1:8099, container claude-ct-author. usage: … start | stop
# Pinned: the model file's sha256, the image digest and these arguments. --fit (the server's default) places the layers on the card and in RAM.
M=<data root>/dockerapps/llama.cpp/models; F=gemma-4-26B-A4B-it-UD-Q4_K_M.gguf; NAME=claude-ct-author
IMG=ghcr.io/ggml-org/llama.cpp@sha256:c6fd6053d3b6a1a54849ab5468971cf3ae03fbf3d72fdfb25a1f862e320cace3
SHA=b8707e57f676d8dd1b80f623b45200cc92e6966b0e95275e606f412095a49fde
case $1 in
  start)
    docker ps --format '{{.Names}}' | grep -qE '^claude-|^llama-server$' && { echo "refuse: a claude-* container or llama-server runs"; exit 1; }
    echo "$SHA  $M/$F" | sha256sum -c --quiet || exit 1
    docker run -d --rm --name $NAME --gpus all -p 127.0.0.1:8099:8080 -v $M:/models:ro $IMG \
      -m /models/$F --host 0.0.0.0 --port 8080 --ctx-size 16384 -np 1 --jinja --alias gemma-4-26b-a4b;;
  stop) docker logs $NAME > "$(dirname "$0")/author_server.log" 2>&1; docker stop -t 30 $NAME;;
  *) exit 2;;
esac
