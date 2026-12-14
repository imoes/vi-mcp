"""kit41 C11: tests of family_c11.py on synthetic words only (no file is read).      usage: test_family_c11.py      -> "ALL OK" """
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import family_c11 as F  # noqa: E402

TRAINED = "instance statement origin evidence contributes supports against for reports external source kind from says denotes".split()
# held-out word: relatives that must be banned
PAIRS = {"denies": "deny denied denying denial denials deniable undeniable", "contradicts": "contradict contradicted contradiction contradictory",
         "refutes": "refute refuted refutation irrefutable", "repudiated": "repudiate repudiation repudiates", "rebuts": "rebut rebutted rebuttal",
         "disputes": "dispute disputed disputable indisputable disputation", "belies": "belie belied belying", "gainsays": "gainsay gainsaid gainsaying",
         "undercuts": "undercut undercutting", "impugned": "impugn impugns impugnment", "opposes": "oppose opposition opposing opponent",
         "affirms": "affirm affirmation affirmative", "endorses": "endorse endorsement", "defies": "defy defied defiance defiant",
         "testifies": "testify testimony testimonial", "upholds": "uphold upheld upholding", "proves": "proof prove proven", "withstands": "withstood",
         "bears": "bore borne bearing", "backs": "back backed backing", "speaks": "spoke spoken speech", "negates": "negation negate",
         "objects": "object objection", "rejects": "rejection rejected", "verifies": "verify verification verified", "cites": "citing citation",
         "dismisses": "dismissal dismiss", "invalidates": "invalid invalidation", "corroborates": "corroboration", "upheld": "uphold upholds"}


def check(name, got, want):
    if got != want:
        sys.exit(f"FAIL {name}: got {got}, want {want}")


n = 0
for h, rel in PAIRS.items():
    b = F.Ban(TRAINED, [h])
    for w in [h, *rel.split()]:
        check(f"{h} bans {w}", b.banned(w), True)
        n += 1
    for w in TRAINED:
        check(f"{h} leaves the trained word {w}", b.banned(w), False)
# an unrelated trained word that begins alike does not make a held-out word trained
check("contributes does not train contradicts", F.Ban(["contributes"], ["contradicts"]).banned("contradiction"), True)
check("another form does not train it either", F.Ban(["denied"], ["denies"]).banned("denial"), True)
check("a trained word is not held out", F.Ban(["denies"], ["denies"]).banned("denial"), False)
# clearly unrelated words stay free
for h, w in (("denies", "weakens"), ("contradicts", "weakens"), ("refutes", "challenges"), ("belies", "strengthens"), ("rebuts", "questions")):
    check(f"{h} leaves {w}", F.Ban(TRAINED, [h]).banned(w), False)
check("upper case", F.Ban(TRAINED, ["denies"]).banned("Denial"), True)
check("nothing held out, nothing banned", F.Ban(TRAINED, TRAINED).banned("denial"), False)
check("names are masked", F.words("Instance x denies s1 via fam_a, url_b and rag."), ["instance", "denies", "via", "and"])
# the named gap, so that nobody relies on it
check("doubt does not ban dubious (named limit)", F.Ban(TRAINED, ["doubts"]).banned("dubious"), False)
print(f"{n} pairs, ALL OK")
