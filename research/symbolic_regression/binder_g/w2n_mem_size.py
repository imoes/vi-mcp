"""Task size from the task file only, for PREREG_Z2_W2N_MEM §3.2 (no run output is read).

The binder's task object (gp2.Task) holds, for a (task, seed):
  - TRAIN_N training worlds from random.Random(f"{name}:{seed}");
  - the whole verification domain (verify_worlds, seed-independent);
  - STRESS_N big worlds from random.Random(f"{name}:stress:{seed}");
and the reference answers on all of them. This script rebuilds the same worlds with the task file's own world_text/verify_worlds and
gp2's TRAIN_N/STRESS_N, without clingo and without the reference, and counts ground atoms (one per line of a world text).
Per task:
  held_atoms        primary: verify atoms + the median over seeds 0-4 of (train atoms + stress atoms)
  verify_atoms, verify_worlds, train_atoms_med, stress_atoms_med, inputs (number of input predicates), constants (distinct
  constants over the verification domain)
usage: w2n_mem_size.py OUT_JSON SET=TASKS_PY [SET=TASKS_PY ...]
"""
import importlib.util
import json
import os
import random
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "g8b"))
sys.path.insert(0, os.path.join(HERE, "..", "g8"))
SEEDS = range(5)


def gp2_counts():
    """TRAIN_N and STRESS_N read from gp2.py's source line, so no clingo import is needed."""
    with open(os.path.join(HERE, "..", "g8b", "gp2.py")) as f:
        for line in f:
            if line.startswith("POP, TRAIN_N, STRESS_N"):
                vals = [int(x) for x in line.split("=")[1].split(",")]
                return vals[1], vals[2]
    sys.exit("gp2.py: TRAIN_N/STRESS_N line not found")


def load(path):
    spec = importlib.util.spec_from_file_location("blind_tasks", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def atoms(text):
    return sum(1 for line in text.splitlines() if line.strip())


def consts(texts):
    out = set()
    for w in texts:
        for line in w.splitlines():
            if "(" in line:
                out.update(a.strip() for a in line.split("(", 1)[1].rstrip(")").split(","))
    return len(out)


def main(out, specs):
    train_n, stress_n = gp2_counts()
    res = {"train_n": train_n, "stress_n": stress_n, "sets": {}}
    for spec in specs:
        name, path = spec.split("=", 1)
        if "z2h" in name or "z2h" in path:
            sys.exit("refused: blind_z2h")
        T = load(path)
        rows = {}
        for t in sorted(T.TASKS):
            ver = T.verify_worlds(t)
            va = sum(atoms(w) for w in ver)
            tr, stv = [], []
            for sd in SEEDS:
                r = random.Random(f"{t}:{sd}")
                tr.append(sum(atoms(T.world_text(t, r)) for _ in range(train_n)))
                r = random.Random(f"{t}:stress:{sd}")
                stv.append(sum(atoms(T.world_text(t, r, big=True)) for _ in range(stress_n)))
            rows[t] = {"held_atoms": va + st.median(a + b for a, b in zip(tr, stv)), "verify_atoms": va,
                       "verify_worlds": len(ver), "train_atoms_med": st.median(tr), "stress_atoms_med": st.median(stv),
                       "inputs": len(T.TASKS[t]["inputs"]), "constants": consts(ver)}
        res["sets"][name] = rows
    with open(out, "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps({s: len(r) for s, r in res["sets"].items()}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
