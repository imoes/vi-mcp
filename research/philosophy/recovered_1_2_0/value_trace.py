"""Run 22: the value line (16.11.2026). Run 20's three invented certainties (3/433) gave a firm value and an acceptance to a statement whose
view was NOT closed — in kollektiv 1.2.0 one-sided lines give a value only over a closed view (absent_pos/absent_neg need closed(S)), so
without closed(S) only conflicting lines give a value (b). The step from totals to value was the last one without a written trace.
The value check writes, statement by statement, support yes/no, opposition yes/no, closed yes/no → the value (or "no value") and the
acceptance with its reason; every value and acceptance it names is checked against the seed's own atoms (never a second semantics)."""
import re


def _atoms(derived: set[str], name: str) -> list[tuple]:
    out = []
    for a in derived:
        if a.startswith(name + "("):
            out.append(tuple(x.strip() for x in a[len(name) + 1:-1].split(",")))
    return sorted(out)


SUBJECT_FACTS = ("author", "line", "source", "closed", "peer_offers", "foreign", "unreviewed")
ACC_WHY = {("t", "accepted"): "support from two origins → accepted", ("t", "tentative"): "support from one origin → tentative",
           ("f", "rejected"): "opposition from two origins → rejected", ("f", "tentative"): "opposition from one origin → tentative",
           ("b", "unresolved"): "unresolved", ("n", "unresolved"): "unresolved"}


def value_trace(derived: set[str]) -> tuple[str, set[str]]:
    subjects = sorted({a[0] for n in SUBJECT_FACTS for a in _atoms(derived, n)})
    one = lambda n: {a[0] for a in _atoms(derived, n)}  # noqa: E731
    pos, neg, closed = one("pos"), one("neg"), one("closed")
    vals: dict[str, set] = {}
    for s, v in _atoms(derived, "value"):
        vals.setdefault(s, set()).add(v)
    accs: dict[str, set] = {}
    for s, a in _atoms(derived, "acceptance"):
        accs.setdefault(s, set()).add(a)
    lines, named = [], set()
    for s in subjects:
        head = f"{s}: support {'yes' if s in pos else 'no'}, opposition {'yes' if s in neg else 'no'}, closed {'yes' if s in closed else 'no'}"
        if s in pos and s in neg:
            v = "b"
        elif s in closed:
            v = "t" if s in pos else "f" if s in neg else "n"
        else:
            v = None
        if v is None:
            why = "no value (lines on one side need a closed view)" if (s in pos or s in neg) else "no value (no lines, view not closed)"
            lines.append(f"{head} → {why}")
            continue
        named.add(f"value({s},{v})")
        acc = sorted(accs.get(s, ()))
        parts = []
        for a in acc:
            named.add(f"acceptance({s},{a})")
            parts.append(ACC_WHY.get((v, a), a))
        lines.append(f"{head} → {v}" + (f"; {', '.join(parts)}" if parts else ""))
    return "Value check:\n" + ("\n".join(lines) if lines else "no statements"), named


def gold_values(derived: set[str]) -> set[str]:
    return {a.replace(" ", "") for a in derived if re.match(r"^(value|acceptance)\(", a)}


def checked_value_trace(derived: set[str]) -> str:
    text, named = value_trace(derived)
    gold = gold_values(derived)
    assert named == gold, sorted(named ^ gold)  # the trace states no second semantics
    return text
