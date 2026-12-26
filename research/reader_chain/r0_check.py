"""R0 of the reader chain (docs/READER_CHAIN.md §5, revision 2): code equivalence on stored outputs. CPU only, no model call.

usage: r0_check.py DATA_DIR OUT.json

DATA_DIR is the data root with kit42/b2in/kollektiv120.py, qread3s3/{texts,calls,run_4b,run_1p7b,score} and qread3s4/{texts,calls}.
Every input is checked against its pin first (exit 3 if one is not its pin).

1. Scoring. The frozen stage-3 scorer (research/philosophy/qread3s3/score_s3.py, unchanged) runs with exactly one substitution: its
   per-item function score_s2.item is replaced by chain_item, built from this chain's parser and derive_facts. The scorer's whole
   output must be byte-identical to the stored score (sha256 61db115c...). Every item is also scored by the original function, and
   any per-item difference is counted (must be 0).
2. Verdicts. derive_facts on the gold facts of every stage-3 and stage-4 world must give the stored gold verdict (must be 0 misses).
3. Splitter. The frozen copy split_s4.py must be its pin, and split_clauses must give, sentence by sentence, the pieces recorded in the
   stage-4 call file (P blocks); a sentence without P calls must stay whole (must be 0 misses).
OUT.json holds counts and hashes only, never item text. Exit 0 only if all three checks pass; any mismatch: exit 1 (the work stops and
goes to the coordinator before any fix).
"""
import contextlib
import hashlib
import io
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
Q3 = ROOT / "research" / "philosophy" / "qread3s3"
sys.path[:0] = [str(HERE), str(Q3), str(ROOT / "research" / "philosophy" / "qread3s2"), str(ROOT / "research" / "philosophy" / "qread2"),
                str(ROOT / "research" / "philosophy" / "kit40")]
import reader_chain as RC  # noqa: E402

PINS = {
    "kit42/b2in/kollektiv120.py": "e5e6a546b87f30e71899c1db03bcef7ab7a127298d7f58a9ee31161a623621d9",
    "qread3s3/calls/calls_s3.jsonl": "a127728117f34c79b8bf332edfbefde91484570064b38fe9e985c1ae3a919b16",
    "qread3s3/score/score_s3.out": "61db115cb37969cfd7570d1a379da581f2089a7fe9efd8dd75d02031011f2aa5",
    "qread3s3/run_4b/SHA256SUMS": "5c000e068c977a64ab0545795805ad04871f8b194f78707f80f57f085373e3ef",
    "qread3s3/run_1p7b/SHA256SUMS": "397a910855a88b7f5cd3d66210731bf36b681a48578b19d5d3a8e418329dcce1",
}
CODE_PINS = {  # the frozen code R0 runs or copies
    Q3 / "score_s3.py": "4fb081ca",
    Q3 / "s3_common.py": "97e739b9",
    HERE / "split_s4.py": RC.CHAIN["splitter"]["sha256"],
}
LINE1 = re.compile(r"^\[1\]\s*(.*)$", re.M)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def refuse(code, why):
    sys.stderr.write(f"refused: {why}\n")
    sys.exit(code)


def rows(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


def check_pins(data):
    out = {}
    for rel, want in PINS.items():
        got = sha(data / rel)
        if got != want:
            refuse(3, f"{rel} is not its pin")
        out[rel] = got
    for p, want in CODE_PINS.items():
        got = sha(p)
        if not got.startswith(want):
            refuse(3, f"{p.name} is not its pin")
        out[p.name] = got
    # the run files themselves against their SHA256SUMS
    for run in ("run_4b", "run_1p7b"):
        d = data / "qread3s3" / run
        for line in (d / "SHA256SUMS").read_text().splitlines():
            h, name = line.split(maxsplit=1)
            name = name.lstrip("*")
            p = d.parent / name if name.startswith(f"{run}/") else d / name   # entries are written from the parent directory
            if sha(p) != h:
                refuse(3, f"{run}/{name} is not its SHA256SUMS entry")
    return out


# ---------------------------------------------------------------------------------------------------------------- check 1
def check_scoring(data):
    import score_s3 as S3S   # the frozen scorer; its module score_s2 is S3S.SC
    from score_k40 import exact as verdict_exact
    original = S3S.SC.item
    diff = Counter()
    seen = Counter()

    def chain_item(pkg, world, text, ans):
        if ans is None:
            rec = {"answered": False, "exact": False, "right": False}
        else:
            tuned = ans["tuned"]
            got, want = RC.reply_facts(tuned), RC.gold_facts(world["facts"])
            v = RC.derive_facts(got, pkg, void="budget" if ans.get("tuned_finish") == "budget" else None)
            right = v.failure is None and verdict_exact(pkg, world["gold"], v.spoken)
            lines = RC.reply_lines(tuned)
            sent = Counter()
            for i, s in enumerate(text["sentences"], 1):
                g = RC.gold_facts(s["facts"])
                sent[f"{len(g)}:n"] += 1
                sent[f"{len(g)}:right"] += int(lines.get(i, Counter()) == g)
            rec = {"answered": True, "exact": got == want, "right": right, "left_out": sum((want - got).values()),
                   "too_many": sum((got - want).values()), "sentences": dict(sent)}
        ref = original(pkg, world, text, ans)
        seen["items"] += 1
        if rec != ref:
            diff["items"] += 1
            for k in set(rec) | set(ref):
                if rec.get(k) != ref.get(k):
                    diff[f"field:{k}"] += 1
        return rec

    S3S.SC.item = chain_item
    argv = sys.argv
    buf = io.StringIO()
    try:
        sys.argv = ["score_s3.py", str(data / "kit42/b2in/kollektiv120.py"), str(data / "qread3s3/texts"),
                    str(data / "qread3s3/calls/calls_s3.jsonl"), PINS["qread3s3/calls/calls_s3.jsonl"],
                    f"4b={data / 'qread3s3/run_4b'}", f"1p7b={data / 'qread3s3/run_1p7b'}"]
        with contextlib.redirect_stdout(buf):
            S3S.main()
    finally:
        sys.argv = argv
        S3S.SC.item = original
    out = buf.getvalue().encode("utf-8")
    got = hashlib.sha256(out).hexdigest()
    stored = (data / "qread3s3/score/score_s3.out").read_bytes()
    first_diff = next((i for i, (a, b) in enumerate(zip(out, stored)) if a != b), None if len(out) == len(stored) else min(len(out), len(stored)))
    res = json.loads(out)
    return {"output_sha256": got, "stored_sha256": PINS["qread3s3/score/score_s3.out"], "identical": out == stored,
            "first_differing_byte": first_diff, "items_scored": seen["items"], "items_differing_from_original": diff["items"],
            "differing_fields": dict(sorted((k, v) for k, v in diff.items() if k != "items")),
            "cells_4b": {a: {c: x["exact"] for c, x in res["readers"]["4b"]["arms"][a]["cells"].items()} for a in ("A", "S", "V", "C")},
            "E1_4b_exact": {a: res["readers"]["4b"]["E1"][a][a] for a in ("S", "V", "C")},
            "E1_4b_A": res["readers"]["4b"]["E1"]["S"]["A"]}


# ---------------------------------------------------------------------------------------------------------------- check 2
def check_verdicts(data, pkg):
    out = {}
    for stage in ("qread3s3", "qread3s4"):
        n = miss = failed = 0
        for w in rows(data / stage / "texts/worlds.jsonl"):
            v = RC.derive_facts(RC.gold_facts(w["facts"]), pkg)
            n += 1
            if v.failure:
                failed += 1
                miss += 1
            elif json.loads(json.dumps(v.verdict, sort_keys=True)) != w["gold"]:
                miss += 1
        out[stage] = {"worlds": n, "verdict_failed": failed, "misses": miss}
    return out


# ---------------------------------------------------------------------------------------------------------------- check 3
def check_splitter(data):
    recorded = defaultdict(dict)    # (writer, item, sentence) -> {piece number: text}
    counts = {}
    for r in rows(data / "qread3s4/calls/calls_s4.jsonl"):
        if r["block"].split(".")[0] != "P":
            continue
        user = [m["content"] for m in r["messages"] if m["role"] == "user"][-1]
        m = LINE1.search(user)
        key = (r["writer"], r["item"], r["members"][0])
        recorded[key][r["piece"]] = m.group(1).strip() if m else None
        counts[key] = r["pieces"]
    res = {}
    for writer, stage in (("W", "qread3s4"), ("W3", "qread3s3")):
        n = split = whole = miss = 0
        for t in rows(data / stage / "texts/texts_W.jsonl"):
            for i, s in enumerate(t["sentences"], 1):
                got = RC.split_clauses(s["text"])
                key = (writer, t["id"], i)
                if key in recorded:
                    rec = recorded.pop(key)
                    want = [rec.get(k) for k in range(1, counts[key] + 1)]
                    split += 1
                else:
                    want = [s["text"]]
                    whole += 1
                n += 1
                miss += got != want
        res[writer] = {"sentences": n, "split_by_record": split, "whole_by_record": whole, "misses": miss}
    res["recorded_pieces_without_a_text"] = len(recorded)
    return res


def main():
    if len(sys.argv) != 3:
        refuse(2, __doc__)
    data, out_path = Path(sys.argv[1]), Path(sys.argv[2])
    pins = check_pins(data)
    pkg = RC.load_program(data / "kit42/b2in/kollektiv120.py")
    c1 = check_scoring(data)
    c2 = check_verdicts(data, pkg)
    c3 = check_splitter(data)
    ok1 = c1["identical"] and c1["items_differing_from_original"] == 0
    ok2 = all(x["misses"] == 0 for x in c2.values())
    ok3 = all(c3[w]["misses"] == 0 for w in ("W", "W3")) and c3["recorded_pieces_without_a_text"] == 0
    result = {"R0": "PASS" if ok1 and ok2 and ok3 else "FAIL", "chain": RC.CHAIN, "pins": pins,
              "check1_scoring": dict(c1, passed=ok1), "check2_verdicts": dict(c2, passed=ok2), "check3_splitter": dict(c3, passed=ok3)}
    out_path.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"R0": result["R0"], "check1": ok1, "check2": ok2, "check3": ok3}))
    return 0 if result["R0"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
