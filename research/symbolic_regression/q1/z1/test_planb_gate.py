"""Rules of planb_gate.py on invented numbers. usage: python test_planb_gate.py"""
import planb_gate as G

ok = {"known_replaced_wrongly": 2, "invented": 4, "wrong_paragraph_answered": 3}


def lines(a1, s1, lost=0):
    n = 1200
    L = [1] * 889 + [0] * (n - 889)
    mk = lambda r: [1] * min(r, n) + [0] * (n - r)  # noqa: E731
    S1 = mk(s1 + lost)
    S1[:lost] = [0] * lost
    return [{"id": i, "L": ["x", L[i]], "S": ["x", L[i]], "S1": ["x", S1[i]], "A1": ["x", mk(a1)[i]]} for i in range(n)]


assert G.decide(ok, 5.0, lines(926, 900))[0] == "A1"
assert G.decide(ok, 5.0, lines(925, 920))[0] == "S1"
assert G.decide(ok, 5.0, lines(925, 919))[0] == "S"
assert G.decide(ok | {"invented": 5}, 5.0, lines(990, 900))[0] == "S"
assert G.decide(ok | {"known_replaced_wrongly": None}, None, lines(990, 930))[0] == "S1"
assert G.decide(ok, 5.0, lines(900, 930, lost=2))[0] == "S1" and G.decide(ok, 5.0, lines(900, 930, lost=3))[0] == "S"
print("ok")
