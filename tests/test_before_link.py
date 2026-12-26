"""Z7 C0 (04.12.2026): a vi_after links to its vi_before by a client-supplied id, so a vi_before that timed out at the client no
longer leaves the after unlinked and the before open until it is closed an hour later as ok:unknown. vi_after records its link class
(linked / id_not_open / no_id), and vi_stats counts them — "no id" falling to about 0 is the check of the fix."""
from vi_mcp import intuition, usage_stats
from vi_mcp import memory as g


def _exp(r):
    return g.load(r["experience"])


def test_a_client_id_is_used_and_links_the_after(gd):
    v = intuition.before("Bash", {"command": "ls"}, "a", None, [], "0123456789abcdef")
    assert v["before_id"] == "0123456789abcdef"
    r = intuition.after("Bash", {"command": "ls"}, True, 5, None, "x", "0123456789abcdef", "a")
    b = _exp(r).data["before"]
    assert b["link"] == "linked" and not b.get("without_before") and b["id"] == "0123456789abcdef"


def test_a_malformed_client_id_is_replaced_and_the_link_classes_are_named(gd):
    v = intuition.before("Bash", {"command": "ls"}, "a", None, [], "not-hex; DROP")
    assert v["before_id"] != "not-hex; DROP" and intuition.CLIENT_ID.fullmatch(v["before_id"])
    lost = intuition.after("Bash", {"command": "pwd"}, True, 5, None, "x", "fedcba9876543210", "a")  # its before never arrived
    none = intuition.after("Bash", {"command": "pwd"}, True, 5, None, "x", None, "a")
    assert _exp(lost).data["before"]["link"] == "id_not_open" and _exp(none).data["before"]["link"] == "no_id"
    intuition.after("Bash", {"command": "ls"}, True, 5, None, "x", v["before_id"], "a")
    line = usage_stats._link_line(1)
    assert "3 vi_after — linked 1, id not open 1, no id 1" in line
