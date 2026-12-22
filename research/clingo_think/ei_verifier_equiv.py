"""PREREG_CT_EI freeze check: PersistentVerifier (used on the 3060 between EI rounds) gives the same verdict as verify() on every
program of the P3 stage A outputs (300 questions x 9 programs x 2 seeds), and how fast it is.
usage: ei_verifier_equiv.py QUESTIONS.jsonl OUT1.jsonl [OUT2.jsonl ...] -> JSON on stdout"""
import json
import sys
import time

import ei_verifier as V


def main():
    items = {(j := json.loads(x))["id"]: j for x in open(sys.argv[1], encoding="utf-8")}
    n = same = acc = 0
    t_v = t_p = 0.0
    diffs = []
    with V.PersistentVerifier() as pv:
        for path in sys.argv[2:]:
            for line in open(path, encoding="utf-8"):
                rec = json.loads(line)
                it = items[rec["id"]]
                for s in [rec["greedy"]] + rec["samples"]:
                    t0 = time.time(); a = V.verify(it, s["text"]); t1 = time.time(); b = pv.verify(it, s["text"]); t2 = time.time()
                    t_v += t1 - t0; t_p += t2 - t1
                    n += 1; same += a == b; acc += a["accept"]
                    if a != b and len(diffs) < 5:
                        diffs.append({"id": rec["id"], "verify": a, "persistent": b})
        restarts = pv.restarts
    print(json.dumps({"engine": V.check_engine(), "programs": n, "same_verdict": same, "accepted": acc, "diffs": diffs,
                      "restarts": restarts, "seconds_verify": round(t_v, 1), "seconds_persistent": round(t_p, 1)}, indent=1))


if __name__ == "__main__":
    main()
