#!/bin/bash
# AMEND_Z13_SMALL_2_1 M4: one Codex writer run r. Prompt = the attempt-1 brief (text sha af7da907) and nothing else.
set -u
r=$1; W=<data root>/data/z13small/a2_writers; R=$W/w1p_run$r; HOLD=<data root>/data/z13small/a2_holder/w1p/run$r
test ! -e "$R" || { echo "STOP $R exists"; exit 2; }
mkdir -m 700 -p "$R/home" "$R/work"
tomb(){ rm -f "$R/home/auth.json"; test ! -e "$R/home/auth.json" && echo "$(date -u +%FT%TZ) $R/home/auth.json deleted; reason: sign-in copy for one Codex run (AMEND_Z13_SMALL_2_1 M4)" >> $W/TOMBSTONE_auth_copies.txt; }
trap tomb EXIT
cp ~/.codex/auth.json "$R/home/" && chmod 600 "$R/home/auth.json"
cp $W/brief_af7da907.txt "$R/brief.txt"
echo "$(sha256sum "$R/brief.txt" | cut -c1-64)" | grep -q '^af7da907fe335e4f0ebbda18b99ab858ededde68d43f4d8b4f079435fc027990$' || { echo "STOP brief sha"; exit 2; }
echo "start $(date -u +%FT%TZ)" > "$R/times.txt"
cd "$R/work" && CODEX_HOME="$R/home" timeout 3600 codex exec --skip-git-repo-check --ephemeral --ignore-user-config --ignore-rules \
    -s read-only -o "$R/out.txt" "$(cat "$R/brief.txt")" </dev/null >"$R/codex.log" 2>&1
rc=$?
echo "end $(date -u +%FT%TZ) rc=$rc" >> "$R/times.txt"
tomb; trap - EXIT
[ -s "$R/out.txt" ] || { echo "run $r: rc=$rc, no out.txt"; cat "$R/times.txt"; exit 3; }
(cd "$R" && sha256sum brief.txt out.txt > SHA256SUMS)
cp "$R/out.txt" "$R/SHA256SUMS" "$HOLD/" && chmod 400 "$HOLD/out.txt" "$HOLD/SHA256SUMS"
(cd "$HOLD" && sha256sum -c --quiet SHA256SUMS 2>/dev/null; true)
echo "run $r: rc=$rc bytes=$(stat -c %s "$R/out.txt")"; cat "$R/times.txt" "$R/SHA256SUMS"
