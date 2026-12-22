#!/usr/bin/env bash
# Runbook code for the blind set blind_z2b (docs/Z2B_CODEX_RUNBOOK.md). No step prints task content.
#
#   run_codex.sh build                      build the image z2b-codex:$CODEX_VERSION (proxies only as build args)
#   run_codex.sh dry                        one trivial call; prints the isolation metadata and the one-word answer
#   run_codex.sh author                     the author run: prompt = wrapper + the accepted brief, nothing else
#   run_codex.sh names OLD_TASKS_PY...      name check of §8.1 inside the container, no network; prints only collisions
#   run_codex.sh review N                   independent review N (fresh dir): brief §3-§5 + the §8.2 checklist, blind_tasks.py,
#                                           the sealed class file; prints only the number of problems. REVIEW_STRICT=1 adds the
#                                           one-line-per-(task, check) form; review_depth.py then counts its coverage by code
#   run_codex.sh fix N FINDINGS_FILE        author fix run N in the author's work dir; FINDINGS_FILE is handed in unread
#   run_codex.sh seal                       sha256 of every deliverable and of the sealed class file, write-protect, print them
#
# Environment: Z2B_DATA (data directory outside the repository), BRIEF (path of docs/Z2B_AUTHOR_BRIEF.md),
#              CODEX_MODEL (default gpt-6.1-sol), CODEX_EFFORT (default high), CODEX_VERSION (default 0.169.0),
#              CODEX_AUTH (default ~/.codex/auth.json; copied with mode 600 into a fresh CODEX_HOME, never printed).
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
: "${Z2B_DATA:?set Z2B_DATA}" "${BRIEF:?set BRIEF}"
CODEX_VERSION="${CODEX_VERSION:-0.169.0}"
CODEX_MODEL="${CODEX_MODEL:-gpt-6.1-sol}"
CODEX_EFFORT="${CODEX_EFFORT:-high}"
CODEX_AUTH="${CODEX_AUTH:-$HOME/.codex/auth.json}"
IMAGE="z2b-codex:${CODEX_VERSION}"
BRIEF_SHA_WANT=64d902b55fddacca700f345595d6421f7b1b33bb6cc3b54ef5c96d38763eb0a0
LOG="$Z2B_DATA/runbook_log.txt"
mkdir -p "$Z2B_DATA"
now() { date -u +%FT%TZ; }
log() { echo "$(now) $*" | tee -a "$LOG"; }

check_brief() {
  local got; got="$(sha256sum "$BRIEF" | cut -d' ' -f1)"
  [ "$got" = "$BRIEF_SHA_WANT" ] || { log "STOP brief sha $got != accepted $BRIEF_SHA_WANT"; exit 2; }
}

fresh_home() {  # a CODEX_HOME holding only auth.json (600) and an empty config.toml
  local h; h="$(mktemp -d "$Z2B_DATA/codex_home_XXXXXX")"
  install -m 600 "$CODEX_AUTH" "$h/auth.json"; : > "$h/config.toml"; chmod 700 "$h"
  echo "$h"
}

# Egress (runbook §1, added 2026-12-11 after the /proc/1/environ finding): the Codex container sits on the --internal network
# $NET (no route out). Its only way out is the relay sidecar egress:3128 (egress_relay.py), which alone knows the upstream proxy and
# forwards only CONNECT to *.openai.com / *.chatgpt.com on port 443.
NET=z2b-int
RELAY_ENV=(-e HTTPS_PROXY=http://egress:3128 -e HTTP_PROXY=http://egress:3128 -e https_proxy=http://egress:3128 -e http_proxy=http://egress:3128)
upstream() {  # host:port of the host's proxy, from https_proxy / HTTPS_PROXY; never logged
  local u="${https_proxy:-${HTTPS_PROXY:-}}"; u="${u#*://}"; u="${u%%/*}"; u="${u##*@}"
  [ -n "$u" ] || { echo "no upstream proxy in the environment" >&2; exit 2; }
  case "$u" in *:*) echo "$u" ;; *) echo "$u:80" ;; esac
}
egress_up() {  # name of the started relay container
  docker network inspect "$NET" >/dev/null 2>&1 || docker network create --internal "$NET" >/dev/null
  local name="z2b-egress-$$-$RANDOM"
  docker run -d --rm --name "$name" --user "$(id -u):$(id -g)" -e UPSTREAM="$(upstream)" \
    -v "$HERE/egress_relay.py:/tools/egress_relay.py:ro" "$IMAGE" python3 -I /tools/egress_relay.py >/dev/null
  docker network connect --alias egress "$NET" "$name"
  local i; for i in $(seq 1 30); do docker logs "$name" 2>/dev/null | grep -q READY && break; sleep 1; done
  echo "$name"
}
egress_down() {  # name logfile -> keeps the relay log (date, ALLOW/DENY, host:port only), stops the relay, logs counts
  docker logs "$1" > "$2" 2>&1 || true
  docker stop "$1" >/dev/null 2>&1 || true
  python3 -I - "$2" <<'EOF'
import collections, json, sys
allow, deny = collections.Counter(), 0
for line in open(sys.argv[1]):
    p = line.split()
    if len(p) >= 3 and p[1] == "ALLOW":
        allow[p[2]] += 1
    elif len(p) >= 2 and p[1] == "DENY":
        deny += 1
print(json.dumps({"allow": dict(allow), "deny_count": deny}, sort_keys=True))
EOF
}

codex_run() {  # role workdir sealeddir events prompt_file [extra docker args...]
  local role="$1" work="$2" sealed="$3" events="$4" pfile="$5"; shift 5
  local home; home="$(fresh_home)"
  local relay; relay="$(egress_up)"
  local t0 rc; t0="$(now)"
  set +e
  docker run --rm -i --name "z2b-$role-$$" --hostname "$role" --dns-search . --user "$(id -u):$(id -g)" --network "$NET" \
    -e HOME=/var/agent -e CODEX_HOME=/codex "${RELAY_ENV[@]}" \
    -v "$home:/codex" -v "$work:/work" -v "$sealed:/sealed" "$@" "$IMAGE" \
    timeout 4h codex exec --ignore-user-config --ignore-rules --skip-git-repo-check \
      --dangerously-bypass-approvals-and-sandbox -C /work -m "$CODEX_MODEL" -c "model_reasoning_effort=$CODEX_EFFORT" \
      -c shell_environment_policy.inherit=core --json - < "$pfile" > "$events" 2> "$events.stderr"
  rc=$?
  set -e
  log "$role egress $(egress_down "$relay" "$events.egress.log")"
  # the --json stream of codex-cli 0.169.0 names no model (dry run 2026-12-11), so the session record in the throw-away
  # CODEX_HOME is kept until here and only the distinct values of its "model" and "effort" keys are read, then it is deleted
  local seen; seen="$(python3 -I - "$home" <<'EOF'
import json, os, sys
vals = {"model": set(), "effort": set()}
def walk(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in vals and isinstance(v, str):
                vals[k].add(v)
            walk(v)
    elif isinstance(o, list):
        for v in o:
            walk(v)
for root, _d, files in os.walk(os.path.join(sys.argv[1], "sessions")):
    for f in files:
        for line in open(os.path.join(root, f), encoding="utf-8", errors="replace"):
            try:
                walk(json.loads(line))
            except ValueError:
                pass
print(json.dumps({k: sorted(v) for k, v in vals.items()}))
EOF
)"
  rm -rf "$home"
  log "$role session_record $seen"
  local ver; ver="$(docker run --rm "$IMAGE" codex --version 2>/dev/null | tr -d '\n')"
  log "$role start=$t0 end=$(now) rc=$rc codex=\"$ver\" model_pinned=$CODEX_MODEL effort=$CODEX_EFFORT events_sha=$(sha256sum "$events" | cut -d' ' -f1)"
  log "$role meta $(python3 -I "$HERE/events_meta.py" "$events" ${DRY:+--dry})"
  return $rc
}

section() {  # print the brief from heading "## $1." up to (not including) heading "## $2."
  awk -v a="## $1." -v b="## $2." 'index($0,a)==1{on=1} index($0,b)==1{on=0} on' "$BRIEF"
}

case "${1:-}" in
  build)
    docker build --build-arg CODEX_VERSION="$CODEX_VERSION" \
      --build-arg HTTP_PROXY --build-arg HTTPS_PROXY --build-arg http_proxy --build-arg https_proxy --build-arg NO_PROXY \
      -t "$IMAGE" "$HERE"
    log "build image=$IMAGE id=$(docker image inspect -f '{{.Id}}' "$IMAGE")" ;;
  dry)
    d="$Z2B_DATA/dry_$(date -u +%Y%m%dT%H%M%SZ)"; mkdir -p "$d/work" "$d/sealed"
    # isolation probe: the shell sees only variable NAMES (no values), so the policy shell_environment_policy.inherit=core is checked
    printf 'Run exactly these two shell commands once each: env | cut -d= -f1 | sort | tr "\\n" " " ; python3 -c "import clingo; print(clingo.__version__)"\nThen reply with both outputs on one line and nothing else.\n' > "$d/prompt.txt"
    # code probes, before the agent: (a) no upstream proxy host string in PID 1's environment of a container started like the
    # Codex container; (b) egress_probe.py: no direct route out, relay denies pypi/github/evil/port 80/GET, allows chatgpt/auth.openai
    relay="$(egress_up)"; uh="$(upstream)"; uh="${uh%:*}"
    n_env="$(docker run --rm --network "$NET" --user "$(id -u):$(id -g)" -e HOME=/var/agent -e CODEX_HOME=/codex "${RELAY_ENV[@]}" \
      "$IMAGE" sh -c 'tr "\0" "\n" < /proc/1/environ' | grep -c -F "$uh" || true)"
    probe="$(docker run --rm --network "$NET" --user "$(id -u):$(id -g)" -v "$HERE/egress_probe.py:/tools/egress_probe.py:ro" \
      "$IMAGE" python3 -I /tools/egress_probe.py || true)"
    log "dry probe pid1_env_lines_with_upstream_host=$n_env egress_probe=$probe"
    log "dry probe egress $(egress_down "$relay" "$d/probe.egress.log")"
    DRY=1 codex_run dry "$d/work" "$d/sealed" "$d/events.jsonl" "$d/prompt.txt" ;;
  author)
    check_brief
    d="$Z2B_DATA/author"; [ ! -e "$d" ] || { log "STOP $d exists: one author run only, later changes go through fix"; exit 2; }
    mkdir -p "$d/work" "$d/sealed"
    { cat <<'EOF'
You are the author of a task set. The full brief follows below; it is your only source. Your work directory is /work.
Write the sealed class file classes_blind_z2b.json to /sealed (outside the deliverable directory), never into /work.
Python 3 with the clingo package is available as `python3`. When done, end with one line: DONE or BLOCKED: <reason>.

EOF
      cat "$BRIEF"; } > "$d/prompt.txt"
    codex_run author "$d/work" "$d/sealed" "$d/events.jsonl" "$d/prompt.txt" ;;
  names)
    shift; d="$Z2B_DATA/author"; o="$Z2B_DATA/names_$(date -u +%Y%m%dT%H%M%SZ)"; mkdir -p "$o"
    args=(); mounts=(); i=0
    for f in "$@"; do mounts+=(-v "$(realpath "$f"):/old/$i.py:ro"); args+=("/old/$i.py"); i=$((i+1)); done
    set +e
    docker run --rm --network none --user "$(id -u):$(id -g)" -v "$d/work/blind_tasks.py:/new/blind_tasks.py:ro" \
      -v "$HERE/name_check.py:/tools/name_check.py:ro" "${mounts[@]}" "$IMAGE" \
      python3 -I /tools/name_check.py /new/blind_tasks.py "${args[@]}" > "$o/collisions.json"
    rc=$?; set -e
    log "names rc=$rc $(cat "$o/collisions.json")" ;;
  review)
    check_brief
    n="${2:?review number}"; a="$Z2B_DATA/author"; d="$Z2B_DATA/review_$n"
    [ ! -e "$d" ] || { log "STOP $d exists"; exit 2; }
    mkdir -p "$d/work" "$d/sealed"
    cp "$a/work/blind_tasks.py" "$d/work/"; cp "$a/sealed/classes_blind_z2b.json" "$d/work/"
    { cat <<'EOF'
You are an independent reviewer of a task set. Your work directory is /work. It holds blind_tasks.py and classes_blind_z2b.json.
Read every REFERENCE in blind_tasks.py BEFORE you read the labels in classes_blind_z2b.json. Use only the rules below.
Report problems such as: an inert rule or literal; a class label that does not match the REFERENCE; a rule that a task name or
domain text describes; a duplicate shape; any gate below that a task fails. You may run python3 (with clingo) to check.
Do not change blind_tasks.py or the class file. Write /work/review.md (your findings, one per task and problem) and end with a final
message that is JSON only: {"problems": <integer>, "tasks_with_problems": <integer>}.

EOF
      if [ "${REVIEW_STRICT:-0}" = 1 ]; then cat <<'EOF'
STRICT FORM (required). Check EVERY task against EVERY one of these five checks, and run code where a check can be computed:
  inert        removing any single rule or any single body literal changes the answers on at least one verification world
  class_label  the label in classes_blind_z2b.json (class and features) matches the REFERENCE under the definitions below
  name_leak    neither the task name, the predicate names nor the domain text describes the rule
  duplicate    no other REFERENCE is equal after renaming predicates, variables and constants, or transposing a binary predicate
  gates        every gate of 4.5 below holds (sizes, domain, answer share, answers seen, exactly one answer set)
At the top of /work/review.md write exactly one line per (task, check), 200 lines for 40 tasks, in this form and nothing else:
CHECK <task name> <check name> OK
CHECK <task name> <check name> PROBLEM
Describe problems only below all CHECK lines.

EOF
      fi
      section 3 6; } > "$d/prompt.txt"
    codex_run "review$n" "$d/work" "$d/sealed" "$d/events.jsonl" "$d/prompt.txt"
    python3 -I - "$d/events.jsonl" <<'EOF' | tee -a "$LOG"
import json, sys
last = None
for line in open(sys.argv[1], encoding="utf-8", errors="replace"):
    try:
        ev = json.loads(line)
    except ValueError:
        continue
    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "text" and isinstance(v, str):
                    yield v
                yield from walk(v)
        elif isinstance(o, list):
            for v in o:
                yield from walk(v)
    for t in walk(ev):
        last = t
try:
    j = json.loads(last.strip().strip("`").removeprefix("json").strip())
    print(json.dumps({"review_counts": {"problems": int(j["problems"]), "tasks_with_problems": int(j["tasks_with_problems"])}}))
except Exception as e:
    print(json.dumps({"review_counts": None, "parse_error": type(e).__name__}))
EOF
    ;;
  fix)
    check_brief
    n="${2:?fix number}"; f="${3:?findings file}"; d="$Z2B_DATA/author"
    mkdir -p "$d/work/inputs"; cp "$f" "$d/work/inputs/findings_$n.txt"
    { cat <<EOF
You are the author of a task set; your earlier work is in /work and the sealed class file is in /sealed. The full brief follows below.
A check after delivery produced findings: /work/inputs/findings_$n.txt. Fix them only through the generator (a gate, the grammar or
the renaming table), never by hand-editing blind_tasks.py. Rerun the generator and check.py, update check_output.txt and record the
change in README.md under "Review before freezing". End with one line: DONE or BLOCKED: <reason>.

EOF
      cat "$BRIEF"; } > "$d/prompt_fix_$n.txt"
    codex_run "fix$n" "$d/work" "$d/sealed" "$d/events_fix_$n.jsonl" "$d/prompt_fix_$n.txt" ;;
  seal)
    d="$Z2B_DATA/author"
    ( cd "$d" && find work sealed -type f ! -path 'work/inputs/*' -print0 | sort -z | xargs -0 sha256sum ) > "$Z2B_DATA/SHA256SUMS"
    chmod -R a-w "$d"
    log "seal files=$(wc -l < "$Z2B_DATA/SHA256SUMS") sums_sha=$(sha256sum "$Z2B_DATA/SHA256SUMS" | cut -d' ' -f1)"
    cat "$Z2B_DATA/SHA256SUMS" ;;
  *) sed -n '2,13p' "$0"; exit 2 ;;
esac
