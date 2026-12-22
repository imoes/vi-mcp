import z12_l1b_balance_check as B
from test_z12_l1b_slot_rule import G, IT


def test_a_wrong_link_counts_in_a_solved_item_too():
    lost = G.replace("s1(X,Y) :- p2(X,Y).\n", "")
    assert B.rates({"a": IT}, [{"id": "a", "gen": lost, "info": True}])["union"] == [1, 0, 1]
    assert B.rates({"a": IT}, [{"id": "a", "gen": lost, "info": False}])["union"] == [1, 1, 1]
    assert B.rates({"a": IT}, [{"id": "a", "gen": G, "info": False}])["inv"] == [0, 0, 1]


def test_exactly_half_in_two_of_three_seeds_is_support():
    g = [[20, 0, 100]] * 3
    assert B.supported([[10, 0, 100], [10, 0, 100], [90, 0, 100]], g)
    assert not B.supported([[10, 0, 100], [11, 0, 100], [11, 0, 100]], g)
