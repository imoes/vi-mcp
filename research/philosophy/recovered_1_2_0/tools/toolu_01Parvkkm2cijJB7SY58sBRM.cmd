cd <old-session-scratchpad>/ft; python3 - <<'EOF'
p = "build_kit31.py"; s = open(p).read()
a = 'for f in ["language_runs.jsonl", "language_twins.jsonl", "language_long.jsonl"]:\n    for l in open(FT / f):\n        e = json.loads(l)'
assert s.count(a) == 1
s = s.replace(a, '# language_long is NOT filtered: 98 of its 169 rules already occur in kit 30a\'s training (build_kit30 kept them out of the new rows\n# only), so filtering now would make kit 31\'s stage A differ from kit 30\'s — it stays "unseen programs, partly seen rules", named.\nfor f in ["language_runs.jsonl", "language_twins.jsonl"]:\n    for l in open(FT / f):\n        e = json.loads(l)')
open(p, "w").write(s)
EOF
/home/<user>/Dev/code/vi-mcp/.venv/bin/python build_kit31.py copy 2>&1 | python3 -c "import json,sys; r=json.load(sys.stdin); print('A', r['stage_a']); print('B', {k:v for k,v in r['stage_b'].items() if k!='worlds_by_statements'}); print('B worlds', r['stage_b']['worlds_by_statements'])"
cat >> PLAN30.md <<'EOF'

## CORRECTION 18.11.2026 07:55 UTC — language_long was not held out at the rule level
- 98 of its 169 rules (58 %) occur in kit 30a's training as parts of other programs: build_kit30.py kept them out of the 600 NEW
  stage-A rows only, not out of kit 24's rows; with 25 predicates short rules recur. The PROGRAMS are unseen. So "language_long 20/20"
  (30ag) = unseen programs of 7–13 rules with partly seen rules — not "held-out rules" as written above.
- language_runs (0/217) and language_twins (0/220) are clean: none of their rules occurs in kit 30a's training.
- Kit 31 (build_kit31.py, draft): stage A = kit 30a's rows with the prose fix (664 rows changed) minus rows with eval worlds (36);
  language_long NOT filtered (comparable with 30), runs/twins rules filtered. Stage B = all of kit 27 + kit 30a's 7–10-statement
  worlds (869) − eval worlds (39) = 5,315 rows; 1-statement worlds 431 (kit 30a: 304), 2: 528 (378), 3: 480 (346).
EOF
echo recorded