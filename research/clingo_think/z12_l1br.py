"""PREREG_CT_Z12_L1BR: lever 1b's repair. New wordings also for filter and union, and no connector word may point to one rule form only.
  test prompt|author|filter|check|build ...   z12_l1b_test.py (with Amendment 1's prompt) for the slots filter and union; seed tag "r"
  pool W OUT URL MODEL                         z12_l1b_pool.py's run for the slots of W/kept.json, with the trigram filter added
  final OUT OLD_POOL POOL                      merge with stage 1's pool, trigram filter, connector rule -> POOL; exit 3 if the rule stops the run
  count POOL                                   the connector count of a pool as it is (nothing is removed)
  data L1_DATA POOL OUT                        OUT/P2/train_GR.jsonl
  verdict L1B L1BR P2 PR PR_BASE GRP_FULL      the registered rule (P2: its eval.json; PR: stage 1's eval.json; PR_BASE: GR-Pr on testL1BR; GRP_FULL: lever 1's)
Everything frozen for stage 1 is imported unchanged."""
import collections
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s2_data as SD  # noqa: E402
import z12_l1_a2 as A2  # noqa: E402
import z12_l1_data as D  # noqa: E402
import z12_l1b_data as DA  # noqa: E402
import z12_l1b_pool as PO  # noqa: E402
import z12_l1b_test as T  # noqa: E402
import z12_l1b_test_a1 as T1  # noqa: E402
import z12_pool as P  # noqa: E402

# --- the connector rule -------------------------------------------------------------------------------------------------------------------------
CLOSED = P.STOP | set("""about above across after against along although always among anyone anything anywhere around accordingly alone already because
before behind below beneath beside between beyond conversely despite down during elsewhere even ever everything everywhere exactly except further
furthermore given hence here how however inside instead into like likewise moreover near never nothing off once onto otherwise out outside over past per
precisely provided providing regardless respectively since someone something somewhere still there thereby therefore through throughout thus till together
toward towards under unless unlike until up upon via whereas whereby wherein whether while why within without yet""".split())
MEANING = set("no not nor never neither nothing without unless except or either whether via through then".split())  # they state the rules' difference
PAIRS = (("plain", "inv"), ("join", "union"), ("filter", "neg"))  # the rule forms with the same kinds of names, which can be mistaken for each other
W_WORD, W_SEQ, RATIO, MAX_SEQ = 0.02, 0.05, 10, 10


def toks(s):
    return re.findall(r"#|[a-z]+(?:'[a-z]+)?", P.PLACEHOLDER.sub(" # ", s).lower())


def grams(s):
    """the connector words of a sentence, and its sequences of 2-3 connector words and placeholders"""
    t = toks(s)
    g = {(w,) for w in t if w in CLOSED and w not in MEANING}
    for n in (2, 3):
        for x in zip(*(t[i:] for i in range(n))):
            if all(w == "#" or w in CLOSED for w in x) and any(w != "#" for w in x) and not set(x) & MEANING:
                g.add(x)
    return g


def weights(old, frames):
    """gram -> the probability that a training sentence of the slot has it (half old, half new if there are new ones)"""
    w = collections.Counter()
    for s in old:
        for g in grams(s):
            w[g] += (0.5 if frames else 1) / len(old)
    for ss in frames.values():
        for s in ss:
            for g in grams(s):
                w[g] += 0.5 / len(frames) / len(ss)
    return w


def one_sided(pool, old):
    """(slot, other slot) -> {gram: [weight, weight in the other slot]}: one-sided with the new sentences, not with the old ones alone, and in a new one"""
    out = {}
    for pair in PAIRS:
        now, was = ({s: weights(old[s], p.get(s, {})) for s in pair} for p in (pool, {}))
        for s, t in (pair, pair[::-1]):
            mine = set().union(*[grams(x) for ss in pool.get(s, {}).values() for x in ss])

            def side(w, g):
                return w[s][g] >= (W_WORD if len(g) == 1 else W_SEQ) and w[t][g] < w[s][g] / RATIO
            out[s, t] = {g: [round(now[s][g], 4), round(now[t][g], 4)] for g in sorted(mine) if side(now, g) and not side(was, g)}
    return out


def settle(pool, old):
    """drop every new sentence with a one-sided connector word until there is none -> pool, log"""
    pool, log = {s: {f: list(x) for f, x in fr.items()} for s, fr in pool.items()}, []
    while True:
        words = {k: [g for g in v if len(g) == 1] for k, v in one_sided(pool, old).items()}
        if not any(words.values()):
            return pool, log
        for (s, t), gs in words.items():
            for f in list(pool.get(s, {})):
                bad = [x for x in pool[s][f] if grams(x) & set(gs)]
                log += [[s, t, f, x, sorted(g[0] for g in grams(x) & set(gs))] for x in bad]
                pool[s][f] = [x for x in pool[s][f] if x not in bad]
                if not pool[s][f]:
                    del pool[s][f]


# --- the trigram filter -------------------------------------------------------------------------------------------------------------------------
def trigrams(s):
    t = toks(s)
    return set(zip(t, t[1:], t[2:]))


def banned_trigrams(old):
    """word triples of families 3-4, function words included and placeholders as #, that no old training sentence has"""
    f34 = [P.family(s, 3) for s in P.SLOTS] + list(P.FAMILY4.values())
    return {g for s in f34 for g in trigrams(s) if any(w != "#" for w in g)} - set().union(*[trigrams(x) for ss in old.values() for x in ss])


# --- commands -----------------------------------------------------------------------------------------------------------------------------------
def cmd_test(argv):
    T.SLOTS, T.MIN_SLOTS = ("filter", "union"), 2
    base = T.seed
    T.author_prompt = T1.author_prompt
    T.seed = lambda *p: base(*(("r",) + p if p[0] == "test" else p))
    sys.argv = ["z12_l1b_test.py"] + argv
    T.main()


def cmd_pool(w, out, url, model):
    ban, frozen = banned_trigrams(A2.train_wordings()), PO.why_drop

    def why_drop(slot, s, *a):
        why = frozen(slot, s, *a)
        hit = sorted(" ".join(g) for g in trigrams(s) & ban)
        return why or ("banned trigram: " + ",".join(hit) if hit else None)
    PO.why_drop = why_drop
    PO.cmd_run(Path(w), Path(out), url, model)


def cmd_final(raw, old_pool, out):
    old, res = A2.train_wordings(), T.load(Path(raw))
    assert set(res["slots"]) == {"filter", "union"} and all(len(fr) == len(PO.FRAMES) and all(r["done"] for r in fr.values()) for fr in res["slots"].values())
    pool = {**T.load(Path(old_pool))["slots"], **PO.finalize(res)["slots"]}
    ban, dropped = banned_trigrams(old), []
    for s, fr in pool.items():
        dropped += [[s, f, x] for f, ss in fr.items() for x in ss if trigrams(x) & ban]
        pool[s] = {f: k for f, ss in fr.items() if (k := [x for x in ss if not trigrams(x) & ban])}
    before = one_sided(pool, old)
    pool, log = settle(pool, old)
    size = {s: [sum(map(len, fr.values())), len(fr)] for s, fr in pool.items()}
    seq = {f"{s}, not {t}": len([g for g in v if len(g) > 1]) for (s, t), v in one_sided(pool, old).items()}
    pairs = {f"{s}/{t}": seq[f"{s}, not {t}"] + seq[f"{t}, not {s}"] for s, t in PAIRS}
    stop = [f"{s}: {n} sentences in {f} frames" for s, (n, f) in size.items() if n < PO.MIN_KEPT or f < PO.MIN_FRAMES]
    stop += [f"{k}: {n} one-sided sequences" for k, n in pairs.items() if n > MAX_SEQ]
    show = lambda d: {f"{s}, not {t}": {" ".join(g): w for g, w in v.items()} for (s, t), v in d.items()}  # noqa: E731
    T.dump(Path(out), {"slots": pool, "stop": stop, "sentences, frames": size, "one-sided sequences per pair": pairs, "dropped by the trigram filter": dropped,
                       "dropped by the connector rule [slot, other, frame, sentence, words]": log, "one-sided before": show(before),
                       "one-sided after": show(one_sided(pool, old)),
                       "words per slot (all, reported only)": {s: dict(collections.Counter(w for ss in fr.values() for x in ss for w in set(toks(x)) - {"#"}).most_common())
                                                               for s, fr in pool.items()}})
    print(json.dumps({"stop": stop, "sentences, frames": size, "one-sided sequences per pair": pairs, "dropped": [len(dropped), len(log)]}))
    return 3 if stop else 0


def cmd_count(pool):
    for (s, t), v in one_sided(T.load(Path(pool))["slots"], A2.train_wordings()).items():
        print(f"{s}, not {t}: words {[g[0] for g in v if len(g) == 1]}, sequences {len([g for g in v if len(g) > 1])}")


def reword(item, control, new):
    """GR-Pr's problem (control) with each rule sentence of a slot in `new` replaced with probability 1/2 by a new one (a frame, then a sentence)"""
    R = item["rules"]
    by = {r["name"]: r for r in [R["L1"], R["L2"]] + R["distract"]}
    head, sents, question = D.split_problem(control)
    rnd, out, took = random.Random(f"ct-z12-l1br:{item['id']}"), [], collections.Counter()
    for s in sents:
        names = set(D.NAME.findall(s))
        if R["T"] in names:
            slot, fill = "target", {"T": R["T"], "L1": R["L1"]["name"], "L2": R["L2"]["name"]}
        else:
            r = by[next(iter(names))]
            slot, fill = r["form"], {"R": r["name"], "A": r["a"], "B": r["b"], "C": r["c"]}
        take = rnd.random() < 0.5
        n = rnd.choice(new[slot][rnd.choice(sorted(new[slot]))]).format(**fill)
        out.append(n if take else s); took[slot] += take
    p = head + "\nRules:\n" + "\n".join([SD.READING] + out) + "\n" + question
    assert set(D.NAME.findall(p)) == set(D.NAME.findall(item["problem"])), item["id"]
    return p, took


def cmd_data(src, pool, out):
    src, pool, out = Path(src), T.load(Path(pool)), Path(out)
    assert not pool["stop"] and set(pool["slots"]) == set(P.FORMS) | {"target"}
    five = {s: pool["slots"][s] for s in T.SLOTS}  # only names the slots GR-Pr redrew; its own draws do not depend on the new sentences
    old, took, count = A2.train_wordings(), collections.Counter(), {}
    items = D.rows(src / "train_items.jsonl")
    was = {it["id"]: it["problem"] for it in items}
    now = {}
    for it in items:
        now[it["id"]], k = reword(it, DA.reword(it, old, five, count)[0], pool["slots"]); took += k
    res = []
    for r in D.rows(src / "train_GR.jsonl"):
        base = r["id"][:-4] if r["id"].endswith("-rep") else r["id"]
        assert r["prompt"].count(was[base]) == 1, r["id"]
        res.append({**r, "prompt": r["prompt"].replace(was[base], now[base])})
    (out / "P2").mkdir(parents=True)
    D.write(out / "P2" / "train_GR.jsonl", res)
    print(json.dumps({"rows": len(res), "new sentences per slot": took}))


# --- the rule -----------------------------------------------------------------------------------------------------------------------------------
SLOT_MARGIN, MAX_BROKEN = 0.10, 2


def harm(p2, pr):
    """both: (slot, wording) -> [right, items] -> slots broken, wordings broken"""
    slots = {}
    for c, k in ((p2, 0), (pr, 1)):
        for (s, _), (r, n) in c.items():
            slots.setdefault(s, [0, 0, 0])[k] += n - r
            slots[s][2] += n if k == 0 else 0
    broken = [s for s, (a, b, n) in slots.items() if a - b > SLOT_MARGIN * n + 1e-9]
    words = sorted(w for w in pr if pr[w][0] >= 0.8 * pr[w][1] and p2[w][0] <= 0.2 * p2[w][1])
    return {s: f"{a} against {b} of {n}" for s, (a, b, n) in slots.items()}, broken, words


def cmd_verdict(l1b, l1br, p2_f, pr_f, pr_base, grp_f):
    import z12_l1b_analyze as A  # noqa: PLC0415
    tests = [{x["id"]: x for x in D.rows(f)} for f in (l1b, l1br)]
    p2 = [A.by_wording(t, A.load(p2_f, n)) for t, n in zip(tests, ("testL1B", "testL1BR"))]
    pr = [A.by_wording(tests[0], A.load(pr_f, "testL1B")), A.by_wording(tests[1], A.load(pr_base, "testL1BR"))]
    gain = A.stage1(p2[0], pr[0])
    per, broken, words = harm({**p2[0], **p2[1]}, {**pr[0], **pr[1]})
    k, n = A.share(p2_f, "testT7", "none")
    guards = {"testT7 first try": [k, n, k >= 0.95 * n]}
    for s in ("testD7", "testD7F4"):
        (k, n), (k0, n0) = A.share(p2_f, s, "info"), A.share(grp_f, s, "info")
        guards[f"{s} C1"] = [k, n, f"GR-P {k0}", k / n >= k0 / n0 - 0.02]
    ok = {"1 gain on testL1B": gain["stage 1"] == "passes", "2 no slot broken": not broken, "3 at most 2 wordings broken": len(words) <= MAX_BROKEN,
          "4 guards": all(g[-1] for g in guards.values())}
    print(json.dumps({"verdict": "passes" if all(ok.values()) else "ends the lever", "conditions": ok, "gain": gain, "first-try failures per slot, GR-P2 against GR-Pr": per,
                      "slots broken": broken, "wordings broken": words, "guards": guards}, indent=1))


def main():
    c, a = sys.argv[1], sys.argv[2:]
    try:
        raise SystemExit({"test": lambda *x: cmd_test(list(x)), "pool": cmd_pool, "final": cmd_final, "count": cmd_count, "data": cmd_data,
                          "verdict": cmd_verdict}[c](*a))
    except PO.Stop as e:
        raise SystemExit(f"STOP {e}")


if __name__ == "__main__":
    main()
