cd <old-session-scratchpad>/ft; python3 - <<'EOF'
p = "build_kit31.py"; s = open(p).read()
a = '''        held_rules |= {normal_rule(x) for x in code.splitlines() if "<=" in x or x.startswith("never(")}'''
b = '''        # only "<=" rules: the diagnostic sets were checked against training for those; their never(…) base lines are common in the
        # training data (both arms of a pair share them, so the comparison is not biased) — filtering them dropped 509 stage-A rows
        held_rules |= {normal_rule(x) for x in code.splitlines() if "<=" in x}'''
assert s.count(a) == 1; s = s.replace(a, b)
a2 = '''            if ("<=" in x or x.startswith("never(")) and len(x) < 200:'''
assert s.count(a2) == 1; s = s.replace(a2, '''            if "<=" in x and len(x) < 200:''')
open(p, "w").write(s)
EOF
/home/<user>/Dev/code/vi-mcp/.venv/bin/python build_kit31.py copy 2>&1 | python3 -c "import json,sys; r=json.load(sys.stdin); print('A', r['stage_a']); print('B', {k:v for k,v in r['stage_b'].items() if k!='worlds_by_statements'}); print('B worlds', r['stage_b']['worlds_by_statements']); print(r['statement_line_example'], '| doubled left', r['doubled_left'])"