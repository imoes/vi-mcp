#!/bin/bash
# Guard around z2f_codex/run_codex.sh for the login copy (coordinating session's conditions of 2027-01-01, docs/Z2F_CODEX_RUNBOOK.md).
# usage: z2f_guard.sh <run_codex.sh arguments …>     (same environment as run_codex.sh: Z2F_DATA, BRIEF, optional CODEX_AUTH)
# - Refuses to start if the login file's last write (mtime, metadata only; the file is never read here except by sha256sum) is
#   more than 7 days old: a refresh inside the throw-away copy could invalidate the original.
# - Records the sha256 of the login file before and after the run (to the runbook log as "changed=yes|no", never the value). If it
#   changed during the run: STOP line, exit 3.
# - After every run, also after an abort: counts codex_home_* left in Z2F_DATA (must be 0; exit 4 otherwise).
# The build step needs no login and is passed through unguarded.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
: "${Z2F_DATA:?set Z2F_DATA}"
AUTH="${CODEX_AUTH:-$HOME/.codex/auth.json}"
LOG="$Z2F_DATA/runbook_log.txt"
MAX_AGE=$((7 * 86400))
now() { date -u +%FT%TZ; }
log() { mkdir -p "$Z2F_DATA"; echo "$(now) guard $*" | tee -a "$LOG"; }
left() { find "$Z2F_DATA" -maxdepth 1 -name 'codex_home_*' | wc -l; }

[ "${1:-}" = build ] && exec "$HERE/z2f_codex/run_codex.sh" "$@"
age=$(( $(date -u +%s) - $(stat -c %Y "$AUTH") ))
limit="$(date -u -d "@$(( $(stat -c %Y "$AUTH") + MAX_AGE ))" +%FT%TZ)"
if [ "$age" -gt "$MAX_AGE" ]; then
  log "STOP $1: login last written $((age / 3600)) h ago, limit 168 h (passed at $limit); wait for a normal Codex session to renew it"
  exit 5
fi
[ "$(left)" -eq 0 ] || { log "STOP $1: $(left) codex_home_* already present before the run"; exit 4; }
before="$(sha256sum "$AUTH" | cut -d' ' -f1)"
log "start $* login_age_h=$((age / 3600)) limit=$limit"
"$HERE/z2f_codex/run_codex.sh" "$@"
rc=$?
after="$(sha256sum "$AUTH" | cut -d' ' -f1)"
changed=no; [ "$before" = "$after" ] || changed=yes
n="$(left)"
log "end $1 rc=$rc login_changed=$changed codex_home_left=$n"
[ "$changed" = no ] || { log "STOP login file changed during the run: tell the coordinating session"; exit 3; }
[ "$n" -eq 0 ] || { log "STOP $n codex_home_* left in Z2F_DATA"; exit 4; }
exit "$rc"
