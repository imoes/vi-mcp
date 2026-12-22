#!/bin/bash
# Waiter for the scored CT-S2 runs on the RTX 3070 (coordinator's booking 28.11.2026: Sunday 29.11 06:00–21:00 UTC). It only
# decides WHEN the frozen runner run_ct_s2_3070.sh starts; it is not part of the frozen code (CODE_S2.sha256), and it changes
# no job, estimate or rule of the runner.
# usage: wait_ct_s2_3070.sh START_AT GIVE_UP_AT DONE_MARKER STOPPED_MARKER -- RUNNER_ARGS...
#   e.g. wait_ct_s2_3070.sh 2026-11-29T06:00:00Z 2026-11-29T18:30:00Z ~/z13-2/TEST_SMALL_DONE ~/z13-2/TEST_SMALL_STOPPED -- \
#        21:00 "G=9000,D=9000,Diter=14400,GR=12600" G:0 D:0 Diter:0 GR:0
#   Markers of the Z13-2 small arms (their owner, 28.11.2026): exactly one exists after their run, neither before or during it.
#   DONE = successful end, so we start. STOPPED = an end without complete results: we do NOT start, log an ALERT once and keep
#   waiting. Their rerun, if the coordinator books one (e.g. Sunday 06:00), removes both markers at its start and writes DONE at
#   its end; only DONE without STOPPED starts us.
# Starts the runner (START_BY=21:00 UTC of START_AT's day) once ALL hold:
#   1. now >= START_AT;
#   2. DONE_MARKER exists (the Z13-2 small arms are done; "no container running" is not enough, coordinator 28.11), and
#      STOPPED_MARKER does not;
#   3. no running claude-* or z13-2-* container;
#   4. nvidia-smi shows no compute process other than the llama-server container's (any job of any name; an unreadable nvidia-smi
#      counts as busy); otherwise one ALERT line, and wait;
#   5. the vision llama-server answers, if it is up.
# Gives up at GIVE_UP_AT (logged). Log: runs/${WAITER_LOG:-waiter.log} (UTC).
B=$(cd "$(dirname "$0")" && pwd); LOG=$B/runs/${WAITER_LOG:-waiter.log}; mkdir -p "$B/runs"; cd "$B" || exit 1
say() { echo "$(date -u +%FT%T) $*" >> "$LOG"; }
START=$(date -u -d "$1" +%s); GIVEUP=$(date -u -d "$2" +%s); MARK=$3; STOPMARK=$4; shift 4; [ "$1" = "--" ] && shift
SB=$(date -u -d "$(date -u -d @"$START" +%F)T21:00:00Z" +%FT%TZ)
probe() { curl -s -m 60 http://127.0.0.1:8000/v1/chat/completions -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"Reply with the single word OK."}],"chat_template_kwargs":{"enable_thinking":false}}'; }
say "armed: start >= $(date -u -d @"$START" +%FT%T), marker $MARK (no start while $STOPMARK exists), no claude-*/z13-2-* container, GPU idle except llama-server, llama-server answering; give up $(date -u -d @"$GIVEUP" +%FT%T); then START_BY=$SB run_ct_s2_3070.sh $*"
last=""
while :; do
  now=$(date -u +%s)
  [ "$now" -ge "$GIVEUP" ] && { say "GAVE UP: conditions not met by $(date -u -d @"$GIVEUP" +%T) (last: $last)"; exit 1; }
  why=""
  [ "$now" -lt "$START" ] && why="before start"
  if [ -e "$STOPMARK" ]; then
    [ "$last" != "stopped marker" ] && say "ALERT: $STOPMARK exists ($(head -c 300 "$STOPMARK")): the Z13-2 small arms ended incomplete; NOT starting; waiting for their DONE (the coordinator decides)"
    last="stopped marker"; sleep 60; continue
  fi
  [ -z "$why" ] && [ ! -e "$MARK" ] && why="no done marker"
  if [ -z "$why" ]; then
    busy=$(docker ps --format '{{.Names}}' | grep -E '^(claude-|z13-2-)' | tr '\n' ' ')
    [ -n "$busy" ] && why="busy: $busy"
  fi
  if [ -z "$why" ]; then  # the GPU itself: no compute process other than the vision llama-server (coordinator 28.11)
    lp=" $(docker top llama-server -eo pid 2>/dev/null | tail -n +2 | tr -s ' \n' ' ') "
    apps=$(nvidia-smi --query-compute-apps=pid,process_name,used_memory --format=csv,noheader 2>/dev/null) || apps="nvidia-smi failed, 0, 0"
    other=$(echo "$apps" | awk -F', ' -v L="$lp" 'NF && index(L, " " $1 " ") == 0' | tr '\n' ';')
    if [ -n "$other" ]; then
      [ "$last" != "gpu held: $other" ] && say "ALERT: GPU held by a process other than llama-server: $other; NOT starting, waiting"
      last="gpu held: $other"; sleep 60; continue
    fi
  fi
  if [ -z "$why" ] && docker ps --format '{{.Names}}' | grep -qx llama-server; then
    probe | grep -q '"content"' || why="llama-server probe failed"
  fi
  [ -z "$why" ] && break
  [ "$why" != "$last" ] && { say "waiting: $why"; last=$why; }
  sleep 60
done
say "conditions met; START runner"
START_BY=$SB "$B/run_ct_s2_3070.sh" "$@"
say "runner exit=$? (see runs/queue.log)"
