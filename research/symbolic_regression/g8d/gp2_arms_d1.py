"""G8d-1 arms on top of the frozen gp2_arms.py (U and O1 unchanged there). New policies choose (operator, rule index) of every mutate()
call; the inner choices (which literal, variable, constant) stay gp2's random draws in every arm (self-review 1 #2).
  P   static prior: (op, i) drawn with weight prior[op] (share of improving edits per operator on the development data), i uniform
  C   conditioned: every candidate (op, i) of the program being mutated is scored by the frozen SF model (train_c.py); (op, i) drawn
      with weight = predicted probability
  Cs  control: C's scores permuted within the decision (same values, assigned to random candidates) — same score distribution, no
      link to the edit (self-review 1 #5)
Every policy: with probability EPS = 0.2 a uniform (op, i) instead (gp2's own draw distribution). The parent's behaviour features
(F0: per-world TP/FP/FN on the current training worlds) come from an uncounted solver call cached per program — the same numbers the
search's own evaluation produces (plan: F0 is free); the structure features cost nothing.
usage: gp2_arms_d1.py TASK SEED OUT --policy P|C|Cs|U|O1 --model C.pkl --tasks-module DIR [--budget 15000]"""
import argparse
import importlib.util
import json
import pickle
import random
import sys
import time

sys.path.insert(0, __import__("os").environ.get("GP2U_SCRATCH", "GP2U_SCRATCH") + "/insight/g8d")
EPS = 0.2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task"); ap.add_argument("seed", type=int); ap.add_argument("out")
    ap.add_argument("--policy", required=True, choices=["U", "O1", "P", "C", "Cs"])
    ap.add_argument("--model", default=None); ap.add_argument("--tasks-module", required=True)
    ap.add_argument("--budget", type=int, default=15000)
    o = ap.parse_args()
    import gp2_arms as A  # noqa: E402 — frozen; imports gp2 and the development blind_tasks
    import g8d0 as G  # noqa: E402
    gp = A.gp
    T = importlib.util.spec_from_file_location("blind_tasks_test", o.tasks_module + "/blind_tasks.py")
    mod = importlib.util.module_from_spec(T); T.loader.exec_module(mod)
    gp.T = mod; A.arms2.gp.T = mod  # the search sees only the test tasks
    M = pickle.load(open(o.model, "rb")) if o.policy in ("P", "C", "Cs") else None

    class D1Search(A.LoggedSearch):
        def stats(self, prog):
            k = gp.render(prog)
            n = len(self.t.train)  # training worlds grow with counterexamples: recompute when they did
            if k not in self.f0_cache or self.f0_cache[k][0] != n:
                self.f0_cache[k] = (n, G.score(k, self.t.train, self.t.gold, self.t.answers, {}))
            return self.f0_cache[k][1]  # None = unscorable: features() then has no behaviour part

        def choose(self, prog, rnd):
            n = len(prog)
            if rnd.random() < EPS:
                return rnd.choice(G.OPS), rnd.randrange(n)
            if self.policy == "P":
                ops = G.OPS; w = [M["prior"][x] for x in ops]
                return rnd.choices(ops, weights=w, k=1)[0], rnd.randrange(n)
            cands = [(op, i) for op in G.OPS for i in range(n)]
            parent = G.parse(gp.render(prog))
            sp = self.stats(prog)
            X = M["vec"].transform(G.features({"ops": [[op, i]]}, parent, sp)["SF"] for op, i in cands)
            p = list(M["clf"].predict_proba(X)[:, 1])
            if self.policy == "Cs":
                rnd.shuffle(p)
            self.decisions += 1
            return rnd.choices(cands, weights=[max(x, 1e-9) for x in p], k=1)[0]

        def mutate_child(self, child, parent):
            if self.policy in ("U", "O1"):
                return super().mutate_child(child, parent)
            return A.mutate(child, self.gen, self.rnd, choose=self.choose if child else None)

    task = gp.Task(o.task, o.seed)
    stem = f"{o.out}/{o.task}_{o.seed}_{o.policy}"
    search = D1Search(task, o.seed, o.budget, after_solve=0, on_first=lambda rec: None)
    search.log = []; search.policy = o.policy; search.f0_cache = {}; search.decisions = 0
    rnd = random.Random(f"start:{o.task}:Z:{o.seed}")  # start set independent of the policy (plan: start RNG without the arm name)
    t0 = time.time()
    A.arms2.REWIRE_KEPT.update(rules=0, unchanged=0)
    pop, st = A.arms2.start(task, search, "Z", rnd, A.arms2.library())
    first_in_start = bool(search.solutions)
    search.budget = st["start_evals"] + o.budget
    search.start = pop
    res = search.run() if not first_in_start else {"solved": True, "evals": search.evals, "solutions": list(search.solutions.values())}
    firsts = sorted(search.solutions.values(), key=lambda x: x["evals"])
    res.update({"task": o.task, "seed": o.seed, "policy": o.policy, "budget": o.budget, "start": st, "first_in_start": first_in_start,
                "first_solution": firsts[0] if firsts else None,
                "search_cost": (firsts[0]["evals"] - st["start_evals"]) if firsts and not first_in_start else None,
                "seconds_total": round(time.time() - t0, 1), "decisions": search.decisions,
                "oracle_hits": getattr(search, "oracle_hits", 0)})
    json.dump(res, open(stem + ".json", "w"), indent=1, default=str)
    print(json.dumps({k: res[k] for k in ("task", "seed", "policy", "solved", "first_in_start", "search_cost", "seconds_total")}))


if __name__ == "__main__":
    main()
