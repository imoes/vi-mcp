"""PREREG_CT_Z12_L1BR_AMEND3: the stress set's union wordings with one sentence more in the author prompt; its own work directory and seed tag.
  test prompt|author|filter|check ...    as z12_l1br_a2.py, union only (L1BR_KEPT as there)
  merge W_FILTER W_UNION OUT             OUT/kept.json: filter from Amendment 2's directory, union from this one; build with z12_l1br_a2.py test build OUT DIR"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import z12_l1b_test as T  # noqa: E402
import z12_l1br_a2 as S  # noqa: E402

ADDED = "\n\nThe two rules belong together. Every line states both of them, so every line contains {A}, {B} and {R}: one sentence, or two short ones."
_main = T.main


def cmd_test(argv):
    def main():  # after Amendment 2's settings
        T.SLOTS = ("union",)
        p, sd = T.author_prompt, S._seed
        T.author_prompt = lambda slot: p(slot) + ADDED
        T.seed = lambda *x: sd(*(("stress3",) + x if x[0] == "test" else x))
        _main()
    T.main = main
    S.cmd_test(argv)


def merge(wf, wu, out):
    f, u = (T.load(Path(w) / "kept.json")["slots"] for w in (wf, wu))
    slots = {**{s: v for s, v in f.items() if s == "filter"}, **{s: v for s, v in u.items() if s == "union"}}
    Path(out).mkdir(parents=True, exist_ok=True)
    T.dump(Path(out) / "kept.json", {"slots": slots})
    print(json.dumps({s: len(v) for s, v in slots.items()}))


if __name__ == "__main__":
    {"test": lambda *a: cmd_test(list(a)), "merge": merge}[sys.argv[1]](*sys.argv[2:])
