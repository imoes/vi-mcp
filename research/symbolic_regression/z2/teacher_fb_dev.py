"""DEVELOPMENT (g8h is development material; decides nothing): the teacher with failure feedback, at Z2's matched call budget.

Per (task, seed), 8 positions, each one counted evaluation as in Z2:
  positions 1, 3, 5, 7 = the teacher's fresh samples j = 0, 2, 4, 6 of an EXISTING run (rows of FRESH.jsonl, the same sampling
                         seeds; reused, no new call);
  positions 2, 4, 6, 8 = one repair call of the fresh sample just before it (Olausson et al. ICLR 2024 §4.1: one repair per initial
                         sample is the best split), sampling seed 100000*s + 1000*j + 7 with j = 1, 3, 5, 7.
The value is the first verified position. The matched control is FRESH.jsonl's own first 8 samples (arm T).
Repair prompt (Hypothesis Search, Wang et al. ICLR 2024, Alg. 1: failing input, expected and actual output): T1's arm-N prompt as
the user turn, the failed program as the assistant turn, then one user turn naming the first failing world:
  - a training world (shown in the prompt by its number) with the expected answers, the program's answers, missing and extra atoms;
  - if the program is exact on every training world, the first failing verification or stress world, with its facts (the
    counterexample rule binder-G2 and gp2 use: a failing world joins the training worlds);
  - if the program does not run, that fact.
Thinking off, temperature 0.7, top_k 40, no max_tokens (house rule). Operating rules as teacher_z2.py: a request starts only inside
--window, 1 in flight, GET /slots must show no slot processing (fail-closed), the model list is logged at start, the plumbing gate
(9 of the first 10 requests of a start answered with rules extracted; plumbing only, as PREREG_Z2_HY amendment 2 — the first
version also counted does_not_translate_or_solve and stopped the run at 08:26:34Z on 2026-12-04 after 10 calls) stops the run. Rows are appended at once; a rerun resumes.
Hard limits: --stop HH:MM (UTC; no request starts at or after it, the run exits and logs the reason) and --max-calls (repair calls,
resumed rows included).
usage: teacher_fb_dev.py TASKS_PY FRESH.jsonl OUT.jsonl --url CHAT_URL --tasks a,b,c [--seeds 0-9] [--window HH:MM-HH:MM]
       [--stop 15:00] [--max-calls 440]
       (URL from the local notes; never committed)
"""
import argparse
import json
import os
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
SR = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(SR, "t1"))
sys.path.insert(0, HERE)
import teacher as T1  # noqa: E402
from teacher_z2 import in_window, slots_free  # noqa: E402

gp, B = T1.gp, T1.B
K = 8


def first_failure(task, program):
    """(kind, index, world_text, expected, got) of the first failing world; kind in train / verify / stress / no_run."""
    for i, (w, g) in enumerate(zip(task.train, task.gold)):
        got = gp.E.answers(program, w, task.answers)
        if got is None:
            return ("no_run", i, w, g, None)
        if got != g:
            return ("train", i, w, g, got)
    for kind, ws, gs in (("verify", task.verify, task.verify_gold), ("stress", task.stress, task.stress_gold)):
        for i, (w, g) in enumerate(zip(ws, gs)):
            got = gp.E.answers(program, w, task.answers)
            if got != g:
                return (kind, i, w, g, got)
    return None


def fmt(atoms):
    return ", ".join(sorted(atoms)) if atoms else "none"


def feedback(task, program):
    ff = first_failure(task, program) if program else ("no_rules", 0, "", frozenset(), None)
    kind, i, w, g, got = ff
    if kind == "no_rules":
        return kind, "Your answer contained no rule. Write the program: only the rules, one per line, nothing else."
    if kind == "no_run":
        return kind, ("Your program could not be run on the worlds (it does not translate, is unsafe, or has no unique answer). "
                      "Write a corrected program. Output only the rules, one per line, nothing else.")
    if kind == "train":
        head = f"Your program is wrong on World {i + 1}."
    else:
        facts = "\n".join(f"  {f}" for f in w.splitlines() if f.strip())
        head = f"Your program is right on all worlds above but wrong on this further world of the same kind:\n{facts}"
    body = (f"\nExpected answers: {fmt(g)}\nYour program's answers: {fmt(got)}\nMissing: {fmt(g - got)}\nWrong extra: {fmt(got - g)}\n"
            "Write a corrected program that is right on every world. Output only the rules, one per line, nothing else.")
    return kind, head + body


def call_chat(url, messages, seed):
    body = {"messages": messages, "temperature": 0.7, "top_k": 40, "seed": seed, "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=3600) as r:
        d = json.load(r)
    m = d["choices"][0]["message"]
    return {"content": m.get("content"), "usage": d.get("usage"), "finish_reason": d["choices"][0].get("finish_reason"),
            "latency_s": round(time.time() - t0, 2)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tasks_py"); ap.add_argument("fresh"); ap.add_argument("out"); ap.add_argument("--url", required=True)
    ap.add_argument("--tasks", required=True); ap.add_argument("--seeds", default="0-9"); ap.add_argument("--window", default="07:00-15:00")
    ap.add_argument("--stop", default="15:00", help="UTC HH:MM: no request starts at or after it; the run exits")
    ap.add_argument("--max-calls", type=int, default=440, help="hard cap on repair calls of this run (resumed rows count)")
    a = ap.parse_args()
    lo, hi = (int(x) for x in a.seeds.split("-"))
    gp.T = B.load_tasks(a.tasks_py); gp.E.TIMEOUT = 10.0
    fresh = {}
    for line in open(a.fresh):
        r = json.loads(line); fresh[(r["task"], r["seed"], r["sample"])] = r
    done = {}
    if os.path.exists(a.out):
        for line in open(a.out):
            r = json.loads(line); done[(r["task"], r["seed"], r["position"])] = r
    log = lambda d: print(json.dumps(dict(d, time_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))), flush=True)  # noqa: E731
    try:
        with urllib.request.urlopen(a.url.split("/v1/")[0] + "/v1/models", timeout=30) as r:
            log({"event": "models", "models": [m.get("id") for m in json.load(r).get("data", [])]})
    except Exception as e:  # noqa: BLE001
        log({"event": "models_unreadable", "error": repr(e)[:200]})
    first10 = []
    with open(a.out, "a") as f:
        for s in range(lo, hi + 1):
            for n in a.tasks.split(","):
                task = gp.Task(n, s); text = T1.prompt(task, gp.T.TASKS[n], "N")
                for pos in range(1, K + 1):
                    if (n, s, pos) in done:
                        if done[(n, s, pos)].get("verified"):
                            break
                        continue
                    if pos % 2 == 1:  # a reused fresh sample
                        fr = fresh.get((n, s, pos - 1))
                        if fr is None:
                            log({"event": "fresh_missing", "task": n, "seed": s, "sample": pos - 1}); break
                        row = {"task": n, "seed": s, "position": pos, "source": "fresh", "sample": pos - 1,
                               "program": fr.get("program"), "verified": bool(fr.get("verified")), "stage": fr.get("stage")}
                    else:
                        prev = done.get((n, s, pos - 1))
                        kind, fb = feedback(task, prev.get("program"))
                        if sum(1 for r in done.values() if r.get("source") == "repair") >= a.max_calls:
                            log({"event": "hard_stop", "reason": f"--max-calls {a.max_calls} reached"}); return
                        if time.strftime("%H:%M", time.gmtime()) >= a.stop:
                            log({"event": "hard_stop", "reason": f"--stop {a.stop}Z reached (coordinator limit: the model's next user "
                                                                  "starts at 17:00Z)"}); return
                        while not in_window(a.window):
                            log({"event": "outside_window"}); time.sleep(300)
                        while True:
                            ok, why = slots_free(a.url)
                            if ok:
                                break
                            log({"event": "slots_not_free", "why": why}); time.sleep(30)
                        j = pos - 1
                        row = {"task": n, "seed": s, "position": pos, "source": "repair", "of_position": pos - 1,
                               "feedback_kind": kind, "sampling_seed": 100000 * s + 1000 * j + 7,
                               "time_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
                        msgs = [{"role": "user", "content": text}, {"role": "assistant", "content": prev.get("program") or ""},
                                {"role": "user", "content": fb}]
                        try:
                            row.update(call_chat(a.url, msgs, row["sampling_seed"]))
                            row["program"] = T1.extract(row["content"])
                            row.update(T1.check(task, row["program"]))
                        except Exception as e:  # noqa: BLE001 — recorded, counts as an unverified position
                            row.update({"error": repr(e)[:300], "verified": False, "stage": "request_failed"})
                        if len(first10) < 10:
                            first10.append(row.get("stage") not in ("request_failed", "no_rules"))  # plumbing only (as PREREG_Z2_HY amendment 2): an unsafe or non-unique program is a model answer, not a plumbing failure
                            if len(first10) == 10 and sum(first10) < 9:
                                f.write(json.dumps(row) + "\n"); f.flush()
                                log({"event": "plumbing_gate_failed", "ok_of_10": sum(first10)}); sys.exit(3)
                    f.write(json.dumps(row) + "\n"); f.flush(); done[(n, s, pos)] = row
                    log({k: row.get(k) for k in ("task", "seed", "position", "source", "feedback_kind", "stage", "latency_s")})
                    if row.get("verified"):
                        break


if __name__ == "__main__":
    main()
