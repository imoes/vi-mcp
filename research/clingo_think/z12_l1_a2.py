"""PREREG_CT_Z12_L1_AMEND2: an eval-only wording check. K >= 10 new held-out wordings per slot, written by an author who saw neither
the phrasing families nor the pool nor any test item, are applied to the fact sets of testD7F4 and scored with the existing
adapters. Nothing here trains, and nothing here changes the frozen Z12 criterion; the result is reported beside C1.

Steps (all files under one work directory W):
  prompts                 print the frozen author and verifier prompts (their sha256 is in the amendment)
  filter W                W/author_raw.json -> W/filtered.json (reasons per dropped sentence) + W/verify_items.json
  check W                 W/verify_raw.json (the verifier's clingo per number) -> W/kept.json (first K per slot, author order)
  build W DATA OUT        DATA/testD7F4.jsonl + W/kept.json -> OUT/testD7F4W.jsonl (+ audit.json copied), seeded draw per item
  analyze OUT W=BASE...   per-wording counts from s2.py eval files (run only after the coordinator's recount)
The filters reuse z12_pool's frozen functions (placeholders_ok, equivalent) and z12_pool_a1.script_ok (Amendment 1).
Amendment 2a: the bigram checks use words_a2 / bigrams_a2 below, which strip the placeholders BEFORE lower-casing. The frozen
z12_pool.words lower-cases first, so "{R}-linked" became the words "r linked" (z12_pool.py is not edited: it built the L1 data).
Amendment 2b: a second, separate author set ("gpt") with its own seeds and test file; the set is chosen with --set (default
"claude", whose seeds are those of Amendment 2)."""
import hashlib
import json
import random
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import s2_data as SD  # noqa: E402
import z12_l1_data as D  # noqa: E402
import z12_pool as P  # noqa: E402
from z12_pool_a1 import script_ok  # noqa: E402

K = 10
N_ASK = 20
SETS = {  # author set -> verifier order seed, wording draw seed prefix, test file in dataW
    "claude": {"order": "ct-z12-l1:a2:verify-order", "wording": "ct-z12-l1:a2:wording:", "file": "testD7F4W"},
    "gpt": {"order": "ct-z12-l1:a2b:verify-order", "wording": "ct-z12-l1:a2b:wording:", "file": "testD7F4G"},
}
SEED_VERIFY_ORDER = SETS["claude"]["order"]
SEED_WORDING = SETS["claude"]["wording"]
POOL_SHA = "33cdd2f88f34f85c5a0d4ab2f35e340aef1c07bef6dcf14929370ea6010cc203"

SLOT_RULES = {
    "plain": "{R}(X,Y) :- {A}(X,Y).",
    "join": "{R}(X,Y) :- {A}(X,Z), {B}(Z,Y).",
    "filter": "{R}(X,Y) :- {A}(X,Y), {C}(Y).",
    "inv": "{R}(X,Y) :- {A}(Y,X).",
    "union": "{R}(X,Y) :- {A}(X,Y).   {R}(X,Y) :- {B}(X,Y).",
    "neg": "{R}(X,Y) :- {A}(X,Y), not {C}(Y).",
    "target": "{T}(X,Y) :- {L1}(X,Y).   {T}(X,Y) :- {T}(X,Z), {L2}(Z,Y).",
    "question": "answer(Y) :- {T}({A},Y), {C}(Y).",
}

AUTHOR_PROMPT = (
    "You are writing English test sentences for a study of how a small language model reads rules. Do not use any tools: do not "
    "read, search or list any files and do not search the web. Write from scratch.\n\n"
    "Every test item starts with this reading line, which you may rely on:\n"
    f"{SD.READING}\n\n"
    f"For each of the 8 rule types below, write {N_ASK} different English sentences, each stating exactly the given clingo rule "
    "(X, Y, Z are variables; 'not' means the fact is absent). Requirements:\n"
    "- Keep the placeholders exactly as written ({A}, {B}, {C}, {R}, {T}, {L1}, {L2}); every placeholder of the rule appears at "
    "least once. They are replaced later by names such as p1 or s50. No other names, no variables such as X or Y, no brackets, "
    "no clingo syntax.\n"
    "- Plain English using ASCII characters only. One sentence; the target type may use two short sentences.\n"
    "- Each sentence must mean exactly the rule, no more and no less.\n"
    f"- Make the {N_ASK} sentences of a type as different from each other as you can, in words and in structure. A sentence is "
    "discarded if it shares two consecutive content words with sentences used in training, which you will not see, so avoid "
    "stock phrasings.\n"
    "- Type 8 (question) must start with \"Question:\" and end with \"?\". In type 8, {A} names one thing, while {T} and {C} are "
    "relations.\n\n"
    "Rule types:\n" + "\n".join(f"{i}. {s}: {r}" for i, (s, r) in enumerate(SLOT_RULES.items(), 1)) + "\n\n"
    "Reply with one JSON object only, no other text: {\"plain\": [...], \"join\": [...], \"filter\": [...], \"inv\": [...], "
    "\"union\": [...], \"neg\": [...], \"target\": [...], \"question\": [...]}.")

VERIFIER_PROMPT_HEAD = (
    "You translate English sentences into clingo rules. Do not use any tools: do not read, search or list any files. Each "
    "numbered sentence below is independent of the others.\n\n"
    f"{SD.READING}\nRelations such as p1, p2, s51 and s52 are given as facts of this form.\n\n"
    "For each sentence: if it mentions s50, write the clingo rule or rules that define s50(X,Y); if it mentions s60 and is not a "
    "question, write the rule or rules that define s60(X,Y); if it starts with \"Question:\", write one clingo rule with head "
    "answer(Y) that finds the things the question asks for. Use only the names in the sentence.\n\n"
    "Reply with one JSON object only, no other text, mapping each number to a list of clingo rules, e.g. "
    "{\"1\": [\"s50(X,Y) :- p1(X,Y).\"], \"2\": [...]}.\n\nSentences:\n")


def words_a2(s):
    """Amendment 2a: placeholders out first, then lower-case (z12_pool.words does it the other way round)"""
    return re.findall(r"[a-z]+", P.PLACEHOLDER.sub(" ", s).lower())


def content_a2(s):
    return [w for w in words_a2(s) if w not in P.STOP]


def bigrams_a2(s):
    c = content_a2(s)
    return set(zip(c, c[1:]))


def norm(s):
    return re.sub(r"\s+", " ", s.strip().lower())


def train_wordings():
    pool = Path.home() / "Dev/data/ct/z12_l1/pool.json"
    raw = pool.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == POOL_SHA, "pool.json is not the frozen pool"
    return D.train_pools(json.loads(raw))


def heldout_family_bigrams():
    """content bigrams of every family-3 and family-4 sentence (as z12_pool.lexicon()[1], with bigrams_a2)"""
    return set().union(*[bigrams_a2(P.family(s, 3)) for s in P.SLOTS], *[bigrams_a2(s) for s in P.FAMILY4.values()])


def filter_slot(slot, sents, train, fam34_big, seen):
    """frozen order of the drops; returns (kept list in author order, {sentence: reason})"""
    tb = set().union(*[bigrams_a2(t) for t in train[slot]])
    tnorm = {norm(t) for t in train[slot]} | {norm(P.family(slot, 3)), norm(P.FAMILY4[slot])}
    kept, dropped = [], {}
    for s in sents:
        s = s.strip()
        if not script_ok(s):
            dropped[s] = "script: non-English characters"
        elif not P.placeholders_ok(slot, s):
            dropped[s] = "placeholders or syntax"
        elif norm(s) in seen or norm(s) in tnorm:
            dropped[s] = "duplicate"
        elif bigrams_a2(s) & tb:
            dropped[s] = "training bigram (same slot): " + ",".join(sorted(" ".join(b) for b in bigrams_a2(s) & tb))
        elif bigrams_a2(s) & fam34_big:
            dropped[s] = "held-out family 3/4 bigram: " + ",".join(sorted(" ".join(b) for b in bigrams_a2(s) & fam34_big))
        else:
            kept.append(s)
        seen.add(norm(s))
    return kept, dropped


def cmd_filter(w, aset="claude"):
    raw = json.loads((w / "author_raw.json").read_text())
    rounds = raw if isinstance(raw, list) else [raw]  # one round, or [round1, round2] after the one allowed second author
    train, f34 = train_wordings(), heldout_family_bigrams()
    out = {}
    for slot in P.SLOTS:
        seen, kept, dropped = set(), [], {}
        for r in rounds:
            k, d = filter_slot(slot, r.get(slot, []), train, f34, seen)
            kept += k; dropped.update(d)
        out[slot] = {"asked": sum(len(r.get(slot, [])) for r in rounds), "passed_filters": kept, "dropped": dropped}
    (w / "filtered.json").write_text(json.dumps(out, indent=1))
    items = [(slot, i, s) for slot in P.SLOTS for i, s in enumerate(out[slot]["passed_filters"])]
    random.Random(SETS[aset]["order"]).shuffle(items)
    ver = [{"n": n + 1, "slot": slot, "i": i, "s": s, "filled": s.format(**(P.INST_Q if slot == "question" else P.INST))}
           for n, (slot, i, s) in enumerate(items)]
    (w / "verify_items.json").write_text(json.dumps(ver, indent=1))
    (w / "verifier_prompt.txt").write_text(VERIFIER_PROMPT_HEAD + "\n".join(f"{v['n']}. {v['filled']}" for v in ver) + "\n")
    print(json.dumps({s: [out[s]["asked"], len(out[s]["passed_filters"])] for s in P.SLOTS}))


def recursive(code, head):
    return any(re.search(rf"(:-.*\b{head}\s*\()", l) for l in code)


def cmd_check(w, k=K):
    ver = json.loads((w / "verify_items.json").read_text())
    ans = json.loads((w / "verify_raw.json").read_text())
    filt = json.loads((w / "filtered.json").read_text())
    verdict = {}
    for v in ver:
        code = [l.strip() for l in ans.get(str(v["n"]), []) if isinstance(l, str) and l.strip()]
        if not code:
            ok, why = False, "empty reply"
        else:
            ok, why = P.equivalent(v["slot"], code)
            if ok and v["slot"] == "target" and not recursive(code, "s60"):
                ok, why = False, "not recursive (an unrolled program only matches on bounded fact sets)"
        verdict[(v["slot"], v["i"])] = (ok, why, code)
    kept = {}
    for slot in P.SLOTS:
        ok_list = [(i, s) for i, s in enumerate(filt[slot]["passed_filters"]) if verdict[(slot, i)][0]]
        kept[slot] = {"kept": [s for _, s in ok_list[:k]], "verified": len(ok_list),
                      "failed": {s: verdict[(slot, i)][1] for i, s in enumerate(filt[slot]["passed_filters"])
                                 if not verdict[(slot, i)][0]},
                      "code": {s: verdict[(slot, i)][2] for i, s in ok_list[:k]}}
    short = {s: len(kept[s]["kept"]) for s in P.SLOTS if len(kept[s]["kept"]) < k}
    (w / "kept.json").write_text(json.dumps({"K": k, "slots": kept, "short": short}, indent=1))
    print(json.dumps({s: [len(filt[s]["passed_filters"]), kept[s]["verified"], len(kept[s]["kept"])] for s in P.SLOTS}),
          "short:", short)


class Recorder(random.Random):
    """random.Random whose choice() also records which list entry it returned (same draw as random.Random.choice)"""

    def __init__(self, seed, names):
        super().__init__(seed)
        self.names, self.log = names, []

    def choice(self, seq):
        i = self._randbelow(len(seq))
        self.log.append([self.names[id(seq)], i])
        return seq[i]


def cmd_build(w, data, out, aset="claude"):
    kept = json.loads((w / "kept.json").read_text())
    assert not kept["short"], f"a slot has fewer than K wordings: {kept['short']} (goes to the coordinator first)"
    pools = {slot: kept["slots"][slot]["kept"] for slot in P.SLOTS}
    names = {id(v): k for k, v in pools.items()}
    out.mkdir(parents=True, exist_ok=True)
    target = out / f"{SETS[aset]['file']}.jsonl"
    assert not target.exists(), f"{target} exists"
    res = []
    for it in D.rows(data / "testD7F4.jsonl"):
        rnd = Recorder(SETS[aset]["wording"] + it["id"], names)
        new = dict(it)
        new["problem"] = D.reword(it, pools, rnd)
        new["templates"] = "a2" if aset == "claude" else "a2b"
        new["a2_wordings"] = rnd.log  # [slot, index] in the order of the problem's sentences (rules, then the question)
        new["id"] = it["id"]  # the same item: the paired comparison with testD7F4 uses the id
        res.append(new)
    D.write(target, res)
    if not (out / "audit.json").exists():
        shutil.copyfile(data / "audit.json", out / "audit.json")
    print(json.dumps({"items": len(res), "K": {s: len(v) for s, v in pools.items()}}))


def inverse_by_wording(item, gen):
    """the gate's clause rule (z12_l1_gate.py) per inverse wording: [(wording index, correct)] for the L1/L2 inverse rules"""
    import z12_l1_gate as G  # noqa: PLC0415
    R = item["rules"]
    _, sents, _ = D.split_problem(item["problem"])
    inv_rules = {R[x]["name"]: R[x]["a"] for x in ("L1", "L2") if R[x]["form"] == "inv"}
    gen_lines = set(G.norm_lines(gen))
    out = []
    for s, (slot, idx) in zip(sents, item["a2_wordings"]):  # the log follows the sentences; the question comes last
        names = set(D.NAME.findall(s))
        if slot == "inv" and len(names) == 1 and next(iter(names)) in inv_rules:
            name = next(iter(names))
            out.append((idx, f"{name}(X,Y):-{inv_rules[name]}(Y,X)." in gen_lines))
    return out


def mcnemar_exact(b, c):
    """two-sided exact McNemar p for discordant counts b, c"""
    from math import comb  # noqa: PLC0415
    n, k = b + c, min(b, c)
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def cmd_analyze(out_dir, pairs, aset="claude"):
    """pairs: W_EVAL=BASE_EVAL (BASE_EVAL is the full-run eval.json of the same adapter, which holds testD7F4)"""
    fname = SETS[aset]["file"]
    items = {it["id"]: it for it in D.rows(out_dir / f"{fname}.jsonl")}
    report = {}
    for pair in pairs:
        w_path, base_path = pair.split("=")
        ev, base = json.loads(Path(w_path).read_text()), json.loads(Path(base_path).read_text())
        arm = ev["args"]["arm"]
        assert base["args"]["arm"] == arm and Path(ev["args"]["adapter"]).parent.name == Path(base["args"]["adapter"]).parent.name
        key = "info" if arm == "GR" else "valid"
        recs = ev["sets"][fname]["items"]
        base_ok = {r["id"]: bool(r.get(key)) for r in base["sets"]["testD7F4"]["items"]}
        assert set(base_ok) == {r["id"] for r in recs} == set(items)
        per, inv = {}, {}
        for r in recs:
            it = items[r["id"]]
            for slot, idx in sorted({tuple(x) for x in it["a2_wordings"]}):
                c = per.setdefault(f"{slot}:{idx}", [0, 0]); c[0] += bool(r.get(key)); c[1] += 1
            for idx, ok in inverse_by_wording(it, r["gen"]):
                c = inv.setdefault(f"inv:{idx}", [0, 0]); c[0] += ok; c[1] += 1
        w_ok = {r["id"]: bool(r.get(key)) for r in recs}
        both = sum(w_ok[i] and base_ok[i] for i in w_ok); only_w = sum(w_ok[i] and not base_ok[i] for i in w_ok)
        only_b = sum(base_ok[i] and not w_ok[i] for i in w_ok)
        report[Path(ev["args"]["adapter"]).parent.name] = {
            "arm": arm, "set": aset, "metric": key, fname: [sum(w_ok.values()), len(recs)],
            "testD7F4": [sum(base_ok.values()), len(recs)],
            "paired": {"both": both, "only_W": only_w, "only_F4": only_b, "mcnemar_p_descriptive": mcnemar_exact(only_w, only_b)},
            "per_wording": per, "inverse_clause_per_inv_wording_first_try": inv,
            "wordings_at_or_above_0.70": {slot: [sum(1 for k, (a, n) in per.items() if k.split(":")[0] == slot and a / n >= 0.70),
                                                 sum(1 for k in per if k.split(":")[0] == slot)] for slot in P.SLOTS}}
    print(json.dumps(report, indent=1))


def main():
    aset = "claude"
    if "--set" in sys.argv:
        i = sys.argv.index("--set"); aset = sys.argv[i + 1]; del sys.argv[i:i + 2]
        assert aset in SETS, aset
    cmd = sys.argv[1]
    if cmd == "prompts":
        print(AUTHOR_PROMPT); print("-----"); print(VERIFIER_PROMPT_HEAD)
        print("sha256 author", hashlib.sha256(AUTHOR_PROMPT.encode()).hexdigest())
        print("sha256 verifier head", hashlib.sha256(VERIFIER_PROMPT_HEAD.encode()).hexdigest())
    elif cmd == "filter":
        cmd_filter(Path(sys.argv[2]), aset)
    elif cmd == "check":
        cmd_check(Path(sys.argv[2]))
    elif cmd == "build":
        cmd_build(Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4]), aset)
    elif cmd == "analyze":
        cmd_analyze(Path(sys.argv[2]), sys.argv[3:], aset)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
