"""A2-cal2 training (PREREG_CT_S2_A2CAL2.md, gate run, UNSCORED): s2a_train.py unchanged, with the arm list set to D only, so the
vocabulary is built from train_D.jsonl and the test files named in manifest.json (calI, calT7) plus the step checker's
rejection wording, as in s2a_train.build_vocab. There is no D-iter file in this run.
usage: as s2a_train.py (--data DIR --arm D --seed 90 --steps 20000 --device cuda --out runs/NAME)"""
import s2a_train as A

A.T.ARMS = ("D",)

if __name__ == "__main__":
    A.T.main()
