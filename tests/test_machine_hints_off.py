"""Z7k (0.84.0): leave the hints the server wrote itself out before actions, for named instances only — PREREG_Z7K_MACHINE_HINTS
§3, the user's choice (b) of 13.12.2026 (the coding agent only). Default off; counted and logged, never silent."""
import json

from vi_mcp import config, intuition, learning
from vi_mcp import memory as g


def _hint(text, instance, tags=("tool:rsync",), kind="insight"):
    return g.new_object(kind, text, list(tags), {"source": "t"}, instance=instance, importance=3)


def _before(monkeypatch, instance, off_for=()):
    monkeypatch.setattr(intuition, "MACHINE_HINTS_OFF_FOR", frozenset(off_for))
    monkeypatch.setattr(intuition, "HOLD_BACK", 0.0)
    monkeypatch.setattr(learning, "EPSILON", 0.0)
    return intuition.before("rsync", {"src": "a"}, instance, False)


def test_off_by_default_shows_machine_made_hints(gd, monkeypatch):
    m = _hint("rsync solution from an episode: --partial resumes", g.SERVER_INSTANCE, ("tool:rsync", "origin:episode"))
    assert intuition.MACHINE_HINTS_OFF_FOR == frozenset()
    z = _before(monkeypatch, "a")["zugriff"]
    assert m.id in z["shown"] and "machine_left_out" not in z and "machine_filter" not in z


def test_left_out_for_the_named_instance_and_the_next_moves_up(gd, monkeypatch):
    machine = [_hint(f"rsync solution {i}: --append-verify after an abort {i}", g.SERVER_INSTANCE, ("tool:rsync", "origin:episode"))
               for i in range(4)]
    agent = _hint("rsync over ssh: use -e 'ssh -p 2222' for a non-standard port", "a")
    r = _before(monkeypatch, "a", {"a"})
    z = r["zugriff"]
    assert not set(z["shown"]) & {o.id for o in machine}
    assert agent.id in z["shown"]  # moved up into a freed place
    assert z["machine_filter"] == "on" and sorted(z["machine_left_out"]) == sorted(o.id for o in machine)  # logged per action
    assert any("written by the memory itself, left out for this client" in h for h in r["hinweise"])  # counted in the hint line


def test_the_filter_state_is_logged_on_every_action_of_a_configured_instance(gd, monkeypatch):
    agent = _hint("rsync over ssh: -e 'ssh -p 2222' for a non-standard port", "a")
    z = _before(monkeypatch, "a", {"a"})["zugriff"]
    assert agent.id in z["shown"]
    assert z["machine_filter"] == "on" and z["machine_left_out"] == []  # on, nothing to drop — not a missing field
    z = _before(monkeypatch, "b", {"a"})["zugriff"]
    assert "machine_filter" not in z and "machine_left_out" not in z  # an unconfigured instance logs neither


def test_other_instances_are_unchanged(gd, monkeypatch):
    m = _hint("rsync repeated-error rule: check free space first", g.SERVER_INSTANCE, ("tool:rsync", "rule_kind:repeated-error"))
    z = _before(monkeypatch, "b", {"a"})["zugriff"]
    assert m.id in z["shown"] and "machine_left_out" not in z


def test_imports_network_and_pages_are_not_machine_made(gd, monkeypatch):
    manual = _hint("rsync manual: --partial keeps partially transferred files", g.SERVER_INSTANCE, ("tool:rsync", "knowledge_kind:manual"))
    net = _hint("rsync tip from the network: --inplace for large files", g.SERVER_INSTANCE, ("tool:rsync", "origin:p2p"))
    agent = _hint("rsync: a trailing slash on the source copies its contents", "a")
    assert not intuition.machine_made(manual) and not intuition.machine_made(net) and not intuition.machine_made(agent)
    sol = _hint("rsync solution: retry with --timeout", g.SERVER_INSTANCE, ("tool:rsync", "origin:episode"))
    assert intuition.machine_made(sol)
    z = _before(monkeypatch, "a", {"a"})["zugriff"]
    assert z["machine_left_out"] == [sol.id]


def test_error_hints_after_a_failure_stay(gd, monkeypatch):
    sol = _hint("pkill -f matches its own shell: exit 144, use pgrep first", g.SERVER_INSTANCE,
                ("tool:Bash", "topic:pkill", "error:exit-144", "origin:episode"))
    monkeypatch.setattr(intuition, "MACHINE_HINTS_OFF_FOR", frozenset({"a"}))
    hints = intuition.error_hints("Bash", {"command": "pkill -f server"}, "Exit code 144", "a")
    assert any(sol.id in h for h in hints)


def test_config_accepts_only_a_list_of_names(tmp_path):
    def load(raw):
        p = tmp_path / "c.json"
        p.write_text(json.dumps(raw))
        return config.load(p).machine_hints_off_for
    assert load({}) == ()
    assert load({"machine_hints_off_for": ["claude-code", " claude-code ", ""]}) == ("claude-code",)
    assert load({"machine_hints_off_for": "claude-code"}) == ()  # a string is off, never on by accident
    assert load({"machine_hints_off_for": [1, None]}) == ()
