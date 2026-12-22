"""CT S1 part A — pieces shared by data building (s1a_data.py) and evaluation (s1a_eval.py), with no generator or torch import,
so the evaluation kit runs on any OS: the repair prompt, the Past Generation Mask, detokenisation, and a portable clingo call.
The label-free report is ct_s0.feedback (imported, the same wording as in S0)."""
import json
import os
import re
import subprocess
import sys

from ct_s0 import feedback  # noqa: F401  (re-exported)

HERE = os.path.dirname(os.path.abspath(__file__))
MASK_FRAC = 0.3
TOKEN = re.compile(r":-|<=|!=|[A-Za-z_][A-Za-z0-9_]*|\d+|\S")
WORD = re.compile(r"[A-Za-z0-9_]")


def mask(prog, rnd):
    """token-level mask, line by line (newlines kept); the masked program ends with a newline"""
    out = []
    for line in prog.splitlines():
        out.append(" ".join("MASK" if rnd.random() < MASK_FRAC else t for t in TOKEN.findall(line)))
    return "\n".join(out) + "\n"


def repair_prompt(problem, masked, report):
    return problem + "\nProgram:\n" + masked + "Report: " + report


def detok(toks):
    """model tokens -> text: no space between tokens except between two word-like tokens (`#show answer/1.`)"""
    out, prev = [], ""
    for t in toks:
        if t == "\n":
            out.append("\n"); prev = ""; continue
        if prev and WORD.match(prev[-1]) and WORD.match(t[0]):
            out.append(" ")
        out.append(t); prev = t
    return "".join(out)


def run_clingo(program, timeout=10.0):
    """clingo in a separate process (portable runner: memory limit only where the OS has `resource`)"""
    try:
        p = subprocess.run([sys.executable, os.path.join(HERE, "clingo_run_portable.py"), "answer", "2048"], input=program,
                           capture_output=True, text=True, timeout=timeout)
        if p.returncode != 0 or not p.stdout.strip():
            return {"status": "error", "models": 0, "answers": [], "error": (p.stderr.strip().splitlines() or ["crash"])[-1][:300]}
        return json.loads(p.stdout)
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "models": 0, "answers": [], "error": f"no result within {timeout:.0f} s"}
