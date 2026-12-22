"""CT S0 — headroom of an untrained model: does it reason better in prose or by writing clingo (PLAN_CT.md, PREREG_CT_S0.md)?

Arms (one model, the same items, the same total generation budget per item):
- Pcot   prose, thinking off: step-by-step prose after a worked prose example, ending with `answer: <entity>` (same decoding
         mode as the clingo arms; the primary comparison).
- P      prose, thinking on (Qwen3 thinking mode), same ending; secondary, its budget-hit rate is reported.
- C1     clingo loop: thinking off, the model writes a program defining answer/1; clingo runs it (clingo_run.py, separate
         process, timeout, memory limit); if the run is not "exactly one answer", a label-free report goes back (syntax error,
         unsatisfiable, no answer, several answers, several models, timeout) and the model rewrites, up to ROUNDS calls.
         The report never contains the gold answer. The loop stops at the first run with exactly one answer.
- C0     = the first call of C1 (same sample), i.e. one program, one run, no feedback. Not generated separately.
- C1sim  thinking off, the model writes the program and then states `answer: <entity>` itself; scored on the stated answer.
         The program is also run, to separate formalisation errors from simulation errors (PAL §6 analogue).
Every arm sees one worked example in its own format (the same tiny problem), so the format is defined, not guessed.

A generation that reaches its token budget is flagged budget_hit and its arm fails the item (never cut silently).
Each sample is written to OUT as soon as it exists; a restart skips (id, arm, sample) already in OUT.

usage: ct_s0.py ITEMS.jsonl OUT.jsonl --model PATH [--arms P,C1,C1sim] [--samples K] [--limit N] [--threads 4]
       [--budget-total 1536] [--rounds 3] [--greedy]"""
import argparse
import json
import os
import random
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))

C_INSTR = ("Translate the problem into a clingo program (answer set programming): write every fact, every rule, and one rule "
           "`answer(Y) :- ...` for the goal, then `#show answer/1.`. clingo will solve the program. Output only the program.")
SIM_INSTR = ("Translate the problem into a clingo program (answer set programming): write every fact, every rule, and one rule "
             "`answer(Y) :- ...` for the goal, then `#show answer/1.`. Nobody will run the program: after it, write the answer "
             "this program yields on the last line as `answer: <entity>`.")
P_INSTR = ("Solve the problem step by step: write one line per goal literal, saying which rule and which facts give the next "
           "entity. Then write your final answer on the last line as `answer: <entity>`.")


def build_examples():
    """one tiny consistent worked example, derived and checked with clingo at start-up (no hand-made answer)"""
    prob_sym = ("Facts: p1(e1,e3); p1(e3,e2); p2(e2,e4); q1(e4)\nRules:\ns11(X, Y) <= p1(X, Z) & p2(Z, Y)\n"
                "s12(X, Y) <= p1(Y, X)\nGoal: answer(Y) <= s12(e2, X1) & s11(X1, Y)")
    prob_nl = ("Facts:\ne1 is p1 of e3.\ne3 is p1 of e2.\ne2 is p2 of e4.\ne4 is q1.\nRules:\n"
               "X is s11 of Y if X is p1 of Z and Z is p2 of Y for some Z.\nX is s12 of Y if Y is p1 of X.\n"
               "Question: Find the Y such that e2 is s12 of X1 and X1 is s11 of Y, for some X1.")
    program = ("p1(e1,e3). p1(e3,e2). p2(e2,e4). q1(e4).\ns11(X,Y) :- p1(X,Z), p2(Z,Y).\ns12(X,Y) :- p1(Y,X).\n"
               "answer(Y) :- s12(e2,X1), s11(X1,Y).\n#show answer/1.")
    prose = ("s12(e2, X1) holds if p1(X1, e2). The only such fact is p1(e3,e2), so X1 = e3.\n"
             "s11(e3, Y) holds if p1(e3, Z) and p2(Z, Y). p1(e3,e2) gives Z = e2, and p2(e2,e4) gives Y = e4.\n"
             "answer: e4")
    run = run_clingo(program)
    assert run["status"] == "ok" and run["answers"] == ["e4"], run
    return {"sym": prob_sym, "nl": prob_nl, "program": program, "answer": "e4", "prose": prose}


def run_clingo(program, timeout=10.0, mb=2048):
    try:
        p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "clingo_run.py"), "answer", str(mb)], input=program,
                           capture_output=True, text=True, timeout=timeout)
        if p.returncode != 0 or not p.stdout.strip():
            return {"status": "error", "models": 0, "answers": [], "error": (p.stderr.strip().splitlines() or ["crash"])[-1][:300]}
        return json.loads(p.stdout)
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "models": 0, "answers": [], "error": f"no result within {timeout:.0f} s"}


def feedback(run):
    """label-free report of a run, or None if it has exactly one answer in exactly one model (the loop stops)"""
    s = run["status"]
    if s == "error":
        return "clingo error: " + run["error"]
    if s == "timeout":
        return "clingo did not finish (" + run["error"] + "). The program is probably too large or loops."
    if s == "unsat":
        return "clingo: the program has no answer set (UNSATISFIABLE)."
    if run["models"] > 1:
        return "clingo: the program has more than one answer set; a deduction program should have exactly one."
    if not run["answers"]:
        return "clingo: the answer set contains no answer/1 atom."
    if len(run["answers"]) > 1:
        return ("clingo: answer/1 holds for " + ", ".join(run["answers"]) +
                "; the question has exactly one answer.")
    return None


def strip_program(text):
    """the program part of a reply: drop code fences, a trailing `answer:` line and thinking blocks"""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    m = re.search(r"```(?:\w+)?\n(.*?)```", text, re.S)
    if m:
        text = m.group(1)
    return "\n".join(l for l in text.splitlines() if not re.match(r"\s*answer\s*:", l)).strip()


def stated_answer(text):
    m = re.findall(r"answer\s*:\s*`?(e\d+)`?", re.sub(r"<think>.*?</think>", "", text, flags=re.S))
    return m[-1] if m else None


class Model:
    def __init__(self, path, threads, greedy, seed):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        torch.set_num_threads(threads)
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(path)
        self.model = AutoModelForCausalLM.from_pretrained(path, dtype=torch.float32)
        self.model.eval()
        self.greedy = greedy
        self.seed = seed

    def chat(self, messages, think, budget, sample_seed):
        if budget <= 0:
            return "", True, 0, 0.0
        prompt = self.tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True, enable_thinking=think)
        ids = self.tok(prompt, return_tensors="pt").input_ids
        self.torch.manual_seed(sample_seed)
        kw = dict(max_new_tokens=budget, pad_token_id=self.tok.eos_token_id)
        if self.greedy:
            kw.update(do_sample=False)
        elif think:  # Qwen3 model card, thinking mode
            kw.update(do_sample=True, temperature=0.6, top_p=0.95, top_k=20)
        else:        # Qwen3 model card, non-thinking mode
            kw.update(do_sample=True, temperature=0.7, top_p=0.8, top_k=20)
        t0 = time.time()
        with self.torch.no_grad():
            out = self.model.generate(ids, **kw)
        new = out[0, ids.shape[1]:]
        text = self.tok.decode(new, skip_special_tokens=True)
        hit = len(new) >= budget and new[-1].item() != self.tok.eos_token_id
        return text, hit, int(len(new)), time.time() - t0


def run_P(m, item, ex, budget, seed, think=True):
    msgs = [{"role": "user", "content": ex[item["surface"]] + "\n\n" + P_INSTR},
            {"role": "assistant", "content": ex["prose"]},
            {"role": "user", "content": item["problem"] + "\n\n" + P_INSTR}]
    text, hit, n, sec = m.chat(msgs, think, budget, seed)
    ans = None if hit else stated_answer(text)
    return {"final": ans, "correct": ans == item["answer"], "budget_hit": hit, "tokens": n, "sec": round(sec, 1),
            "calls": [{"text": text}]}


def run_C1(m, item, ex, budget, rounds, seed):
    msgs = [{"role": "user", "content": ex[item["surface"]] + "\n\n" + C_INSTR},
            {"role": "assistant", "content": ex["program"]},
            {"role": "user", "content": item["problem"] + "\n\n" + C_INSTR}]
    calls, used, sec, final, hit_any = [], 0, 0.0, None, False
    for r in range(rounds):
        text, hit, n, s = m.chat(msgs, False, budget - used, seed * 100 + r)
        used += n; sec += s
        prog = strip_program(text)
        run = run_clingo(prog) if not hit else {"status": "budget", "models": 0, "answers": [], "error": ""}
        fb = feedback(run) if not hit else "budget"
        calls.append({"text": text, "program": prog, "run": run, "feedback": fb, "budget_hit": hit, "tokens": n})
        if hit:
            hit_any = True
            break
        if fb is None:
            final = run["answers"][0]
            break
        msgs += [{"role": "assistant", "content": text},
                 {"role": "user", "content": fb + " Rewrite the whole program. Output only the program."}]
    c0 = calls[0]
    c0_final = c0["run"]["answers"][0] if (not c0["budget_hit"] and c0["feedback"] is None) else None
    return {"final": final, "correct": final == item["answer"], "budget_hit": hit_any, "tokens": used, "sec": round(sec, 1),
            "rounds_used": len(calls), "C0_final": c0_final, "C0_correct": c0_final == item["answer"], "calls": calls}


def run_C1sim(m, item, ex, budget, seed):
    sim_ex = ex["program"] + "\nanswer: " + ex["answer"]
    msgs = [{"role": "user", "content": ex[item["surface"]] + "\n\n" + SIM_INSTR},
            {"role": "assistant", "content": sim_ex},
            {"role": "user", "content": item["problem"] + "\n\n" + SIM_INSTR}]
    text, hit, n, sec = m.chat(msgs, False, budget, seed)
    ans = None if hit else stated_answer(text)
    prog = strip_program(text)
    run = run_clingo(prog) if not hit else {"status": "budget", "models": 0, "answers": [], "error": ""}
    prog_final = run["answers"][0] if feedback(run) is None and run["status"] == "ok" else None
    return {"final": ans, "correct": ans == item["answer"], "budget_hit": hit, "tokens": n, "sec": round(sec, 1),
            "program_final": prog_final, "program_correct": prog_final == item["answer"], "calls": [{"text": text, "run": run}]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("items"); ap.add_argument("out"); ap.add_argument("--model", required=True)
    ap.add_argument("--arms", default="Pcot,C1,C1sim,P"); ap.add_argument("--samples", type=int, default=1)
    ap.add_argument("--limit", type=int, default=0); ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--budget-total", type=int, default=1536); ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--greedy", action="store_true"); ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--shard", default="0/1", help="i/n: this process takes every n-th item starting at i")
    a = ap.parse_args()
    items = [json.loads(l) for l in open(a.items)]
    si, sn = map(int, a.shard.split("/"))
    items = items[si::sn]
    if a.limit:
        items = items[:a.limit]
    done = set()
    if os.path.exists(a.out):
        for l in open(a.out):
            r = json.loads(l); done.add((r["id"], r["arm"], r["sample"]))
    ex = build_examples()
    m = Model(a.model, a.threads, a.greedy, a.seed)
    arms = a.arms.split(",")
    with open(a.out, "a") as f:
        for it in items:
            for k in range(a.samples):
                for arm in arms:
                    if (it["id"], arm, k) in done:
                        continue
                    seed = random.Random(f"{a.seed}:{it['id']}:{arm}:{k}").randrange(2**31)
                    if arm == "P":
                        res = run_P(m, it, ex, a.budget_total, seed, think=True)
                    elif arm == "Pcot":
                        res = run_P(m, it, ex, a.budget_total, seed, think=False)
                    elif arm == "C1":
                        res = run_C1(m, it, ex, a.budget_total, a.rounds, seed)
                    elif arm == "C1sim":
                        res = run_C1sim(m, it, ex, a.budget_total, seed)
                    else:
                        raise SystemExit(f"unknown arm {arm}")
                    rec = {"id": it["id"], "pair": it["pair"], "depth": it["depth"], "surface": it["surface"], "arm": arm,
                           "sample": k, "greedy": a.greedy, "budget_total": a.budget_total, **res}
                    f.write(json.dumps(rec) + "\n"); f.flush()
                    print(f"{it['id']} {arm} s{k} correct={res['correct']} hit={res['budget_hit']} tok={res['tokens']} "
                          f"{res['sec']}s", flush=True)


if __name__ == "__main__":
    main()
