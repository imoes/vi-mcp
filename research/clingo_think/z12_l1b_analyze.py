"""PREREG_CT_Z12_L1B §6: the headroom gate and the stage-1 verdict. The coordinator recounts with its own code before either is read here.
  gate TEST GRP_S0 GRP_S1 GRP_S2                     eval files of the existing GR-P adapters on testL1B
  stage1 TEST PP PR GRP_GATE_S0 GRP_FULL_S0          GR-P+, GR-Pr, GR-P (gate file), GR-P (lever 1's eval.json, for the guards); all seed 0"""
import json
import sys

import numpy as np

DRAWS, SEED = 100000, 20261208


def load(p, name="testL1B"):
    return {r["id"]: r for r in json.load(open(p, encoding="utf-8"))["sets"][name]["items"]}


def by_wording(test, recs, key="none"):
    """wording -> [right, items]"""
    assert set(recs) == set(test)
    out = {}
    for i, it in test.items():
        c = out.setdefault(tuple(it["l1b"]), [0, 0]); c[0] += bool(recs[i][key]); c[1] += 1
    return out


def flip(a, b):
    """two-sided sign-flip test over wordings of the difference of shares right (a minus b) -> mean difference, p"""
    d = np.array([a[w][0] / a[w][1] - b[w][0] / b[w][1] for w in sorted(a)])
    rng, hit, n = np.random.default_rng(SEED), 0, 0
    while n < DRAWS:
        s = rng.choice([-1.0, 1.0], size=(5000, len(d)))
        hit += int((np.abs(s @ d) >= abs(d.sum()) - 1e-9).sum()); n += 5000
    return float(d.mean()), (hit + 1) / (n + 1)


def failures(c):
    return sum(n - k for k, n in c.values())


def stage1(pp, pr):
    """pp, pr: wording -> [right, items]"""
    mean, p = flip(pp, pr)
    fp, fr = failures(pp), failures(pr)
    ok = p < 0.05 and mean > 0 and 3 * (fr - fp) >= fr
    return {"failures GR-P+ / GR-Pr": [fp, fr], "share of failures removed": round(1 - fp / fr, 3) if fr else None, "mean difference": round(mean, 4),
            "p (sign-flip over wordings)": p, "stage 1": "passes" if ok else "ends the lever"}


def slots(c):
    return {s: f"{sum(k for (t, _), (k, _) in c.items() if t == s)}/{sum(n for (t, _), (_, n) in c.items() if t == s)}" for s in dict.fromkeys(t for t, _ in c)}


def share(p, name, key):
    r = load(p, name); return sum(bool(x[key]) for x in r.values()), len(r)


def main():
    test = {(j := json.loads(x))["id"]: j for x in open(sys.argv[2], encoding="utf-8")}
    if sys.argv[1] == "gate":
        fails = [failures(by_wording(test, load(p))) for p in sys.argv[3:6]]
        low = sum(f < 0.05 * len(test) for f in fails)
        out = {"first-try failures per seed": fails, "of": len(test), "gate": "STOP: too little left" if low >= 2 else "goes on"}
    else:
        pp_f, pr_f, gate_f, full_f = sys.argv[3:7]
        pp, pr, gp = (by_wording(test, load(p)) for p in (pp_f, pr_f, gate_f))
        c1 = {s: share(full_f, s, "info") for s in ("testD7F4", "testD7")}
        guards = {}
        for tag, f in (("GR-P+", pp_f), ("GR-Pr", pr_f)):
            t7 = share(f, "testT7", "none")
            g = {"testT7 first try": t7, "held testT7": t7[0] >= 0.95 * t7[1]}
            for s, (k0, n0) in c1.items():
                k, n = share(f, s, "info"); g[f"{s} C1"] = [k, n, f"GR-P {k0}"]; g[f"held {s}"] = k / n >= k0 / n0 - 0.02
            guards[tag] = g
        m, p = flip(pr, gp)
        out = {**stage1(pp, pr), "first try per slot": {"GR-P+": slots(pp), "GR-Pr": slots(pr), "GR-P": slots(gp)},
               "C1 on testL1B": {t: share(f, "testL1B", "info") for t, f in (("GR-P+", pp_f), ("GR-Pr", pr_f), ("GR-P", gate_f))}, "guards": guards,
               "retraining alone, GR-Pr against GR-P": {"mean difference": round(m, 4), "p": p, "failures": [failures(pr), failures(gp)],
                                                        "at least as large as GR-P+ against GR-Pr": abs(failures(pr) - failures(gp)) >= failures(pr) - failures(pp)},
               "A2 wordings (testD7F4W), C1, not evidence": {t: share(f, "testD7F4W", "info") for t, f in (("GR-P+", pp_f), ("GR-Pr", pr_f))},
               "per wording [GR-P+, GR-Pr, GR-P right of items]": {f"{s}:{i}": [pp[s, i][0], pr[s, i][0], gp[s, i][0], pp[s, i][1]] for s, i in pp}}
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
