"""PREREG_CT_Z12_RLVR (draft): the code parts of the RL pilot. Everything here is code (project rule of 06.12.2026); the trained
model only writes programs, clingo derives and checks.

- Rewards (§4): reward_v (amended 07.12.2026: semantic = right on the item and on 20 random fact sets; reward_item = the
  item-only check, logged for comparison), reward_r (seeded Bernoulli(0.5) per response, content-
  independent), reward_f (clingo parses it and it defines answer/1).
- GRPO advantage (§5): group-normalised; a group with equal rewards gets zero advantage.
- Prompt draw and signal check (§3): seeded draw from the pool-worded training items; share of mixed-reward groups.
- Collapse monitor (§5): stop if the mean program length stays below 0.5 x its step-0 value for 3 consecutive logged steps.
- Reward-hacking monitor (§4): item-correct (reward_item) but not semantic (s2_score.semantic on 20 fact sets).
- pass@k (§6): the unbiased estimator of Chen et al. 2021, bootstrap over items, solvable-set table, the §7 classification.
- Start adapters (§8): sha256 checked before loading.
Pure functions; the trainer loop is chosen in the smoke test (TRL GRPOTrainer or an own loop) and calls these."""
import hashlib
import math
import random
import re
import statistics

import s2_score

ANSWER_HEAD = re.compile(r"(?m)^\s*answer\s*\(\s*[A-Za-z_]\w*\s*\)\s*(:-|\.)")
START_ADAPTER_SHA = {  # CT-S2 GR, located on the 3070 host 06.12.2026 (ct-s2-main/runs/GR_s<s>/adapter)
    0: "542e764e2ce8d0c0ce46f96312cadb399c455951d819cd9ad8118c5c408ea783",
    1: "a476b5f52631e0825525f9ffcb730b65926df0ad3aa53d18a8d3910221ad46ea",
    2: "d8d19b37eaf9166df24b79a56ee1612f57e9f58d620395f3d346eed4d5dfe520",
}


# ---------- rewards (§4) ----------
_SEM = {}


def semantic(item, prog):
    """s2_score.semantic, cached per (item id, program): reward, hack monitor and pair log ask for the same sample"""
    key = (item["id"], prog)
    if key not in _SEM:
        if len(_SEM) > 50_000:
            _SEM.clear()
        _SEM[key] = s2_score.semantic(item, prog)
    return _SEM[key]


def reward_item(item, prog):
    """1 iff clingo solves program + the item's facts and the answer/1 set equals the gold answer (the draft's V before 07.12.2026;
    now a logged comparison only)"""
    st, ans = s2_score.solve(prog + "\n" + item["facts_prog"])
    return int(st == "ok" and ans == [item["answer"]])


def reward_v(item, prog):
    """amendment 07.12.2026 (user: "Bedeutung prüfen"): 1 iff the program is right on the item AND agrees with the gold program on
    all K = 20 random fact sets (s2_score.semantic)"""
    return int(semantic(item, prog)["semantic"])


def reward_r(seed, step, prompt_idx, sample_idx, p=0.5):
    """Bernoulli(p) per response, independent of the content (Shao et al. App. B); seed string fixed by the prereg"""
    rnd = random.Random(f"ct-z12-rlvr:R:{seed}:{step}:{prompt_idx}:{sample_idx}")
    return int(rnd.random() < p)


def reward_f(item, prog):
    """1 iff clingo accepts the program with the item's facts (no error) and a rule or fact defines answer/1"""
    st, _ = s2_score.solve(prog + "\n" + item["facts_prog"])
    return int(st != "error" and bool(ANSWER_HEAD.search(prog)))


def hacked(item, prog):
    """reward-hacking monitor: item-correct but not semantic on the 20 fact sets (what the amended V refuses)"""
    return bool(reward_item(item, prog)) and not semantic(item, prog)["semantic"]


# ---------- GRPO (§5) ----------
def advantages(rewards):
    """group-normalised advantage (r - mean) / std; all-equal group -> zeros"""
    m = statistics.fmean(rewards)
    sd = statistics.pstdev(rewards)
    return [0.0] * len(rewards) if sd == 0 else [(r - m) / sd for r in rewards]


# ---------- prompts and signal check (§3) ----------
def draw_prompts(items, n, tag="ct-z12-rlvr:prompts"):
    return random.Random(tag).sample(items, n)


def mixed_share(groups):
    """share of groups whose rewards are not all equal"""
    return sum(len(set(g)) > 1 for g in groups) / len(groups)


def signal_ok(groups, threshold=0.30):
    return mixed_share(groups) >= threshold


# ---------- collapse monitor (§5) ----------
class CollapseMonitor:
    def __init__(self, frac=0.5, patience=3):
        self.frac, self.patience, self.base, self.low = frac, patience, None, 0

    def update(self, mean_len):
        """-> True when the run must stop as collapsed"""
        if self.base is None:
            self.base = mean_len
            return False
        self.low = self.low + 1 if mean_len < self.frac * self.base else 0
        return self.low >= self.patience


# ---------- pass@k (§6, §7) ----------
def pass_at_k(n, c, k):
    """unbiased estimator 1 - C(n-c, k) / C(n, k) (Chen et al. 2021)"""
    if k > n:
        raise ValueError("k > n")
    if n - c < k:
        return 1.0
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


def mean_pass_at_k(counts, n, k):
    return statistics.fmean(pass_at_k(n, c, k) for c in counts)


def bootstrap_diff(counts_a, counts_b, n, k, reps=10_000, tag="ct-z12-rlvr:boot"):
    """paired bootstrap over items of mean pass@k(b) - mean pass@k(a) -> (point, lo95, hi95)"""
    rnd = random.Random(tag)
    pa = [pass_at_k(n, c, k) for c in counts_a]
    pb = [pass_at_k(n, c, k) for c in counts_b]
    idx = range(len(pa))
    diffs = sorted(statistics.fmean(pb[i] - pa[i] for i in (rnd.choice(idx) for _ in idx)) for _ in range(reps))
    return statistics.fmean(pb) - statistics.fmean(pa), diffs[int(0.025 * reps)], diffs[int(0.975 * reps) - 1]


def solvable_table(counts_start, counts_ckpt):
    """Yue Table 2: items solved (c > 0 of n) by both, only start, only checkpoint, neither"""
    t = {"both": 0, "only_start": 0, "only_ckpt": 0, "neither": 0}
    for a, b in zip(counts_start, counts_ckpt, strict=True):
        t[("both" if b else "only_start") if a else ("only_ckpt" if b else "neither")] += 1
    return t


def classify(counts_start, counts_ckpt, n, reps=10_000):
    """§7: expansion | sharpening | no change, for a checkpoint against the start"""
    d64, lo64, _ = bootstrap_diff(counts_start, counts_ckpt, n, 64, reps)
    d1, lo1, _ = bootstrap_diff(counts_start, counts_ckpt, n, 1, reps)
    t = solvable_table(counts_start, counts_ckpt)
    if d64 > 0 and lo64 > 0 and t["only_ckpt"] > t["only_start"]:
        return "expansion"
    # Not expansion: pass@64 may still rise a little near the ceiling on items that were already solvable, which is sharpening
    # (found by test_solvable_table_and_classify on synthetic counts, 06.12.2026; draft §7 reworded accordingly).
    if d1 > 0 and lo1 > 0:
        return "sharpening"
    return "no change"


# ---------- start adapters (§8) ----------
def check_adapter(path, seed):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    if h.hexdigest() != START_ADAPTER_SHA[seed]:
        raise SystemExit(f"start adapter of seed {seed} has sha {h.hexdigest()}, expected {START_ADAPTER_SHA[seed]}")
    return True
