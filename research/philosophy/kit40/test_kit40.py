"""Tests of build_kit40, score_k40 and phil_answers_k40's block detector (PREREG_kit40), on a toy worlds file written here.
The toy sampler below is a test fixture only: its sentences are never used as items.
usage: test_kit40.py SEED_PKG EVAL34 KIT35_TRAIN KIT35_LOGIC"""
import copy
import json
import random
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_kit40 as B  # noqa: E402
import phil_answers_k40 as A  # noqa: E402
import score_k40 as K  # noqa: E402

PT = K.PT
fails = []


def check(name, cond, detail=""):
    if not cond:
        fails.append(f"{name}: {detail}")


WORD = {"pos": "for", "neg": "against"}


TOY = {"author": "Instance {1} made statement {0}.", "line": "Instance {3} reports evidence {w} {0} from origin {2}.",
       "closed": "Everything about {0} is known.", "peer_offers": "A member says it knows about {0}.",
       "foreign": "Statement {0} came from elsewhere.", "unreviewed": "Statement {0} awaits review.",
       "source": "The {3} source {2} speaks {w} {0}.", "verified": "The passage in {0} about {1} was checked."}


def lit(f):
    return TOY[f[0]].format(*f[1:], w=WORD.get(f[2] if len(f) > 2 else "", ""))


def toy_worlds(seed=99):
    rnd, out, seen = random.Random(seed), [], set()
    fams = [f for f in B.FAMILIES for _ in range(B.PER_FAMILY)]
    rnd.shuffle(fams)
    while len(out) < B.N_WORLDS:
        n = len(out) % 3 + 1
        facts = []
        for s in B.DOM["statement"][:n]:
            facts.append(("author", s, rnd.choice(B.DOM["instance"])))
            for _ in range(rnd.randint(0, 3)):
                facts.append(("line", s, rnd.choice(["pos", "neg"]), rnd.choice(B.DOM["origin"]), rnd.choice(B.DOM["instance"])))
            for p in ("closed", "peer_offers", "foreign"):
                if rnd.random() < 0.5:
                    facts.append((p, s))
            if ("foreign", s) in facts and rnd.random() < 0.6:
                facts.append(("unreviewed", s))
            if rnd.random() < 0.6:
                r = rnd.choice(B.DOM["reference"])
                facts.append(("source", s, rnd.choice(["pos", "neg"]), r, rnd.choice(B.DOM["kind"])))
                if rnd.random() < 0.6:
                    facts.append(("verified", r, s))
        facts = sorted(set(facts))
        key = tuple(facts)
        if key in seen:
            continue
        seen.add(key)
        code = lambda f: f"{f[0]}({','.join(f[1:])})"  # noqa: E731
        lits = [{"text": lit(f), "facts": [code(f)]} for f in facts]
        rnd.shuffle(lits)
        held = [{"text": "Note: " + lit(f), "facts": [code(f)]} for f in facts]
        out.append({"world": len(out), "facts": sorted(code(f) for f in facts), "family": fams[len(out)], "literal": lits, "heldout": held})
    return out


pkg_path, eval34, tr, lg = sys.argv[1:5]
worlds = toy_worlds()
errs, _ = B.check_all(worlds)
check("toy worlds pass", not errs, errs[:5])

# each injected violation is caught
def broken(fn):
    w = copy.deepcopy(worlds)
    fn(w)
    return B.check_all(w)[0]


check("two authors", broken(lambda w: (w[0]["facts"].append("author(s1,z)"), w[0]["facts"].sort())))
check("missing fact in literal", broken(lambda w: w[1]["literal"].pop()))
check("identifier not verbatim", broken(lambda w: w[2]["literal"][0].update(text="Something happened.")))
check("code in text", broken(lambda w: w[3]["heldout"][0].update(text=w[3]["heldout"][0]["text"] + " closed(s1).")))
check("pos as word", broken(lambda w: w[4]["literal"][0].update(text=w[4]["literal"][0]["text"][:-1] + " pos.")))
check("verified without source", broken(lambda w: (w[5]["facts"].append("verified(doc_b,s1)"), w[5]["facts"].sort())))
check("unknown name", broken(lambda w: w[6]["facts"].__setitem__(0, w[6]["facts"][0].replace("s1", "s9"))))
check("family count", broken(lambda w: w[7].update(family="F1" if w[7]["family"] != "F1" else "F2")))
check("duplicate world", broken(lambda w: w.__setitem__(8, dict(copy.deepcopy(w[9]), world=8))))
check("prose with source (…) is not code", not broken(lambda w: None) and not B.CODE.search("A web source (url_a) speaks for s1."))

with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    (d / "w.jsonl").write_text("".join(json.dumps(w) + "\n" for w in worlds))
    env_py = [sys.executable, str(HERE / "build_kit40.py"), pkg_path, eval34, tr, lg, str(d / "w.jsonl"), str(d / "out")]
    r1 = subprocess.run(env_py, capture_output=True, text=True)
    check("build exit 0", r1.returncode == 0, r1.stdout[-500:] + r1.stderr[-1500:])
    b1 = (d / "out/eval_kit40.jsonl").read_bytes() if r1.returncode == 0 else b""
    subprocess.run(env_py, capture_output=True, text=True)
    check("build byte-identical", b1 and b1 == (d / "out/eval_kit40.jsonl").read_bytes())
    items = [json.loads(l) for l in b1.decode().splitlines()]
    check("320 items", len(items) == 320, len(items))
    check("adjacent pairs", all(a["meta"]["world"] == b["meta"]["world"] and {a["meta"]["subset"], b["meta"]["subset"]} == {"L", "H"}
                                for a, b in zip(items[::2], items[1::2])))
    check("gold = solver", all(x["meta"]["gold"] == PT.verdict(K.S.K36.load_pkg(pkg_path), [B.parse(f.replace(" ", "")) for f in
                                                                                          x["meta"]["facts"].splitlines()])
                               for x in items[:20]))
    check("CRLF-free", b"\r" not in b1)
    rep = json.loads((d / "out/report.json").read_text())
    check("blind sample 20 items", sum(1 for _ in open(d / "out/blind_sample.jsonl")) == 20)

    pkg = K.S.K36.load_pkg(pkg_path)

    def facts_block(x):
        fl = [f for f in x["meta"]["facts"].splitlines() if f.strip()]
        return "Facts:\n" + "".join(f"[{i}] {f}\n" for i, f in enumerate(fl, 1)) + "\nStatements: " + \
            ", ".join(x["meta"]["gold"]["subjects"]) + "\n"

    def write(name, rows):
        p = d / name
        p.write_text("".join(json.dumps(r) + "\n" for r in rows))
        return str(p)

    def full_row(x, ok=True, toks=400, wall=20.0, mem=5e9):
        g = copy.deepcopy(x["meta"]["gold"])
        if not ok:  # flip the first statement's value
            s = g["subjects"][0]
            ans = g["answers"].setdefault(s, {})
            ans["value"] = "f" if ans.get("value") != "f" else "t"
        return {"id": x["id"], "set": x["set"], "mode": "full", "tuned": facts_block(x) + "\n" + PT.speak(pkg, g),
                "tuned_finish": "stop", "new_tokens": toks, "gpu_wall_s": wall, "peak_mem_bytes": mem}

    def reader_row(x, ok=True, toks=80, wall=4.0, mem=4.9e9):
        t = facts_block(x).rstrip("\n")
        if not ok:
            t = t.replace("Facts:\n", "Facts:\n[0] author(s9,v)\n[0] line(s9,pos,fam_a,x)\n[0] closed(s9)\n", 1)
        return {"id": x["id"], "set": x["set"], "mode": "reader", "tuned": t, "tuned_finish": "block_end",
                "new_tokens": toks, "gpu_wall_s": wall, "peak_mem_bytes": mem}

    # gold stubs: both arms right everywhere, reader cheap
    runs = []
    for a in K.ADAPTERS:
        runs.append(f"{a}={write(f'f_{a}.jsonl', [full_row(x) for x in items])},{write(f'r_{a}.jsonl', [reader_row(x) for x in items])}")
    rr = subprocess.run([sys.executable, str(HERE / "score_k40.py"), pkg_path, str(d / "out/eval_kit40.jsonl"), str(d / "out/report.json")]
                        + runs, capture_output=True, text=True)
    check("score exit 0", rr.returncode == 0, rr.stderr[-1500:])
    out = json.loads(rr.stdout) if rr.returncode == 0 else {"runs": {}, "decision": {}}
    o = out["runs"].get("run35", {})
    check("arm1 160/160", o.get("L", {}).get("arm1") == "160/160" and o.get("H", {}).get("arm1") == "160/160", o.get("L"))
    check("arm2 160/160", o.get("L", {}).get("arm2") == "160/160", o.get("L"))
    check("facts_exact", o.get("L", {}).get("facts_exact") == "160/160", o.get("L"))
    check("identical block", o.get("H", {}).get("identical_block") == 160, o.get("H"))
    check("token ratio 0.2", abs(o.get("costs", {}).get("token_ratio", {}).get("median", 0) - 0.2) < 1e-9, o.get("costs"))
    dec = out["decision"]
    check("A1 holds", dec.get("A1_literal", "").startswith("holds"), dec)
    check("A2 none", all(v.startswith("no structure effect") for v in dec.get("A2_families", {}).values()), dec)
    check("B1 not decided", all(v.startswith("not decided") for v in dec.get("B1_accuracy", {}).values()), dec)
    check("B2 cheaper", dec.get("B2_cost", "").startswith("reader+solver cheaper"), dec)

    # family F1 breaks the model, the reader+solver repairs H in F1, and the reader becomes expensive in two adapters
    runs = []
    for k, a in enumerate(K.ADAPTERS):
        fr = [full_row(x, ok=not (x["meta"]["subset"] == "H" and x["meta"]["family"] == "F1")) for x in items]
        rd = [reader_row(x, toks=300 if k < 2 else 80) for x in items]
        runs.append(f"{a}={write(f'f2_{a}.jsonl', fr)},{write(f'r2_{a}.jsonl', rd)}")
    rr = subprocess.run([sys.executable, str(HERE / "score_k40.py"), pkg_path, str(d / "out/eval_kit40.jsonl"), str(d / "out/report.json")]
                        + runs, capture_output=True, text=True)
    out = json.loads(rr.stdout) if rr.returncode == 0 else {"runs": {}, "decision": {}}
    dec = out["decision"]
    check("F1 structure effect", dec.get("A2_families", {}).get("F1", "").startswith("structure effect"), dec)
    check("F2 none", dec.get("A2_families", {}).get("F2", "").startswith("no structure effect"), dec)
    check("B1 H better", dec.get("B1_accuracy", {}).get("H", "").startswith("reader+solver more accurate"), dec)
    check("B2 seed-dependent", dec.get("B2_cost", "").startswith("seed-dependent"), dec)

    # wrong reader facts -> arm2 wrong; budget full answers -> arm1 wrong; missing adapter -> incomplete
    runs = []
    for a in K.ADAPTERS[:4]:
        fr = [dict(full_row(x), tuned_finish="budget") if x["meta"]["subset"] == "L" else full_row(x) for x in items]
        rd = [reader_row(x, ok=False) for x in items]
        runs.append(f"{a}={write(f'f3_{a}.jsonl', fr)},{write(f'r3_{a}.jsonl', rd)}")
    rr = subprocess.run([sys.executable, str(HERE / "score_k40.py"), pkg_path, str(d / "out/eval_kit40.jsonl"), str(d / "out/report.json")]
                        + runs, capture_output=True, text=True)
    out = json.loads(rr.stdout) if rr.returncode == 0 else {"runs": {}, "decision": {}}
    o = out["runs"].get("run35", {})
    check("budget -> arm1 0", o.get("L", {}).get("arm1") == "0/160", o.get("L"))
    check("wrong facts -> arm2 0", o.get("H", {}).get("arm2") == "0/160", o.get("H"))
    check("incomplete", out["decision"].get("decision", "").startswith("incomplete"), out["decision"])

# statistics
check("mcnemar 6:0", abs(K.mcnemar(6, 0) - 0.03125) < 1e-12)
check("mcnemar 13:2", abs(K.mcnemar(2, 13) - 0.00738525390625) < 1e-12)
check("holm", K.holm([0.01, 0.04, 0.03, 0.2]) == [0.04, 0.09, 0.09, 0.2], K.holm([0.01, 0.04, 0.03, 0.2]))
lo, hi = K.clopper_pearson(136, 160)
check("clopper-pearson 136/160", 0.78 < lo < 0.80 and 0.89 < hi < 0.91, (lo, hi))

# block detector
det = A.BlockEnd(lambda ids: "".join(ids), stop=True, clock=lambda: 1.0)
seq = list("Facts:\n[1] closed(s1)\n\nStatements: s1\nStatement s1 ...")
stopped = next(i for i in range(1, len(seq) + 1) if det.seen(seq[:i]))
check("reader stops after the Statements line", "".join(seq[:stopped]).endswith("Statements: s1\n"), "".join(seq[:stopped]))
det2 = A.BlockEnd(lambda ids: "".join(ids), stop=False)
check("full mode never stops", not any(det2.seen(seq[:i]) for i in range(1, len(seq) + 1)) and det2.hit_step == stopped)
check("reader_block", A.reader_block("a\nStatements: s1, s2\nrest") == "a\nStatements: s1, s2\n")
check("no block", A.reader_block("Statements: s1") is None and not A.block_end("Statements: s1"))

print("ALL OK" if not fails else "FAIL\n" + "\n".join(fails))
sys.exit(1 if fails else 0)
