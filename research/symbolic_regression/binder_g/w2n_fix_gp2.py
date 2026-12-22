"""Launcher for gp2 U (frozen G8d-1 gp2_arms_d1.py) with the solver fix, for stage 2 of PREREG_Z2_W2N (amendment 3, option (i):
the fix in every arm, docs/PREREG_Z2_W2N_amendment_stage2.md).

It installs the pinned research copy binder_g/notation_fixsolve.py as the module clingo_object.notation BEFORE anything imports the
package, as w2n_fix_launch.py does for the binder. gp2's evaluator g8_eval.py does `from clingo_object import notation` after putting
another checkout first on sys.path; that import then finds the fixed module in sys.modules. Every clingo_object copy gp2 can reach has
the same notation.py (sha256 46aeaf7c...), from which notation_fixsolve.py differs only in _solve.

Then it runs the frozen gp2_arms_d1.py from the current directory (the frozen code dir CODE, where the worker cds) exactly as
`python gp2_arms_d1.py ARGS` would: sys.path[0] is CODE, not this directory. Before main() it imports gp2_arms and checks that gp2's
evaluator uses the fixed module. At exit it writes OUT/<task>_<seed>_<policy>.json.solve.json: the counters of the deadline loop
(calls, early_false, rewaits, timeouts), the sha256 of the fixed module and of gp2_arms_d1.py, and the clingo_object package file used.
usage (cwd = CODE, PYTHONPATH as the worker sets it): w2n_fix_gp2.py TASK SEED OUT --policy U --tasks-module W --budget 15000
"""
import atexit
import hashlib
import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIXED = os.path.join(HERE, "notation_fixsolve.py")
CODE = os.getcwd()
GP2 = os.path.join(CODE, "gp2_arms_d1.py")


def sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# the interpreter put this launcher's directory first; a plain `python gp2_arms_d1.py` would have CODE there instead
if sys.path and os.path.abspath(sys.path[0] or ".") == HERE:
    sys.path[0] = CODE
else:
    sys.path.insert(0, CODE)

spec = importlib.util.spec_from_file_location("clingo_object.notation", FIXED)
fixed = importlib.util.module_from_spec(spec)
sys.modules["clingo_object.notation"] = fixed
spec.loader.exec_module(fixed)
import clingo_object  # noqa: E402  (its __init__ imports .notation: it gets the fixed module from sys.modules)
clingo_object.notation = fixed

args = sys.argv[1:]
task, seed, out = args[0], args[1], args[2]
policy = args[args.index("--policy") + 1]
res_path = os.path.join(out, f"{task}_{seed}_{policy}.json")

sys.argv = [GP2] + args
gspec = importlib.util.spec_from_file_location("gp2_arms_d1_main", GP2)
d1 = importlib.util.module_from_spec(gspec)
gspec.loader.exec_module(d1)
import gp2_arms  # noqa: E402  (frozen; main() imports it again and gets this module)
if gp2_arms.gp.E.n is not fixed or not hasattr(gp2_arms.gp.E.n, "SOLVE_STATS"):
    sys.exit("w2n_fix_gp2: gp2's evaluator does not use the fixed notation module")


def write_stats():
    with open(res_path + ".solve.json", "w") as f:
        json.dump({"solve_stats": fixed.SOLVE_STATS, "notation_fixsolve_sha256": sha(FIXED), "gp2_arms_d1_sha256": sha(GP2),
                   "clingo_object_package": os.path.dirname(clingo_object.__file__)}, f)


atexit.register(write_stats)
d1.main()
