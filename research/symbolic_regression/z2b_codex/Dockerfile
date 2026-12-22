# Isolated author/reviewer environment for the blind set blind_z2b (docs/Z2B_CODEX_RUNBOOK.md).
# Contains Codex CLI (pinned), Python 3 and clingo 5.8.x; nothing else of the host. Proxies come only as build args.
FROM node:22-bookworm-slim
ARG CODEX_VERSION=0.169.0
ARG CLINGO_VERSION=5.8.0
RUN apt-get update && apt-get install -y --no-install-recommends python3 python3-venv ca-certificates && rm -rf /var/lib/apt/lists/*
RUN python3 -m venv /opt/py && /opt/py/bin/pip install --no-cache-dir "clingo==${CLINGO_VERSION}"
# Codex runs commands in a login shell, whose /etc/profile resets PATH for non-root users (author attempt 1, 2026-12-11):
# put the venv interpreter into /usr/local/bin, which that PATH lists before /usr/bin
# (a wrapper, not a symlink: a symlinked interpreter outside the venv does not find pyvenv.cfg and loses the venv)
RUN for n in python3 python; do printf '#!/bin/sh\nexec /opt/py/bin/python3 "$@"\n' > /usr/local/bin/$n && chmod 755 /usr/local/bin/$n; done
RUN npm install -g "@openai/codex@${CODEX_VERSION}" && npm cache clean --force
ENV PATH=/opt/py/bin:$PATH HOME=/var/agent
RUN mkdir -p /var/agent /work /sealed /codex && chmod 0777 /var/agent /work /sealed /codex
WORKDIR /work
