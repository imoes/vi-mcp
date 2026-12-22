import z12_l1b_slot_rule as Z

G = "s1(X,Y) :- p1(X,Y).\ns1(X,Y) :- p2(X,Y).\ns2(X,Y) :- p3(Y,X).\ns9(X,Y) :- s1(X,Y).\ns9(X,Y) :- s9(X,Z), s2(Z,Y).\nanswer(Y) :- s9(e1,Y), q1(Y)."
IT = {"id": "a", "G": G, "rules": {"T": "s9", "L1": {"name": "s1", "form": "union"}, "L2": {"name": "s2", "form": "inv"}}}


def rec(gen, info):
    return [{"id": "a", "gen": gen, "info": info}]


def test_a_lost_branch_counts_only_in_a_failed_item():
    lost = G.replace("s1(X,Y) :- p2(X,Y).\n", "")
    assert Z.count({"a": IT}, rec(lost, False))["union"] == (1, 1)
    assert Z.count({"a": IT}, rec(lost, True))["union"] == (0, 1)
    assert Z.count({"a": IT}, rec(lost, False))["inv"] == (0, 1)


def test_order_and_spaces_do_not_matter_and_names_do_not_bleed():
    other = "\n".join(reversed(G.replace(" :- ", ":-").splitlines())) + "\ns11(X,Y) :- p1(Y,X)."
    assert all(w == 0 for w, _ in Z.count({"a": IT}, rec(other, False)).values())


def test_two_of_three_seeds_at_the_bar():
    assert Z.enters([{"union": (5, 100)}, {"union": (5, 100)}, {"union": (0, 100)}]) == ["union"]
    assert Z.enters([{"union": (50, 100)}, {"union": (4, 100)}, {"union": (4, 100)}]) == []
