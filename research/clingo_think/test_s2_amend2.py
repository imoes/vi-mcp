"""Tests for PREREG_CT_S2_AMEND2 (s2_score.solve on non-ASCII programs; needs clingo). usage: python test_s2_amend2.py   (exit 0 = pass)
Each case runs in its own subprocess, so an abort of clingo (the bug: UnicodeDecodeError in the logger -> PANIC) shows as a FAIL
with its exit code instead of killing the test.
- the four probe programs of G1_CRASH_20261130.md plus a string literal: no abort; lexer errors -> "error", the rest parse;
- ASCII programs unchanged: a gold item program solves to its answer; an ASCII syntax error keeps clingo's message line."""
import json
import random
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = [  # (program, expected status, expected answers or None for "any error line")
    ("a :- b → c.", "error", None),
    ("answer(x) :- p(X), q(X) ≠ r.", "error", None),
    ("a :- b. % → ok", "ok", []),
    ("answer(é).", "error", None),
    ('answer("é").', "ok", ['"é"']),
]


def run_solve(program):
    code = ("import json,sys; sys.path.insert(0, sys.argv[1]); import s2_score as S; "
            "print(json.dumps(S.solve(sys.argv[2]), ensure_ascii=True))")
    # bytes, not text: without the Python logger clingo writes its message raw to stderr, which may hold a lone byte (the bug's cause)
    p = subprocess.run([sys.executable, "-I", "-B", "-c", code, str(HERE), program], capture_output=True, timeout=60)
    if p.returncode != 0:
        return None, p.returncode
    return json.loads(p.stdout.decode("ascii").strip().splitlines()[-1]), 0


def main():
    ok = True

    def fail(msg):
        nonlocal ok
        ok = False
        print("FAIL:", msg)

    for prog, st, ans in CASES:
        res, rc = run_solve(prog)
        if res is None:
            fail(f"{prog!r}: process aborted, exit {rc}")
            continue
        if res[0] != st or (ans is not None and res[1] != ans) or (st == "error" and not res[1]):
            fail(f"{prog!r}: got {res}, want ({st!r}, {ans if ans is not None else 'an error line'})")
        else:
            print("ok", repr(prog), res)

    # ASCII programs: behaviour unchanged (logger path)
    sys.path.insert(0, str(HERE))
    import s2_data as D  # noqa: PLC0415
    import s2_score as S  # noqa: PLC0415
    rnd = random.Random("amend2")
    n = 0
    while n < 20:
        it = D.make_item(rnd, 3, "mid", "main", "train", f"a2-{n}")
        if it is None:
            continue
        n += 1
        prog = it["G"] + "\n" + it["facts_prog"]
        if not prog.isascii():
            fail(f"gold program {it['id']} is not ASCII")
        if S.solve(prog) != ("ok", [it["answer"]]):
            fail(f"gold program {it['id']}: {S.solve(prog)}")
    st, line = S.solve("a :- b(.")
    if st != "error" or "<block>" not in line:
        fail(f"ASCII syntax error lost clingo's message line: {(st, line)}")
    else:
        print("ok ASCII syntax error keeps the message:", line)
    print("PASS" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
