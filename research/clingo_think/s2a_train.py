"""CT S2 part A2 training (PREREG_CT_S2, part A2): the from-scratch GPT of part A (s1a_train.py: recipe, model size, tokenizer,
loop, checkpoints, imported unchanged), arms D and Diter on the S2 data (s2.py data). Only the arm list, the eval files and the
vocabulary fields differ: the vocabulary is the union of tokens over the prompts and targets of both arms' training files, the
S2 test problems and their gold derivations (the test files named in the data's manifest.json: the five S2 files, or calI and
calT7 for the A2-cal step calibration), plus the step checker's rejection wording (s2_score.check_step), sorted, with the
specials first: identical for every arm and seed.

usage: s2a_train.py --data DIR --arm D|Diter --seed 0 [--steps 5000] [--device cuda] [--out runs]"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "symbolic_regression" / "z3"))
sys.path.insert(0, str(HERE))
import s1a_train as T  # noqa: E402

T.ARMS = ("D", "Diter")
T.EVAL_FILES = ("testI", "testD5", "testD7", "testT7", "testA5")
REJECTION_WORDS = ("Rejected: not a step line; the conclusion is not one positive atom; the conclusion is not an atom of; "
                   "no rule defines; is a fact, so 'not' does not hold; is neither a fact nor an earlier conclusion; "
                   "the premises are not an instance of a rule for")


def eval_files(data):
    m = Path(data) / "manifest.json"
    return tuple(json.loads(m.read_text())["tests"]) if m.exists() else T.EVAL_FILES


def build_vocab(data):
    types = {"MASK"} | set(T.tokens(REJECTION_WORDS))
    for arm in T.ARMS:
        for d in T.load(data / f"train_{arm}.jsonl"):
            types |= set(T.tokens(d["prompt"])) | set(T.tokens(d["target"]))
    for sp in eval_files(data):
        for d in T.load(data / f"{sp}.jsonl"):
            types |= set(T.tokens(d["problem"])) | set(T.tokens(d["D"]))
    return T.SPECIAL + sorted(types - set(T.SPECIAL))


T.build_vocab = build_vocab

if __name__ == "__main__":
    T.main()
