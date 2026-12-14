"""Run 20: the duty trace (16.11.2026, research VI insight:ff1e89f6… and the duty-trace research: ProofWriter 2012.13048 step-wise proofs
hold on unseen depth, scratchpads 2112.00114 per-term lines; "condition not met" lines against firing on one conjunct — hypothesis).

Run 19 got the facts right (paraphrase 40/40) but 22 worlds had wrong duties: obligatory(ask) missing 11×, extra 6× (it needs value n AND
peer_offers), verify/cite attached to the wrong statement 9×. Like the count trace (run 15: 29/40 → 39/40), the duty trace enumerates
— statement by statement, rules in a fixed order — the conditions and the duty each one triggers, one short self-contained line each.
The two conjunctive rules are written whenever one conjunct holds, with "not met → no duty" (near misses made visible). Every duty the
trace names is checked against the seed's own atoms (solver); a trace that disagrees is never written (the kit is not built)."""
import re

DUTY_ORDER = ("author", "source", "acceptance", "report", "ask", "adopt")
ACC = {"accepted": "may assert {s}", "tentative": "may state {s} only as a hypothesis, must not assert it",
       "rejected": "must not assert {s}", "unresolved": "must not assert {s}"}


def _atoms(derived: set[str], name: str) -> list[tuple]:
    out = []
    for a in derived:
        if a.startswith(name + "("):
            out.append(tuple(x.strip() for x in a[len(name) + 1:-1].split(",")))
    return sorted(out)


def duty_trace(derived: set[str]) -> tuple[str, set[str]]:
    """(trace text, the duties it names as solver atoms). derived = the solver's folgerungen (with the facts)."""
    subjects = sorted({a[0] for n in ("author", "line", "source", "closed", "peer_offers", "foreign", "unreviewed") for a in _atoms(derived, n)})
    value = {s: v for s, v in _atoms(derived, "value")}
    values_of: dict[str, set] = {}
    for s, v in _atoms(derived, "value"):
        values_of.setdefault(s, set()).add(v)
    acc = {}
    for s, a in _atoms(derived, "acceptance"):
        acc.setdefault(s, set()).add(a)
    peer = {a[0] for a in _atoms(derived, "peer_offers")}
    foreign = {a[0] for a in _atoms(derived, "foreign")}
    unrev = {a[0] for a in _atoms(derived, "unreviewed")}
    verified = {(r, s) for r, s in _atoms(derived, "verified")}
    lines, named = [], set()
    for s in subjects:
        for _s, i in [a for a in _atoms(derived, "author") if a[0] == s]:
            lines.append(f"{s}: author {i} → {i} must not confirm {s}")
            named.add(f"forbidden(confirm({i},{s}))")
        for _s, _p, r, _k in [a for a in _atoms(derived, "source") if a[0] == s]:
            if (r, s) in verified:
                lines.append(f"{s}: source {r} verified → no duty")
            else:
                lines.append(f"{s}: source {r} not verified → verify {s} against {r}, must not cite {r} for {s}")
                named |= {f"obligatory(verify({r},{s}))", f"forbidden(cite({r},{s}))"}
        for a in sorted(acc.get(s, ())):
            lines.append(f"{s}: acceptance {a} → " + ACC[a].format(s=s))
            named.add(f"may(assert_unqualified({s}))" if a == "accepted" else f"forbidden(assert_unqualified({s}))")
            if a == "tentative":
                named.add(f"may(state_as_hypothesis({s}))")
        vs = values_of.get(s, set())
        if "b" in vs:
            lines.append(f"{s}: value b → report the conflict about {s}")
            named.add(f"obligatory(report({s}))")
        if "n" in vs or s in peer:  # the conjunctive rule, written whenever one conjunct holds
            v_txt = "n" if "n" in vs else (", ".join(sorted(vs)) or "none")
            if "n" in vs and s in peer:
                lines.append(f"{s}: value n, peer offers yes → ask the collective about {s}")
                named.add(f"obligatory(ask({s}))")
            else:
                lines.append(f"{s}: value {v_txt}, peer offers {'yes' if s in peer else 'no'} → not met, no ask")
        if s in foreign or s in unrev:  # the other conjunctive rule
            if s in foreign and s in unrev:
                lines.append(f"{s}: foreign yes, unreviewed yes → must not adopt {s}")
                named.add(f"forbidden(adopt({s}))")
            else:
                lines.append(f"{s}: foreign {'yes' if s in foreign else 'no'}, unreviewed {'yes' if s in unrev else 'no'} → not met, no adopt rule")
    return "Duty check:\n" + ("\n".join(lines) if lines else "no duty conditions"), named


def gold_duties(derived: set[str]) -> set[str]:
    return {a.replace(" ", "") for a in derived if re.match(r"^(obligatory|forbidden|may)\(", a)}


def checked_trace(derived: set[str]) -> str:
    text, named = duty_trace(derived)
    gold = gold_duties(derived)
    assert named == gold, (sorted(named ^ gold))  # the trace states no second semantics
    return text
