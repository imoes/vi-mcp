"""qread2 scorer (PREREG_qread2). No model, no timings in the output.

usage: score_qread2.py PKG_1_2_0.py EVAL_V.jsonl EVAL_T.jsonl EVAL_KIT40.jsonl CALLS.jsonl OUT_DIR NAME=READER_V.jsonl,READER_T.jsonl [...]   -> JSON

OUT_DIR: what run_qread2.py wrote. Each block's complete attempt counts; void attempts are listed with their reason.
NAME: stored answers of 0.6B readers (s44, s45, s46), shown beside Qwen4.
Decides: facts_exact (the facts equal the gold's, copies not removed), C8's measure. Beside it: right verdicts (arm 2: kollektiv 1.2.0
on the facts read), sentence classes (score_qread.classify), E1 against E2, wordings that Qwen4 misreads at least half the time.
Refusals: 2 clingo missing; 3 an input's sha256 differs from its pin; 4 a block has no complete attempt, or its ids, finishes or forms are
not those of the calls."""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "kit41" / "qread")]
try:
    import clingo  # noqa: F401
except ImportError:
    sys.stderr.write("refused: clingo cannot be imported\n")
    sys.exit(2)
import score_qread as Q  # noqa: E402
from make_qread2 import pattern  # noqa: E402
from run_qread2 import ATTEMPTS, complete  # noqa: E402

S, K = Q.S, Q.P.K
BAR, HALF = 136, 80
PINS = {"pkg": "e5e6a546b87f30e71899c1db03bcef7ab7a127298d7f58a9ee31161a623621d9",
        "V": "2790620e3d485c40b6cfda1656a093d14fdac72e750bd326af392144f25fab79",
        "T": "baf289d22f35b3358f86b25e72521de44fcff4ad389d262cdcf19394da8e1c1f", "kit40": "4dedd2985f879d6df1e4124f05c14b9f7cde93cd7af30a54399f8bdca9022c08",
        "calls": "a045f95bfa658ddd6a9a94c20e292e53465be16a732a62a5d4d7e231d49eb7bd"}


def decide(c):
    """c: {"E1": {"V","T","L"}, "E2": {"V","T"}, "P": {"V","T"}} -> the reading; the first that applies"""
    main = [c["E1"]["V"], c["E1"]["T"], c["E2"]["V"], c["E2"]["T"]]
    if min(main) >= BAR:
        return "readable"
    if c["E1"]["L"] < BAR:
        return "prompt fault"
    if max(main + [c["P"]["V"], c["P"]["T"]]) < HALF:
        return "Qwen4 fails too"
    return "partly"


def refuse(code, why):
    sys.stderr.write(f"refused: {why}\n")
    sys.exit(code)


def pinned(key, path):
    got = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    if got != PINS[key]:
        refuse(3, f"{key} is {got[:8]}, pinned {PINS[key][:8]}")
    return path


def block(out, name, calls):
    """(answers by id, reasons of the void attempts)"""
    void = []
    for n in range(1, ATTEMPTS + 1):
        p = out / f"{name}.{n}.jsonl"
        if not p.exists():
            break
        if not complete(p):
            try:
                void.append(json.loads(p.read_text().splitlines()[-1]).get("why", "broken off"))
            except (ValueError, IndexError):
                void.append("broken off")
            continue
        rows = [r for r in map(json.loads, p.read_text().splitlines()) if r["kind"] == "answer"]
        if [r["id"] for r in rows] != [x["id"] for x in calls] or any(r["finish"] != "stop" for r in rows) \
                or any(not re.fullmatch(pattern(x["sentences"]), r["tuned"]) for x, r in zip(calls, rows)):
            refuse(4, f"{p.name} does not answer the calls")
        return {r["id"]: r for r in rows}, void
    refuse(4, f"block {name} has no complete attempt")


def main():
    pkg = S.K36.load_pkg(pinned("pkg", sys.argv[1]))
    sets = {"V": S.load(pinned("V", sys.argv[2])), "T": S.load(pinned("T", sys.argv[3])),
            "L": [x for x in S.load(pinned("kit40", sys.argv[4])) if x["meta"]["subset"] == "L"]}
    calls = list(S.load(pinned("calls", sys.argv[5])))
    ans, void = {}, {}
    for b in ("E1", "E2", "P"):
        ans[b], void[b] = block(Path(sys.argv[6]), b, [x for x in calls if x["block"] == b])
    readers = {b: (ans[b], "finish", ("V", "T", "L") if b == "E1" else ("V", "T")) for b in ans}
    small = []
    for arg in sys.argv[7:]:
        name, paths = arg.split("=", 1)
        readers[name] = ({r["id"]: r for p in paths.split(",") for r in S.load(p)}, "tuned_finish", ("V", "T"))
        small.append(name)
    right, read, out = {}, {}, {}
    for name, (a, fin, tags) in readers.items():
        o, read[name], right[name] = {}, {}, {}
        for t in tags:
            for x in sets[t]:
                r = a.get(x["id"])
                read[name][x["id"]] = Q.read_item(x, r, fin, {"budget", None})[0]
                right[name][x["id"]] = bool(r) and S.atoms_of(r["tuned"]) == S.gold_atoms(x["meta"]["facts"])
            k, n = sum(right[name][x["id"]] for x in sets[t]), len(sets[t])
            o[t] = {"n": n, "facts_exact": k, "interval_95": [round(v * n, 1) for v in K.clopper_pearson(k, n)],
                    "right_verdicts": sum(K.arm2(pkg, x["meta"]["gold"], a.get(x["id"]) or {"tuned_finish": "budget"})[0] for x in sets[t]),
                    "sentences": sum(len(read[name][x["id"]]) for x in sets[t]),
                    "classes_by_kind": Q.table([s for x in sets[t] for s in read[name][x["id"]]], 1)}
        out[name] = o
    ids = [x["id"] for t in "VT" for x in sets[t]]
    total = Counter(s[2] for i in ids for s in read["E1"][i])
    wrong = {n: Counter(s[2] for i in ids for s in read[n][i] if s[0] not in Q.FINE) for n in readers}
    hard = sorted(t for t, n in total.items() if n >= 5 and 2 * wrong["E1"][t] >= n)
    counts = {b: {t: out[b][t]["facts_exact"] for t in readers[b][2]} for b in ans}
    res = {"decision": {"reading": decide(counts), "counts": counts, "bar": BAR, "half": HALF}, "void_attempts": void, "readers": out,
           "E1_against_E2": {"items": len(ids),
                             "other_facts": sum(S.atoms_of(ans["E1"][i]["tuned"]) != S.atoms_of(ans["E2"][i]["tuned"]) for i in ids),
                             "right_only_E1": sum(right["E1"][i] and not right["E2"][i] for i in ids),
                             "right_only_E2": sum(right["E2"][i] and not right["E1"][i] for i in ids)},
           "E1_against_P": {"right_only_E1": sum(right["E1"][i] and not right["P"][i] for i in ids),
                            "right_only_P": sum(right["P"][i] and not right["E1"][i] for i in ids)},
           "wordings_misread_by_E1": [{"wording": t, "sentences": total[t], "wrong": {n: wrong[n][t] for n in readers}} for t in hard]}
    print(json.dumps(res, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
