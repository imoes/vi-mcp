cd <old-session-scratchpad>/ft && python3 - <<'EOF'
from pathlib import Path
p = Path("build_kit30.py"); s = p.read_text()
a = '''sys.path.insert(0, "/home/<user>/Dev/code/vi-mcp-router")
from clingo_object import clingo_prose as cp  # noqa: E402'''
b = '''sys.path.insert(0, "/home/<user>/Dev/code/vi-mcp-main")  # the same clingo_object as kit 27 (build_kit20/26 load it)
from clingo_object import clingo_prose as cp  # noqa: E402
from clingo_object import notation as _notation  # noqa: E402
# 17.11.2026: a check result keeps at most MAX_SHOWN = 200 derived atoms; worlds of 10–12 statements derive more, and pt.verdict /
# build_kit26 read the cut list (2 of the 40 judge_xlong worlds already exceeded it). For building data the cap is lifted here only.
_notation.MAX_SHOWN = 10 ** 6'''
assert s.count(a) == 1; p.write_text(s.replace(a, b))
EOF
time /home/<user>/Dev/code/vi-mcp/.venv/bin/python build_kit30.py 2>&1 | tail -40