"""CT S2 (PREREG_CT_S2.md): Qwen3-0.6B + LoRA, arms D, Diter, G, GR on English-only S2 items (s2_data.py), scored for VALIDITY
(s2_score.py). Recipe and training loop: z3q.cmd_train (part B recipe) with activation checkpointing (PREREG_CT_S1B_AMEND1) and
the OOM halving that frees the failed batch first (PREREG_CT_S1B_AMEND3).

commands:
  data   OUT --setting S [--pilot]      items (clingo needed) + training rows per arm + test files + manifest
  audit  --data D                       token lengths, budgets (2 x the longest gold target / line per arm)
  train  --arm A --seed N --data D --out O [--max-steps K]
  eval   --arm A --adapter P --data D --out F [--files f1,f2] [--limit N] [--batch B]
Arms: D (whole derivation), Diter (one step per call, checked by s2_score.check_step, rejected steps answered with "Rejected:"),
G (program), GR (program + repair rows; evaluated "none", "info" (real gold-free report), "perm" (another item's report)).
G is evaluated "none" and "info" (descriptive)."""
import argparse
import gc
import json
import random
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "symbolic_regression" / "z3"))
sys.path.insert(0, str(HERE))
import s2_score as SC  # noqa: E402
import z3q  # noqa: E402
from s1a_common import mask, repair_prompt  # noqa: E402

N_TRAIN, N_TEST, N_PILOT_TEST = 10000, 600, 300
N_REJ, N_REP = 2000, 2000
TESTS = {"testI": ("1,2,3", "train", "main"), "testD5": ("5", "heldout", "main"), "testD7": ("7", "heldout", "main"),
         "testT7": ("7", "train", "main"), "testA5": ("5", "train", "alt")}
PILOT_TESTS = {"pilotD5": ("5", "heldout", "main")}
# A2-cal (unscored step calibration of the small-model arm A2, 28.11.2026): own item seeds, never used for scoring
A2CAL_TESTS = {"calI": ("1,2,3", "train", "main"), "calT7": ("7", "train", "main")}
MAX_CALLS, MAX_REJ, REPAIR_ROUNDS = 40, 2, 2


def rows(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")]


def write(p, rs):
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.writelines(json.dumps(r) + "\n" for r in rs)


def gen_items(seed, n, depths, templates, setting, dist, prefix):
    import s2_data as SD  # noqa: PLC0415  (data building only)
    rnd = random.Random(f"ct-s2:{seed}")
    ds = [int(x) for x in depths.split(",")]
    out = []
    while len(out) < n:
        it = SD.make_item(rnd, ds[len(out) % len(ds)], setting, dist, SD.HELD_OUT if templates == "heldout" else "train",
                          f"{prefix}-{len(out)}")
        if it is not None and SD.clingo_answers(it["G"] + it["facts_prog"]) == [[it["answer"]]]:
            out.append(it)
    return out


def diter_prompt(problem, accepted, rejected=None):
    p = problem + "\nSteps:\n" + "".join(l + "\n" for l in accepted)
    if rejected:
        p += f"Rejected: {rejected[0]} ({rejected[1]})\n"
    return p


def corrupt_step(line, rnd):
    """replace one entity inside the premises of a step line (the conclusion stays)"""
    head, rest = line.split(": ", 1)
    prem, concl = rest.split(" ⇒ ")
    ents = re.findall(r"e\d+", prem)
    if not ents:
        return None
    e = rnd.choice(ents)
    new = rnd.choice([f"e{i}" for i in range(1, 13) if f"e{i}" != e])
    prem2 = re.sub(r"\b" + e + r"\b", new, prem, count=1)
    return f"{head}: {prem2} ⇒ {concl}"


def mutate_program(it, rnd):
    g, R = it["G"], it["rules"]
    T, L1, L2, k = R["T"], R["L1"]["name"], R["L2"]["name"], R["k"]
    other = [q for q in ("q1", "q2", "q3") if q != k]
    lines = g.splitlines()
    ops = [lambda: g.replace(f"{T}(X,Z), {L2}(Z,Y)", f"{T}(X,Z), {L2}(Y,Z)"),
           lambda: "\n".join(l for l in lines if not l.startswith(f"{T}(X,Y) :- {T}(X,Z)")) + "\n",
           lambda: g.replace(f", {k}(Y).", f", {rnd.choice(other)}(Y)."),
           lambda: g.replace(f"{T}(X,Y) :- {L1}(X,Y).", f"{T}(X,Y) :- {L2}(X,Y)."),
           lambda: g.replace(f"{L1}(X,Y) :-", f"s{rnd.randint(10, 98)}(X,Y) :-", 1)]
    for op in rnd.sample(ops, len(ops)):
        m = op()
        if m != g:
            return m
    return None


def cmd_data(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    a2cal = getattr(a, "a2cal", False)
    if a.pilot and a2cal:
        raise SystemExit("--pilot and --a2cal exclude each other")
    tag = "pilot" if a.pilot else ("a2cal" if a2cal else "main")
    pre = {"pilot": "s2-pilot", "a2cal": "s2-a2cal", "main": "s2"}[tag]
    n_test = N_PILOT_TEST if tag != "main" else N_TEST
    train = gen_items(f"{pre}:train", N_TRAIN, "1,2,3", "train", a.setting, "main", "train")
    tests = {"pilot": PILOT_TESTS, "a2cal": A2CAL_TESTS, "main": TESTS}[tag]
    for t, (ds, tp, dist) in tests.items():
        write(out / f"{t}.jsonl", gen_items(f"{pre}:{t}", n_test, ds, tp, a.setting, dist, t))
    rnd = random.Random(f"ct-s2:rows:{tag}")
    arms = {"D": [{"id": it["id"], "prompt": it["problem"], "target": it["D"]} for it in train],
            "G": [{"id": it["id"], "prompt": it["problem"], "target": it["G"]} for it in train]}
    di = []
    for it in train:
        lines = it["D"].splitlines()
        k = rnd.randrange(len(lines))
        di.append({"id": it["id"], "prompt": diter_prompt(it["problem"], lines[:k]), "target": lines[k]})
    clauses_cache = {}
    for it in rnd.sample(train, N_REJ):
        lines = it["D"].splitlines()
        k = rnd.randrange(len(lines) - 1)  # a step line, not the final answer line
        bad = corrupt_step(lines[k], rnd)
        if bad is None:
            continue
        cl = clauses_cache.setdefault(it["id"], SC.gold_clauses(it["G"]))
        facts = {(p, x) for _n, p, x in (SC.lits(f)[0] for f in it["facts"])}
        known = set(facts)
        for l in lines[:k]:
            ok, _w, c = SC.check_step(cl, facts, known, l)
            if ok:
                known.add(c)
        ok, why, _c = SC.check_step(cl, facts, known, bad)
        if ok:
            continue
        di.append({"id": it["id"] + "-rej", "prompt": diter_prompt(it["problem"], lines[:k], (bad, why)), "target": lines[k]})
    arms["Diter"] = di
    rep = []
    for it in rnd.sample(train, N_REP):
        wrong = mutate_program(it, rnd)
        if wrong is None:
            continue
        rep.append({"id": it["id"] + "-rep", "prompt": repair_prompt(it["problem"], mask(wrong, rnd), SC.report(it, wrong)),
                    "target": it["G"]})
    arms["GR"] = arms["G"] + rep
    for arm, rs in arms.items():
        write(out / f"train_{arm}.jsonl", rs)
    write(out / "train_items.jsonl", train)
    man = {"setting": a.setting, "pilot": a.pilot, "a2cal": a2cal, "train": len(train),
           **{f"rows_{k}": len(v) for k, v in arms.items()}, "tests": {t: n_test for t in tests}}
    (out / "manifest.json").write_text(json.dumps(man, indent=1))
    print(json.dumps(man))


def cmd_audit(a):
    from transformers import AutoTokenizer  # noqa: PLC0415
    tok = AutoTokenizer.from_pretrained(z3q.BASE, revision=z3q.REV)
    d = Path(a.data)
    tests = [p for p in sorted(d.glob("test*.jsonl")) + sorted(d.glob("pilot*.jsonl"))]
    ntok = lambda s: len(tok(s, add_special_tokens=False)["input_ids"]) + 1  # noqa: E731
    res = {}
    for arm in ("D", "Diter", "G", "GR"):
        lens, tlen, bad = [], [], 0
        for r in rows(d / f"train_{arm}.jsonl"):
            try:
                f, p = z3q.encode(tok, r); lens.append(len(f)); tlen.append(len(f) - p)
            except AssertionError:
                bad += 1
        if arm == "Diter":
            gold = [ntok(l) for t in tests for r in rows(t) for l in r["D"].splitlines()]
        else:
            gold = [ntok(r["D" if arm == "D" else "G"]) for t in tests for r in rows(t)]
        res[arm] = {"rows": len(lens), "bad": bad, "max_len": max(lens), "max_target_tokens": max(tlen),
                    "max_test_gold_tokens": max(gold), "budget": 2 * max(max(tlen), max(gold))}
    (d / "audit.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res))


def cmd_train(a):
    z3q.train_rows = lambda data, arm: rows(Path(data) / f"train_{arm}.jsonl")
    a.longest_probe = getattr(a, "longest_probe", False)
    base_loader = z3q.tok_and_model

    def tok_and_model_ckpt(*args, **kw):  # PREREG_CT_S1B_AMEND1
        tok, model = base_loader(*args, **kw)
        model.config.use_cache = False
        model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
        return tok, model
    z3q.tok_and_model = tok_and_model_ckpt
    z3q.cmd_train(a)
    import clingo  # noqa: PLC0415
    done = Path(a.out) / "train_done.json"
    d = json.loads(done.read_text(encoding="utf-8")); d["env"]["clingo"] = clingo.__version__
    done.write_text(json.dumps(d), encoding="utf-8")


def flagged(report):
    """gold-free: the program is taken as finished iff the solver gives exactly one answer and no other remark"""
    return not re.fullmatch(r"answer/1 holds for e\d+\.", report)


def cmd_eval(a):
    import torch  # noqa: PLC0415
    tok, model = z3q.tok_and_model(a.adapter); model.eval(); tok.padding_side = "left"
    budget = json.load(open(Path(a.data) / "audit.json"))[a.arm]["budget"]
    end_ids = {tok.eos_token_id, tok.convert_tokens_to_ids("<|im_end|>")}
    splits = []

    def gen_batch(texts):  # PREREG_CT_S1B_AMEND3: recover after the except clause
        x = tok(texts, return_tensors="pt", padding=True, add_special_tokens=False).to("cuda")
        oom = False
        try:
            with torch.no_grad():
                y = model.generate(**x, max_new_tokens=budget, do_sample=False, pad_token_id=tok.pad_token_id)
        except torch.OutOfMemoryError:
            oom = True
        if oom:
            del x; gc.collect(); torch.cuda.empty_cache()
            if len(texts) == 1:
                raise torch.OutOfMemoryError("PREREG_CT_S1B_AMEND3: a batch of 1 does not fit after freeing the failed batch")
            splits.append(len(texts)); h = len(texts) // 2
            return gen_batch(texts[:h]) + gen_batch(texts[h:])
        res_ = []
        for row in y[:, x["input_ids"].shape[1]:]:
            ids = row.tolist()
            res_.append((tok.decode(ids, skip_special_tokens=True).strip(), not (end_ids & set(ids))))
        return res_

    def generate(prompts):
        out = []
        for b in range(0, len(prompts), a.batch):
            out += gen_batch([z3q.render(tok, p) for p in prompts[b:b + a.batch]])
        return out

    files = a.files.split(",") if a.files else sorted(p.stem for p in Path(a.data).glob("test*.jsonl")) + \
        sorted(p.stem for p in Path(a.data).glob("pilot*.jsonl"))
    res = {"args": vars(a), "budget": budget, "sets": {}}
    t0 = time.time()
    for t in files:
        items = rows(Path(a.data) / f"{t}.jsonl")
        if a.limit:
            items = items[:a.limit]
        recs = [{"id": it["id"], "depth": it["depth"], "answer": it["answer"], "n_cand": it["n_candidates"]} for it in items]
        if a.arm == "D":
            for r, it, (text, hit) in zip(recs, items, generate([it["problem"] for it in items])):
                c = SC.check_trace(it, text)
                r.update(gen=text, budget_hit=hit, valid=(not hit) and c["valid"], answer_ok=(not hit) and c["answer_ok"],
                         first_bad=c["first_bad"], steps=c["steps"])
        elif a.arm == "Diter":
            run_diter(items, recs, generate)
        else:
            first = generate([it["problem"] for it in items])
            for r, it, (text, hit) in zip(recs, items, first):
                sem = SC.semantic(it, text) if not hit else {"semantic": False, "answers": [], "status": "budget"}
                rep = SC.report(it, text) if not hit else "budget"
                r.update(gen=text, budget_hit=hit, none=sem["semantic"], answer_ok=sem.get("answers") == [it["answer"]],
                         report=rep)
            conds = () if a.no_repair else (("info", "perm") if a.arm == "GR" else ("info",))
            for cond in conds:
                repair(items, recs, cond, generate, t)
        summ = {}
        for key in ("valid", "none", "info", "perm", "answer_ok"):
            if key in recs[0]:
                summ[key] = sum(1 for r in recs if r.get(key))
        summ["answer_ok_chance_corrected"] = round(sum(((1 if r.get("answer_ok") else 0) - 1 / r["n_cand"]) / (1 - 1 / r["n_cand"])
                                                       for r in recs), 2)
        res["sets"][t] = {"n": len(recs), "solved": summ, "budget_hits": sum(1 for r in recs if r.get("budget_hit")), "items": recs}
        print(a.arm, t, len(recs), summ, flush=True)
    res["seconds"] = round(time.time() - t0, 1); res["env"] = z3q.env_info(); res["oom_splits"] = splits
    import clingo  # noqa: PLC0415
    res["env"]["clingo"] = clingo.__version__
    Path(a.out).write_text(json.dumps(res), encoding="utf-8")


def repair(items, recs, cond, generate, t):
    st = {i: {"prog": r["gen"], "report": r["report"], "calls": 1, "done": r["report"] == "budget" or not flagged(r["report"])}
          for i, r in enumerate(recs)}
    pool = [r["report"] for r in recs if r["report"] != "budget" and flagged(r["report"])]
    for rd in range(1, REPAIR_ROUNDS + 1):
        todo = [i for i, s in st.items() if not s["done"]]
        if not todo:
            break
        prompts = []
        for i in todo:
            s, it = st[i], items[i]
            rep = s["report"]
            if cond == "perm":
                others = [p for p in pool if p != rep] or pool
                rep = random.Random(f"perm:{it['id']}:{rd}").choice(others)
            prompts.append(repair_prompt(it["problem"], mask(s["prog"], random.Random(f"mask:{it['id']}:{rd}")), rep))
        for i, (text, hit) in zip(todo, generate(prompts)):
            s, it = st[i], items[i]
            s["calls"] += 1
            if hit:
                s["done"] = True; s["budget"] = True; continue
            s["prog"] = text
            s["report"] = SC.report(it, text)
            s["done"] = not flagged(s["report"])
    for i, s in st.items():
        recs[i][cond] = (not s.get("budget")) and SC.semantic(items[i], s["prog"])["semantic"]
        recs[i][cond + "_calls"] = s["calls"]


def run_diter(items, recs, generate):
    st = []
    for it in items:
        st.append({"acc": [], "rej": None, "nrej": 0, "calls": 0, "done": False, "final": None,
                   "cl": SC.gold_clauses(it["G"]), "facts": {(p, x) for _n, p, x in (SC.lits(f)[0] for f in it["facts"])}})
        st[-1]["known"] = set(st[-1]["facts"])
    while True:
        act = [i for i, s in enumerate(st) if not s["done"]]
        if not act:
            break
        outs = generate([diter_prompt(items[i]["problem"], st[i]["acc"], st[i]["rej"]) for i in act])
        for i, (text, hit) in zip(act, outs):
            s = st[i]; s["calls"] += 1
            line = text.strip().splitlines()[0].strip() if text.strip() else ""
            if hit or not line:
                s["done"] = True; s["fail"] = "budget" if hit else "empty"; continue
            if line.startswith("answer:"):
                s["final"] = line; s["done"] = True; continue
            ok, why, c = SC.check_step(s["cl"], s["facts"], s["known"], line)
            if ok:
                s["acc"].append(line); s["known"].add(c); s["rej"] = None
            else:
                s["nrej"] += 1; s["rej"] = (line, why)
                if s["nrej"] > MAX_REJ:
                    s["done"] = True; s["fail"] = "rejections"
            if s["calls"] >= MAX_CALLS and not s["done"]:
                s["done"] = True; s["fail"] = "calls"
    for r, it, s in zip(recs, items, st):
        trace = "\n".join(s["acc"] + ([s["final"]] if s["final"] else []))
        c = SC.check_trace(it, trace)
        r.update(gen=trace, valid=c["valid"], answer_ok=c["answer_ok"], calls=s["calls"], rejections=s["nrej"],
                 fail=s.get("fail"), budget_hit=s.get("fail") == "budget")


def main():
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd", required=True)
    d = sp.add_parser("data"); d.add_argument("out"); d.add_argument("--setting", required=True, choices=("easy", "mid", "hard", "c1", "c2", "c3"))
    d.add_argument("--pilot", action="store_true")
    d.add_argument("--a2cal", action="store_true", help="A2 step-calibration items (unscored; own seeds; test files calI, calT7)")
    au = sp.add_parser("audit"); au.add_argument("--data", required=True)
    tr = sp.add_parser("train"); tr.add_argument("--arm", choices=("D", "Diter", "G", "GR"), required=True)
    tr.add_argument("--seed", type=int, required=True); tr.add_argument("--data", required=True); tr.add_argument("--out", required=True)
    tr.add_argument("--max-steps", type=int, default=0); tr.add_argument("--longest-probe", action="store_true")
    ev = sp.add_parser("eval"); ev.add_argument("--arm", choices=("D", "Diter", "G", "GR"), required=True)
    ev.add_argument("--adapter", required=True); ev.add_argument("--data", required=True); ev.add_argument("--out", required=True)
    ev.add_argument("--files", default=""); ev.add_argument("--limit", type=int, default=0); ev.add_argument("--batch", type=int, default=16)
    ev.add_argument("--no-repair", action="store_true", help="first try only (calibration pilot; never for a scored run)")
    a = ap.parse_args()
    {"data": cmd_data, "audit": cmd_audit, "train": cmd_train, "eval": cmd_eval}[a.cmd](a)


if __name__ == "__main__":
    main()
