#!/bin/bash
# Watchdog for the CT-S2 runs on the RTX 3070 (coordinator's approval 28.11.2026, operational safety guard, NOT part of the frozen
# code CODE_S2.sha256; it changes no job, estimate, rule or measurement).
# Why: run_ct_s2_3070.sh:58 runs every job as `timeout $left docker run … sh -c "…"`, and that timeout does not stop the container
# (measured 28.11.2026 ~19:02Z: timeout 5 + sleep 40 -> 40 s elapsed, rc 124; sh as the container's PID 1 ignores SIGTERM). So the
# runner's stated "hard kill at DEADLINE_UTC" does not work. This watchdog enforces the slot end from outside:
#   at STOP_AT: if container NAME runs, `docker stop -t 30 NAME` (SIGTERM, SIGKILL after 30 s);
#   at KILL_AT: if it still runs, `docker kill NAME`.
# The docker client of the runner then returns, the runner goes on to "queue end", and its `trap restart EXIT` restarts and probes
# the vision llama-server. A job stopped this way leaves no eval.json and decides nothing (the runner reruns it from scratch later).
# usage: watchdog_ct_s2_3070.sh STOP_AT KILL_AT [NAME]   e.g. 2026-11-29T20:55:00Z 2026-11-29T20:56:00Z claude-ct-s2
# Log: runs/${WATCHDOG_LOG:-watchdog.log} (UTC).
B=$(cd "$(dirname "$0")" && pwd); LOG=$B/runs/${WATCHDOG_LOG:-watchdog.log}; mkdir -p "$B/runs"
say() { echo "$(date -u +%FT%T) $*" >> "$LOG"; }
STOP=$(date -u -d "$1" +%s) || exit 2; KILL=$(date -u -d "$2" +%s) || exit 2; NAME=${3:-claude-ct-s2}
[ "$KILL" -gt "$STOP" ] || { say "watchdog: KILL_AT must be after STOP_AT"; exit 2; }
running() { docker ps --format '{{.Names}}' | grep -qx "$NAME"; }
say "watchdog armed (pid $$): container $NAME; docker stop -t 30 at $(date -u -d @"$STOP" +%FT%T), docker kill at $(date -u -d @"$KILL" +%FT%T)"
while [ "$(date -u +%s)" -lt "$STOP" ]; do sleep 5; done
if ! running; then say "watchdog: $NAME not running at STOP_AT; nothing to do"; exit 0; fi
say "watchdog: STOP $NAME (slot end; reason: run_ct_s2_3070.sh's timeout cannot stop the container, measured 28.11.2026)"
docker stop -t 30 "$NAME" >> "$LOG" 2>&1; say "watchdog: docker stop returned $?"
while [ "$(date -u +%s)" -lt "$KILL" ]; do running || break; sleep 2; done
if running; then
  say "watchdog: $NAME still running at KILL_AT; docker kill"; docker kill "$NAME" >> "$LOG" 2>&1; say "watchdog: docker kill returned $?"
fi
running && say "watchdog: $NAME STILL running after kill (ALERT)" || say "watchdog: $NAME is gone; the runner's EXIT trap restores llama-server"
