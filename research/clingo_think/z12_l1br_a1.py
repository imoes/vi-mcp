"""PREREG_CT_Z12_L1BR_AMEND1: the repair's pool with up to three top-up rounds; the sequence count is reported only; a pool that stays too small is "not tested".
  build W_R W_A1 OLD_POOL DIR URL MODEL
W_R, W_A1: the work directories of testL1BR and testL1B (kept.json). DIR gets raw.json (filter and union), top1-3.json (the rounds that were needed) and
pool.json. Every step is resumable; the result depends only on the stored files. Exit 0: pool.json is complete; 3: it stayed too small; 1: server stop."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import z12_l1_a2 as A2  # noqa: E402
import z12_l1b_pool as PO  # noqa: E402
import z12_l1b_test as T  # noqa: E402
import z12_l1br as R  # noqa: E402

ROUNDS = 3
SEVEN = ("plain", "join", "filter", "inv", "union", "neg", "target")
_why_drop, _gen_prompt, _seed = PO.why_drop, PO.gen_prompt, T.seed


def gather(old_pool, raws, old):
    """all candidates: stage 1's pool, then each file's kept sentences in order; link-noun cap and trigram filter -> pool, dropped"""
    rec = {s: {f: {"kept": [{"s": x} for x in old_pool.get(s, {}).get(f, [])]} for f in PO.FRAMES} for s in SEVEN}
    for res in raws:
        for s, fr in res["slots"].items():
            for f, r in fr.items():
                rec[s][f]["kept"] += [{"s": x["s"]} for x in r["kept"]]
    pool, ban, dropped = PO.finalize({"slots": rec})["slots"], R.banned_trigrams(old), []
    for s, fr in pool.items():
        dropped += [[s, f, x] for f, ss in fr.items() for x in ss if R.trigrams(x) & ban]
        pool[s] = {f: k for f, ss in fr.items() if (k := [x for x in ss if not R.trigrams(x) & ban])}
    return pool, dropped


def short(pool):
    return [s for s in SEVEN if sum(map(len, pool.get(s, {}).values())) < PO.MIN_KEPT or len(pool.get(s, {})) < PO.MIN_FRAMES]


def plan(candidates, settled, old):
    """the slots of the next round (a short slot and its pair's other form), and for each the connector words that only the other form has"""
    pairs = {a: b for p in R.PAIRS for a, b in (p, p[::-1])}
    want = {x for s in short(settled) for x in (s, pairs.get(s)) if x}
    words = {s: [] for s in SEVEN if s in want}
    for (_, t), v in R.one_sided(candidates, old).items():
        if t in words:
            words[t] = sorted(g[0] for g in v if len(g) == 1)
    return words


def generate(n, words, candidates, w_r, w_a1, out, url, model):
    """one run of the frozen z12_l1b_pool.cmd_run for the slots of `words`; n = 0 is the first run, n > 0 a top-up round"""
    test, a2 = {}, T.load(T.A2_DIR / "kept.json")["slots"]
    for w in (w_r, w_a1):
        test.update(T.load(Path(w) / "kept.json")["slots"])
    old, f34 = A2.train_wordings(), A2.heldout_family_bigrams()
    tri = R.banned_trigrams(old)
    ban = {s: f34.union(*[A2.bigrams_a2(x) for x in test[s] + a2[s]["kept"]]) for s in words}
    norm = {s: {A2.norm(x) for x in test[s] + a2[s]["kept"] + old[s] + [x for ss in candidates.get(s, {}).values() for x in ss]} for s in words}

    def why_drop(slot, s, *a):
        why = _why_drop(slot, s, *a)
        hit = sorted(" ".join(g) for g in R.trigrams(s) & tri)
        return why or ("banned trigram: " + ",".join(hit) if hit else None)

    def gen_prompt(slot, frame, held):
        hint = f"\n\nWhere it fits naturally, use one or more of these words: {', '.join(words[slot])}." if words[slot] else ""
        return _gen_prompt(slot, frame, held) + hint
    PO.prepare = lambda w: (ban, norm, PO.P.lexicon()[0])
    PO.why_drop, PO.gen_prompt = why_drop, gen_prompt
    T.seed = lambda *p: _seed(*((f"top{n}",) + p if n and p[0] == "pool" else p))
    PO.cmd_run(None, Path(out), url, model)


def finished(path, slots):
    res = T.load(path)
    return bool(res) and set(res["slots"]) == set(slots) and all(len(fr) == len(PO.FRAMES) and all(r["done"] for r in fr.values()) for fr in res["slots"].values())


def build(w_r, w_a1, old_pool, d, url, model, gen=generate):
    d, old, base = Path(d), A2.train_wordings(), T.load(Path(old_pool))["slots"]
    words, raws, cand, rounds = {"filter": [], "union": []}, [], base, []
    for n in range(ROUNDS + 1):
        f = d / ("raw.json" if n == 0 else f"top{n}.json")
        if not finished(f, words):
            gen(n, words, cand, w_r, w_a1, f, url, model)
        assert finished(f, words), f"{f} is not complete"
        raws.append(T.load(f))
        cand, dropped = gather(base, raws, old)
        pool, log = R.settle(cand, old)
        size = {s: [sum(map(len, pool.get(s, {}).values())), len(pool.get(s, {}))] for s in SEVEN}
        rounds.append({"round": n, "asked": words, "sentences, frames": size, "dropped by the connector rule": len(log), "short": short(pool)})
        print(json.dumps(rounds[-1]), flush=True)
        if not short(pool):
            break
        words = plan(cand, pool, old)
    show = lambda o: {f"{s}, not {t}": {" ".join(g): w for g, w in v.items()} for (s, t), v in o.items()}  # noqa: E731
    T.dump(d / "pool.json", {"slots": pool, "stop": short(pool), "rounds": rounds, "dropped by the trigram filter": dropped,
                             "dropped by the connector rule [slot, other, frame, sentence, words]": log,
                             "one-sided before": show(R.one_sided(cand, old)), "one-sided after (sequences, reported only)": show(R.one_sided(pool, old))})
    return 3 if short(pool) else 0


if __name__ == "__main__":
    assert sys.argv[1] == "build"
    try:
        raise SystemExit(build(*sys.argv[2:]))
    except PO.Stop as e:
        raise SystemExit(f"STOP {e}")
