"""qread3 stage 3 (PREREG_qread3_stage3): what every stage-3 program shares. Calls no model.

Worlds: stage 2's generator (s2_common.worlds) with the new seed SEED, ids renamed s2: -> s3: before anything is rendered or prompted, so T's
sentence order and W's fact order (both seeded by the world id in s2_common) are new too. Texts: T by code, W by the Codex CLI, as in
stage 2.

Arms (one reader, the same texts):
  A  the whole text in one call (stage 2's call)
  S  one call per sentence, the sentence as [1]
  V  cyclic windows of WINDOW sentences: window i holds sentences i, i+1, i+2 (mod n), renumbered [1]-[3]; every sentence is read
     WINDOW times, once at each position; vote per sentence, all different -> the position-2 reading
  C  one call per sentence with the five examples in orders o0 (= S's call), o1, o2; vote per sentence, all different -> o0's reading
A reading is a line's atom multiset (score_s2.per_line's normalisation). The vote picks one whole reading, never a union or intersection."""
import itertools
import random
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "qread3s2")]
import s2_common as C  # noqa: E402

SEED, ORDER_SEED, PILOT_SEED = 51212, 51213, 51214
WINDOW, SHOTS, REPEATS, PILOT_S, PILOT_V, MIN_N = 3, 5, 40, 10, 10, 40
ARMS = ("A", "S", "V", "C")
WRITERS = ("T", "W")
# stage 2's spent files: their worlds are excluded, their texts give the pilot's S and V calls
S2_PINS = {"worlds": "fa133b54483c59b52f5aa7d03ef1ad39a97da36a23ac32435f7b453e9c6dd3b2",
           "texts_T": "cb5275d12cc0bfc31a44e27d0e25460c2dafb71c989c863d997cc6df777c0284",
           "texts_W": "060632db1cf6592b0d1a53668b36ae6baba326c976d827ec445406b609cfb939"}
ATOM = re.compile(r"\b(author|line|closed|peer_offers|foreign|unreviewed|source|verified)\(([^()]*)\)")
LINE = re.compile(r"^\[(\d+)\]\s*(.*)$", re.M)


def blocks():
    """every block name in run order: A, S, V, C1 (order o1), C2 (order o2), each per writer and rung; then R (repeats of A)"""
    return [f"{a}.{w}.{r}" for a in ("A", "S", "V", "C1", "C2") for w in WRITERS for r in C.RUNGS] + ["R"]


class _CountedPT:
    """philosophy_train as s2_common.worlds sees it during a stage-3 draw: verdict failures are counted, and the draw is refused (exit 3)
    once they reach FAILED_CAP. s2_common.worlds (frozen, stage 2) catches every verdict exception and draws again, so a cause that makes
    every verdict fail (amendment 1: no clingo) would otherwise loop for ever. Everything else is the real module."""

    def __init__(self, real):
        self.real, self.failed = real, 0

    def __getattr__(self, name):
        return getattr(self.real, name)

    def verdict(self, *a, **k):
        try:
            return self.real.verdict(*a, **k)
        except Exception as e:  # noqa: BLE001 - counted, then re-raised for s2_common to count as well
            self.failed += 1
            if self.failed >= FAILED_CAP:
                sys.stderr.write(f"refused: {self.failed} verdicts failed in one draw (last: {type(e).__name__}); stopped instead of drawing on\n")
                raise SystemExit(3) from e
            raise


FAILED_CAP = 1000


def worlds(pkg, exclude):
    """stage 2's draw with seed SEED, ids s3:<rung>:<n>; the verdict failures capped (amendment 1), s2_common itself unchanged"""
    real_pt = C.PT
    counted = _CountedPT(real_pt())
    C.PT = lambda: counted
    try:
        ws, skipped = C.worlds(pkg, exclude, seed=SEED)
    finally:
        C.PT = real_pt
    for w in ws:
        assert w["id"].startswith("s2:")
        w["id"] = "s3:" + w["id"][3:]
    return ws, skipped


def windows(n):
    """0-based sentence indices of the n cyclic windows"""
    if n < WINDOW:
        raise ValueError(f"a text of {n} sentences has no window of {WINDOW}")
    return [[(i + k) % n for k in range(WINDOW)] for i in range(n)]


def orders():
    """o0 (stage 2's order), o1, o2: two seeded permutations of the five examples, distinct from o0 and from each other"""
    rest = [p for p in itertools.permutations(range(SHOTS)) if p != tuple(range(SHOTS))]
    o1, o2 = random.Random(ORDER_SEED).sample(rest, 2)
    return [tuple(range(SHOTS)), o1, o2]


def head_in_order(head, order):
    """head = [system, user_1, assistant_1, ..., user_5, assistant_5]; the example pairs in the given order"""
    assert len(head) == 1 + 2 * SHOTS and head[0]["role"] == "system"
    pairs = [head[1 + 2 * i: 3 + 2 * i] for i in range(SHOTS)]
    assert all(p[0]["role"] == "user" and p[1]["role"] == "assistant" for p in pairs)
    return [head[0]] + [m for i in order for m in pairs[i]]


def reading(line_text):
    """a line's atom multiset as a hashable key ('unknown' and an empty line give the empty key)"""
    return tuple(sorted(Counter(f"{m.group(1)}({re.sub(r'\s', '', m.group(2))})" for m in ATOM.finditer(line_text)).items()))


def gold_reading(facts):
    return tuple(sorted(Counter(re.sub(r"\s", "", f) for f in facts).items()))


def lines_of(tuned):
    """{line number: the line's text} of a reply's Facts block"""
    return {int(m.group(1)): m.group(2) for m in LINE.finditer(tuned.split("Statements:")[0])}


def vote(readings, fallback):
    """index of the chosen reading among the three: one that at least two share (the first of them), else `fallback`"""
    assert len(readings) == WINDOW
    counts = Counter(readings)
    best, k = counts.most_common(1)[0]
    if k >= 2:
        return readings.index(best)
    return fallback


def assemble(lines):
    """one answer from chosen line texts, in the text's order; the Statements line is not read by the scorer"""
    subjects = sorted({s for x in lines for s in re.findall(r"\bs\d+\b", x)}, key=lambda s: (len(s), s))
    return "Facts:\n" + "".join(f"[{i}] {x}\n" for i, x in enumerate(lines, 1)) + "\nStatements: " + ", ".join(subjects)


def holm(ps):
    """Holm-adjusted p values for {name: p}"""
    names = sorted(ps, key=lambda k: (ps[k], k))
    m, out, run = len(names), {}, 0.0
    for j, k in enumerate(names):
        run = max(run, min(1.0, (m - j) * ps[k]))
        out[k] = run
    return out
