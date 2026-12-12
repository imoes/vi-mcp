"""qread3 stage 1 scorer (PREREG_qread3). No model, no timings in the output.

usage: score_qread3.py PKG_1_2_0.py EVAL_V EVAL_T EVAL_M I5_P CALLS.jsonl OUT_DIR QREAD2_E1.jsonl I5_P_ANSWERS_RUN35.jsonl [NAME=READER_M.jsonl ...]
NAME: stored answers of 0.6B readers on M, shown beside Qwen4.

Decides: facts_exact on M (the facts equal the gold's, copies not removed), of 320. Control: the same on C, of 160.
Beside it: right verdicts (arm 2: kollektiv 1.2.0 on the facts read); per sentence of M by its number of facts; R against M; F against M on
the same 160 worlds (exact McNemar); C against qread2's E1 on the same items; P: right verdicts (I5's measure and gate) and lines.
Replies without the grammar (F) are read like the 0.6B readers': the facts before "Statements:".
Refusals: 2 clingo missing; 3 an input's sha256 differs from its pin; 4 M or C has no complete attempt, or a complete attempt does not
answer its calls; 5 I5's stored answers do not give the known 45 of 600."""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "qread2"), str(HERE.parent / "kit41" / "qread")]
try:
    import clingo  # noqa: F401
except ImportError:
    sys.stderr.write("refused: clingo cannot be imported\n")
    sys.exit(2)
import score_qread as Q  # noqa: E402
from make_qread3 import pattern  # noqa: E402
from run_qread3 import ATTEMPTS, BLOCKS, NEEDED  # noqa: E402
from run_qread2 import complete  # noqa: E402

S, P, K = Q.S, Q.P, Q.P.K
READS, HALF, CONTROL, GATE = 272, 160, 136, 580
KNOWN_I5 = 45
PINS = {"pkg": "e5e6a546b87f30e71899c1db03bcef7ab7a127298d7f58a9ee31161a623621d9",
        "V": "2790620e3d485c40b6cfda1656a093d14fdac72e750bd326af392144f25fab79", "T": "baf289d22f35b3358f86b25e72521de44fcff4ad389d262cdcf19394da8e1c1f",
        "M": "a68a04a9e992ff0258a90cefa55e79066855a6f2dfe04065d2804c1b9017bd6b", "P": "ee92eac8f61ef525be3c228640377c58c9fbc7d892a0bad0e0351a4029ecfb33",
        "calls": "8430d318c90313d9cbc64450f5472384e5c9681ed3c6bb4345df042cd7c4a643",
        "qread2": "c5b494714fa2f6add855ef5d75ebf05e66810465b9b216098a07abf6a8c6eeeb",
        "run35": "3cc9662a4843559b763b07f6bd42f37deccd47e5f3b89e7c663b101e76439cce"}


def decide(m, c, p=None, f_only=None, m_only=None):
    """m: exact items of M (320), c: of C (160), p: right verdicts of P (600) or None, f_only/m_only: discordant items of F against M or None"""
    if m >= READS:
        r = "reads several facts per sentence"
    elif c < CONTROL:
        r = "prompt fault"
    else:
        r = "partly" if m >= HALF else "fails"
    if f_only is None:
        g = "not measured"
    else:
        g = "suspect" if f_only > m_only and K.mcnemar(f_only, m_only) < 0.05 else "not shown to hurt"
    return {"reading": r, "grammar": g, "free_wording": "not measured" if p is None else "gate reached" if p >= GATE else "gate missed"}


def refuse(code, why):
    sys.stderr.write(f"refused: {why}\n")
    sys.exit(code)


def pinned(key, path):
    got = hashlib.sha256(Path(path).read_bytes()).hexdigest()
    if got != PINS[key]:
        refuse(3, f"{key} is {got[:8]}, pinned {PINS[key][:8]}")
    return path


def block(out, name, calls):
    """({id: row} or None, reasons of the void attempts)"""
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
        if [(r["set"], r["id"]) for r in rows] != [(x["set"], x["id"]) for x in calls] or any(r["finish"] != "stop" for r in rows) \
                or any(x["grammar"] and not re.fullmatch(pattern(x["sentences"]), r["tuned"]) for x, r in zip(calls, rows)):
            refuse(4, f"{p.name} does not answer the calls")
        return {r["id"]: r for r in rows}, void
    if name in NEEDED:
        refuse(4, f"block {name} has no complete attempt")
    return None, void


def exact(x, r):
    return bool(r) and S.atoms_of(r["tuned"]) == S.gold_atoms(x["meta"]["facts"])


def verdict(pkg, x, r):
    return K.arm2(pkg, x["meta"]["gold"], r or {"tuned_finish": "budget"})[0]


def count(pkg, items, a):
    n, k = len(items), sum(exact(x, a.get(x["id"])) for x in items)
    return {"n": n, "facts_exact": k, "interval_95": [round(v * n, 1) for v in K.clopper_pearson(k, n)],
            "right_verdicts": sum(verdict(pkg, x, a.get(x["id"])) for x in items)}


def by_facts(items, a):
    """sentences of M by how many facts they state: all facts right and no other on the line; facts left out; facts too many"""
    out = {}
    for x in items:
        lines = P.block_lines((a.get(x["id"]) or {}).get("tuned", ""))
        for i, z in enumerate(x["meta"]["sentences"], 1):
            gold, got = Counter(re.sub(r"\s", "", f) for f in z["facts"]), lines.get(i, Counter())
            o = out.setdefault(str(len(z["facts"])), Counter())
            o.update({"sentences": 1, "right": int(got == gold), "facts": sum(gold.values()), "facts_left_out": sum((gold - got).values()),
                      "facts_too_many": sum((got - gold).values())})
    return {k: dict(v) for k, v in sorted(out.items())}


def lines_of_p(items, a):
    out = Counter()
    for x in items:
        lines = P.block_lines(a[x["id"]]["tuned"])
        for i, g in enumerate(x["meta"]["fact_lines"], 1):
            g = re.sub(r"\s", "", g)
            gold, got = Counter() if g == "unknown" else Counter([g]), lines.get(i, Counter())
            name = g.split("(")[0]
            out[f"{name}: " + ("right" if got == gold else "nothing read" if not got else "wrong")] += 1
    return dict(sorted(out.items()))


def main():
    pkg = S.K36.load_pkg(pinned("pkg", sys.argv[1]))
    V, T, M, Pp = (S.load(pinned(k, p)) for k, p in zip("VTMP", sys.argv[2:6]))
    calls = list(S.load(pinned("calls", sys.argv[6])))
    run35 = {r["id"]: r for r in S.load(pinned("run35", sys.argv[9]))}
    old = sum(verdict(pkg, x, run35.get(x["id"])) for x in Pp)
    if old != KNOWN_I5:
        refuse(5, f"I5's stored answers give {old} of 600, known {KNOWN_I5}")
    ans, void = {}, {}
    for b in BLOCKS:
        ans[b], void[b] = block(Path(sys.argv[7]), b, [x for x in calls if x["block"] == b])
    item = {x["id"]: x for x in V + T + M + Pp}
    of = {b: [item[x["id"]] for x in calls if x["block"] == b] for b in BLOCKS}
    e1 = {r["id"]: r for r in S.load(pinned("qread2", sys.argv[8])) if r["kind"] == "answer"}
    out = {b: count(pkg, of[b], ans[b]) for b in BLOCKS if ans[b]}
    out["M"]["by_facts_per_sentence"] = by_facts(of["M"], ans["M"])
    half = of["F"]
    f_only = m_only = None
    if ans["F"]:
        pairs = [(exact(x, ans["F"][x["id"]]), exact(x, ans["M"][x["id"]])) for x in half]
        f_only, m_only = sum(a and not b for a, b in pairs), sum(b and not a for a, b in pairs)
        out["F"] |= {"with_grammar_same_items": sum(b for _, b in pairs), "only_without": f_only, "only_with": m_only, "p": K.mcnemar(f_only, m_only),
                     "by_facts_per_sentence": by_facts(half, ans["F"])}
    if ans["R"]:
        out["R"]["other_facts_than_M"] = sum(S.atoms_of(ans["R"][x["id"]]["tuned"]) != S.atoms_of(ans["M"][x["id"]]["tuned"]) for x in of["R"])
    out["C"] |= {"qread2_E1_same_items": sum(exact(x, e1[x["id"]]) for x in of["C"])}
    worlds = {x["meta"]["world"] for x in of["C"]}
    out["C"]["M_same_worlds"] = sum(exact(x, ans["M"][x["id"]]) for x in M if x["meta"]["world"] in worlds)
    if ans["P"]:
        k = out["P"]["right_verdicts"]
        out["P"] |= {"lines": lines_of_p(of["P"], ans["P"]), "gate": GATE,
                     "verdict_lower_95_one_sided": K.clopper_pearson(k, len(Pp), 0.1)[0]}
    small = {}
    for arg in sys.argv[10:]:
        name, path = arg.split("=", 1)
        a = {r["id"]: r for r in S.load(path)}
        small[name] = count(pkg, M, a) | {"by_facts_per_sentence": by_facts(M, a)}
    res = {"decision": decide(out["M"]["facts_exact"], out["C"]["facts_exact"], out["P"]["right_verdicts"] if ans["P"] else None, f_only, m_only)
           | {"M": out["M"]["facts_exact"], "C": out["C"]["facts_exact"], "bars": {"M reads": READS, "M half": HALF, "C": CONTROL, "P": GATE}},
           "blocks": out, "void_attempts": void, "small_readers_on_M": small}
    print(json.dumps(res, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
