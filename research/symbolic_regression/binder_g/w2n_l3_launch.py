"""Launcher for the Z2 L3 gate (docs/PLAN_Z2_L3_GATE.md): w2n_fix_launch.py with binder_g2_w2n_l3.py as the binder.

The stored P runs of blind_z2b and blind_z2h ran through w2n_fix_launch.py. This file is that launcher with one change: BINDER
names the frozen binder_g2_w2n_l3.py, so V0 and the development run use the same pinned solver module as the stored P runs.
The rest of this docstring is the original one.

It installs the pinned research copy binder_g/notation_fixsolve.py as the module clingo_object.notation BEFORE anything imports the
package, checks that the evaluator really uses it, then loads the frozen binder_g2_w2n_window.py unchanged and calls its own main().
The only behavioural difference to a plain binder run is the deadline loop in _solve. At exit it writes RES.solve.json beside the
result file: the counters of the loop (calls, early_false, rewaits, timeouts) and the sha256 of the module and the binder.
usage: w2n_fix_launch.py <binder arguments, as for binder_g2_w2n_window.py: SETFILE TASK SEED RES [options]>
"""
import atexit
import hashlib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FIXED = os.path.join(HERE, "notation_fixsolve.py")
BINDER = os.path.join(HERE, "binder_g2_w2n_l3.py")


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


sys.path.insert(0, REPO)
spec = importlib.util.spec_from_file_location("clingo_object.notation", FIXED)
fixed = importlib.util.module_from_spec(spec)
sys.modules["clingo_object.notation"] = fixed
spec.loader.exec_module(fixed)
import clingo_object  # noqa: E402  (its __init__ imports .notation: it gets the fixed module from sys.modules)
clingo_object.notation = fixed

res_path = sys.argv[4]
sys.argv = [BINDER] + sys.argv[1:]
bspec = importlib.util.spec_from_file_location("binder_l3", BINDER)
b = importlib.util.module_from_spec(bspec)
bspec.loader.exec_module(b)
if b.gp.E.n is not fixed or not hasattr(b.gp.E.n, "SOLVE_STATS"):
    sys.exit("w2n_l3_launch: the evaluator does not use the fixed notation module")


def write_stats():
    with open(res_path + ".solve.json", "w") as f:
        json.dump({"solve_stats": fixed.SOLVE_STATS, "notation_fixsolve_sha256": sha(FIXED), "binder_sha256": sha(BINDER)}, f)


atexit.register(write_stats)
b.main()
