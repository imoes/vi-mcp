"""DEVELOPMENT wrapper task module for binder-G2 with a teacher library (z2/tl_helpers.py; decides nothing).

Loads the base task module (env Z2_TL_BASE, a blind_tasks.py) and, for the one task named in the helper file (env Z2_TL_FILE), adds
the helper predicates as inputs and their derived facts to every world: training, verification and stress worlds. The reference
and the gold answers are unchanged, because the helpers are new names. A program the binder finds over the augmented worlds,
together with the helper rules, is the same program over the base worlds: the helpers are a fixed function of each world and never
use an answer predicate. Without Z2_TL_FILE it is the base module unchanged.
"""
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "g8"))
import g8_eval as E  # noqa: E402

_spec = importlib.util.spec_from_file_location("tl_base_tasks", os.environ["Z2_TL_BASE"])
_base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_base)

_H = json.load(open(os.environ["Z2_TL_FILE"])) if os.environ.get("Z2_TL_FILE") else {"task": None, "helpers": []}
_TASK = _H["task"]
_ARITY = {h["name"]: h["arity"] for h in _H["helpers"]}
_PROG = "\n".join(t for h in _H["helpers"] for t in h["rules"])

TASKS = dict(_base.TASKS)
if _TASK and _ARITY:
    TASKS[_TASK] = {**_base.TASKS[_TASK], "inputs": {**_base.TASKS[_TASK]["inputs"], **_ARITY}}
KINDS = _base.KINDS
BIG_ONLY_CONSTANTS = getattr(_base, "BIG_ONLY_CONSTANTS", {})


def _aug(name, text):
    if name != _TASK or not _ARITY:
        return text
    got = E.answers(_PROG, text, _ARITY)
    if got is None:
        raise RuntimeError(f"teacher library does not evaluate on a world of {name}")
    lines = set(text.splitlines())
    for a in got:
        p, args = a.split("(", 1)
        lines.add(f"{p}({', '.join(args.rstrip(')').split(','))})")
    return "\n".join(sorted(lines))


def world_text(name, rnd, big=False):
    return _aug(name, _base.world_text(name, rnd, big=big))


def verify_worlds(name):
    return [_aug(name, w) for w in _base.verify_worlds(name)]
