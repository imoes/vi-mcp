"""qread3 stage 5 (PREREG_qread3_stage5): what every stage-5 program shares. Calls no model.

Worlds: stage 2's generator (s2_common.worlds) with three new seeds, ids renamed before anything is rendered or prompted:
  training  TRAIN_SEED, TRAIN_PER_RUNG per rung, ids s5t:<rung>:<n>
  dev       DEV_SEED,   DEV_PER_RUNG per rung,   ids s5d:<rung>:<n>
  test      TEST_SEED,  TEST_PER_RUNG per rung,  ids s5w:<rung>:<n>
Each draw excludes V, T, M, N, P, the worlds of stages 2-4 and the draws before it (training, then dev, then test).
Reader: Qwen3-0.6B + LoRA, one sentence per call with the SHORT prompt (stage 1's system text with the SEVERAL sentence, no examples);
the baselines B0 (untrained 0.6B) and B1 (untrained 1.7B) with stage 3's o0 head (the same system text and the five examples).
A training row is one sentence and its gold line, in the language of stage 3's one-line grammar."""
import hashlib
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "qread3s4"), str(HERE.parent / "qread3s3"), str(HERE.parent / "qread3s2"),
                str(HERE.parent / "qread3"), str(HERE.parent / "qread2")]
import s4_common as S4  # noqa: E402
from make_calls_s2 import CALLS_SHA  # noqa: E402
from make_qread3 import SEVERAL, grammar, pattern  # noqa: E402,F401  (re-exported: the one-line grammar and its Python form)

C, S3 = S4.C, S4.S3
TEST_SEED, TRAIN_SEED, DEV_SEED, SAMPLE_SEED, SMOKE_SEED = 51216, 51217, 51218, 51219, 99
TRAIN_PER_RUNG, DEV_PER_RUNG, TEST_PER_RUNG, SAMPLE_N, MIN_N = 1000, 40, 80, 200, 40
PREFIX = {TRAIN_SEED: "s5t", DEV_SEED: "s5d", TEST_SEED: "s5w"}
RUN_SEEDS = {"Tq": (44, 45, 46, 47, 48), "Tw": (44, 45, 46)}
RUNS = tuple(f"{a}{s}" for a, ss in RUN_SEEDS.items() for s in ss)
EPOCHS = (1, 2, 3)
# stage 4's W sentences by number of facts (RESULTS_qread3s4): the training rows must have at least the test's share of multi-fact
# sentences (two or three facts) and of three-fact sentences (shares_hold)
TEST_COUNTS = {1: 348, 2: 1842, 3: 532}
HYPER = {"lora_rank": 64, "lora_alpha": 128, "target_modules": "all-linear", "lr": 2e-4, "epochs": 3, "lr_scheduler_type": "cosine",
         "warmup_ratio": 0.1, "save": "every epoch", "precision": "fp32", "per_device_train_batch_size": 1}
SMOKE_STEPS = 200
Q3_LINE = "- Put two or three of the facts into most sentences."
_EACH = "- Each sentence states one, two or three of the facts. Every fact is stated in exactly one sentence. State nothing else."
# the spent inputs (pinned): stage 2's K and W texts, stages 3 and 4's W texts, each with its worlds and Claude's audit
SPENT_PINS = {"s2_worlds": "fa133b54483c59b52f5aa7d03ef1ad39a97da36a23ac32435f7b453e9c6dd3b2",
              "s2_texts_K": "9a6131f64f9bc3bd4360b5f2dea0f1e459196e24bc1e5c5a000e114226485ea9",
              "s2_texts_W": "060632db1cf6592b0d1a53668b36ae6baba326c976d827ec445406b609cfb939",
              "s2_audit": "10e352c6acf2da34f7429aefe44be49b74cd2a43376ca53dffc1b16551463c33",
              "s3_worlds": S4.S3_PINS["worlds"], "s3_texts_W": S4.S3_PINS["texts_W"], "s3_audit": S4.S3_PINS["audit"],
              "s4_worlds": "99a600d4fd5844bc043075b5c5f2976c344353832a76c1f933216ca09613e77c",
              "s4_texts_W": "35da3cbbe803efacf6df5182facc1a8fa95bb8b948616d7abab599379311d17f",
              "s4_audit": "061d0029b0ea463ed2b29158abf495651b2842a06289240424ceddd66e0a3855"}
SITUATION = re.compile(r"\ASituation:\n\[1\] (.*)\n" + re.escape(C.QUESTION) + r"\Z", re.S)


def rows(path):
    return [json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()]


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def worlds(pkg, exclude, seed, per_rung):
    """stage 2's draw with `seed`, ids <PREFIX[seed]>:<rung>:<n>; verdict failures capped as in stages 3-4 (s3_common._CountedPT)"""
    real_pt = C.PT
    counted = S3._CountedPT(real_pt())
    C.PT = lambda: counted
    try:
        ws, skipped = C.worlds(pkg, exclude, seed=seed, per_rung=per_rung)
    finally:
        C.PT = real_pt
    for w in ws:
        assert w["id"].startswith("s2:")
        w["id"] = PREFIX[seed] + ":" + w["id"][3:]
    return ws, skipped


def q3_prompt(world):
    """stage 2's writer prompt with one added line asking for two or three facts in most sentences (the same fact order as Q)"""
    p = C.writer_prompt(world)
    assert p.count(_EACH) == 1
    return p.replace(_EACH, _EACH + "\n" + Q3_LINE)


def heads(calls_rows):
    """(short head [system], o0 head [system, 5 example pairs]) from stage 1's call file rows"""
    hs = {json.dumps(r["messages"][:-1], sort_keys=True) for r in calls_rows if r["block"] != "pilot" and r["grammar"]}
    if len(hs) != 1:
        raise ValueError("stage 1's calls do not share one head")
    o0 = S3.head_in_order(json.loads(hs.pop()), S3.orders()[0])
    if not o0[0]["content"].endswith(SEVERAL):
        raise ValueError("the system text lacks the SEVERAL sentence")
    return [o0[0]], o0


def norm(text):
    """a sentence string with white space collapsed (the identity of a sentence for deduplication and the leak check)"""
    return re.sub(r"\s+", " ", text).strip()


def gold_key(facts):
    return tuple(sorted(re.sub(r"\s", "", f) for f in facts))


def subjects(facts):
    return sorted({s for f in facts for s in re.findall(r"\bs[1-9][0-9]?\b", f)}, key=lambda s: (len(s), s))


def target(facts):
    """the assistant turn of a training row: one line, the writer's atom order, then the statements of those atoms"""
    return "Facts:\n[1] " + "; ".join(facts) + "\n\nStatements: " + ", ".join(subjects(facts))


def user_turn(sentence_text):
    return C.user_text([{"text": sentence_text}])


def train_row(system, sentence_text, facts):
    return {"messages": [system, {"role": "user", "content": user_turn(sentence_text)}, {"role": "assistant", "content": target(facts)}]}


def sentence_of(row):
    """the sentence of a training row (None if the user turn is not the stage-5 form)"""
    m = SITUATION.match(row["messages"][1]["content"])
    return m.group(1) if m else None


def fact_counts(sentence_rows):
    """{1: n, 2: n, 3: n} of rows by number of gold facts"""
    c = Counter(len(r["facts"]) for r in sentence_rows)
    return {k: c.get(k, 0) for k in (1, 2, 3)}


def shares_hold(counts):
    """True if the multi-fact shares are at least the test's (TEST_COUNTS), read cumulatively: the share of sentences with two or three
    facts is at least the test's (2,374 of 2,722 = 87.2 %), and the share with three facts is at least the test's (532 of 2,722 = 19.5 %)"""
    n, tn = sum(counts.values()), sum(TEST_COUNTS.values())
    multi, tmulti = counts[2] + counts[3], TEST_COUNTS[2] + TEST_COUNTS[3]
    return n > 0 and multi * tn >= tmulti * n and counts[3] * tn >= TEST_COUNTS[3] * n


def label_arm_e2(reads, decidable):
    """the prereg's E2 label of an arm from its runs' 'reads' (list of bool)"""
    if not decidable:
        return "cannot be decided"
    k, n = sum(reads), len(reads)
    if k == n:
        return "reads"
    if k == 0:
        return "does not read"
    return "reads in most runs" if 2 * k > n else "reads in few runs"


def label_arm_e1(better):
    return "every run better" if all(better) else "not every run better"


E2_LABELS = ("reads", "reads in most runs", "reads in few runs", "does not read", "cannot be decided")
E1_LABELS = ("every run better", "not every run better")
_AS3 = ("report the spread; the user decides between choosing a run on the dev set, averaging adapters, more data, or 1.7B as base; no new "
        "run without a prereg")
_AS9 = "report the rates; the user decides between a new draw and stopping; no new run without a prereg"
TABLE = {
    ("reads", "every run better"): (1, "a trained 0.6B reader reads the other family's text, one sentence per call",
                                     "the user's decision: (a) is the reader for Z4's reading step"),
    ("reads", "not every run better"): (2, "the trained reader reads, but is not shown better than the untrained 1.7B in every run",
                                        "the user's decision"),
    ("reads in most runs", "every run better"): (3, "the recipe reaches the bar in most runs and beats 1.7B in every run", _AS3),
    ("reads in most runs", "not every run better"): (4, "the recipe reaches the bar in most runs, but not every run beats 1.7B", _AS3),
    ("reads in few runs", "every run better"): (5, "training beats 1.7B in every run; the bar is reached only in few runs", _AS3),
    ("reads in few runs", "not every run better"): (6, "the bar is reachable, the recipe is unreliable", _AS3),
    ("does not read", "every run better"): (7, "training helps, but not enough",
                                            "report the per-sentence rate per run against 0.981 / 0.992; the user decides"),
    ("does not read", "not every run better"): (8, "no transfer: training on other writers does not carry over to this writer",
                                                "report per class; the user decides"),
    ("cannot be decided", "every run better"): (9, "training beats 1.7B; whether it reaches the bar cannot be decided on this draw", _AS9),
    ("cannot be decided", "not every run better"): (10, "neither a gain over 1.7B in every run nor the bar can be shown on this draw", _AS9),
}


def row_of(e2, e1, b1_e2=None):
    """(row number, reading, next step); row 2 names B1's own E2 as the prereg says"""
    n, reading, step = TABLE[(e2, e1)]
    if n == 2 and b1_e2 is not None:
        reading += ("; B1 reads as well: the gap did not reproduce on this draw" if b1_e2 == "reads" else f"; B1's own E2: {b1_e2}")
    return n, reading, step


def falsified(tq_rates):
    """the mechanism falsifier: every Tq run below 95 % exact on two-fact sentences while at or above 99 % on one-fact sentences;
    tq_rates = [(two_exact, two_n, one_exact, one_n)] per run"""
    return bool(tq_rates) and all(tn > 0 and on > 0 and te < 0.95 * tn and oe >= 0.99 * on for te, tn, oe, on in tq_rates)


def dump(rows_):
    return C.dump(rows_)
