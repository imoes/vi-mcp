"""MCP qualification → sleep → pinned top-20 ranking, without a model server."""
import numpy as np
import pytest

from vi_mcp import (agent_qualify, agent_weights as aw, classify, company_adapter as ca, config,
                    intuition, memory as g, qualify, query_adapter as qa, session, tools, vector)


@pytest.fixture
def company(gd, monkeypatch, tmp_path):
    d = 16
    c = dict(model="test", indexes=["global"], passed={"global"}, sha="base", props_sha="props", url_sha="url",
             w=np.diag([1.] * 8 + [2.] * 8), b=np.zeros(d))
    monkeypatch.setattr(ca, "SWITCH", tmp_path / "switch")
    ca.SWITCH.touch()
    monkeypatch.setattr(ca, "settings", lambda: c)
    monkeypatch.setattr(ca, "DIM", d)
    monkeypatch.setattr(ca, "feedback", lambda *a, **kw: None)
    vector._table()
    return c


def example(i):
    name = f"project{i}"
    o = g.new_object("insight", f"The nightly backup of {name} runs at midnight with restic and keeps seven daily snapshots.",
                     ["topic:uptime", "tool:Bash"], {}, instance="writer", visibility="internal", oid=f"insight:fixture{i}")
    pairs = [{"question": q, "answer": a} for q, a in (
        (f"When does the nightly backup of {name} run?", "at midnight"),
        (f"Which tool backs up {name}?", "restic"),
        (f"How many snapshots are kept for {name}?", "seven daily snapshots"))]
    return o, pairs


def test_feedback_to_agent_only(company, monkeypatch):
    for name in ("on_search", "queue_pairs"):
        monkeypatch.setattr(classify, name, lambda *_: pytest.fail("no classifier"))
    o, pairs = example(0)
    qualify.on_access([o])
    assert not agent_qualify.feedback_tasks(config.OPEN, [o.id])
    with session.on_behalf(session.begin("reader", "t")):
        v = intuition.before("Bash", {"command": "uptime"}, "reader", False)
        bid = v["vorher_id"]
        inline = tools.call_tool("vi_after", dict(tool="Bash", ok=True, before_id=bid, used=[]), "reader", False)
        assert f"{o.id} (pairs, labels)" in inline

        def feedback(**args):
            return tools.call_tool("vi_feedback", dict(before_id=bid, **args), "reader", False)
        assert f"{o.id} (pairs, labels)" in feedback(used=[])
        assert "QUALIFY" in tools.call_tool("vi_object", dict(id=o.id), "reader", False)
        tools.call_tool("vi_qualify", dict(id=o.id, answers="how", memory="procedure"), "reader", False)
        assert f"{o.id} (pairs)" in feedback(grades={o.id: 2})
        tools.call_tool("vi_qualify", dict(id=o.id, pairs=pairs), "reader", False)
        assert "QUALIFY" not in feedback(used=[])
        cur = g.load(o.id)
        cur.text += " Updated."
        g.save(cur)
        assert "(pairs)" in feedback(used=[])
    assert aw.run()["state"] == "skipped"


def test_fit_and_promotion(company, monkeypatch):
    rng = np.random.default_rng(42)
    table = {}
    for i in range(260):
        o, pairs = example(i)
        agent_qualify.apply(o.id, dict(pairs=pairs, answers="how", memory="procedure"), "reader")
        h = rng.normal(size=ca.DIM)
        vector.save(o.id, h, "test", o.text)
        for p in pairs:
            q = rng.normal(size=ca.DIM) * 2
            q[:8] = h[:8] * 3
            table[p["question"]] = q.tolist()
    monkeypatch.setattr(vector, "embed_fn", lambda texts: [table[t] for t in texts])
    ids, m, held, train, test = aw._corpus(company)
    assert all(not e["positives"] & held for e in train)
    assert all(e["positives"] <= held for e in test)
    assert not {e["query"] for e in test}.intersection(e["query"] for e in train)
    # A missing shortlist candidate cannot be rescued by any reordering.
    target = next(iter(test[0]["positives"]))
    q0 = test[0]["query"]
    zero = aw._scores(test[:1], {q0: -m[ids.index(target)]}, {q0: m[ids.index(target)]},
                      {target: ids.index(target)}, m, [1., -1.])
    assert not zero.any()
    qa.query_vectors([q0], "native")
    r = aw.run()
    print(r)
    assert qa.prune_vectors([], "native") == 1  # training did not discard another model's cache
    assert r["state"] == "accepted" and r["candidate_mrr"] > r["base_mrr"]
    assert qa.state() == "off" and aw.current(dict(company, sha="changed")) is None
    scale = aw.current(company)
    q = np.asarray(table[test[0]["query"]])
    hits = [(oid, 1.) for oid in ids[:20]]
    ranked = ca.reorder(q, hits)
    assert ranked != hits and [k for k, _ in ranked] == [ids[i] for i in np.argsort(-(m[:20] @ ((q @ company["w"]) * scale)))]
    assert aw.run()["state"] == "retained"
    np.testing.assert_array_equal(aw.current(company), scale)


def test_sleep_uses_agent_training_and_preserves_manual_labels(company, monkeypatch):
    from vi_mcp import sleep_cycle
    o, pairs = example(77)
    agent_qualify.apply(o.id, dict(pairs=pairs, answers="how", memory="procedure"), "reader")
    first = g.load(o.id).data["qa"]
    r = agent_qualify.apply(o.id, dict(pairs=pairs[:1], answers="what", memory="fact"), "late")
    assert r["pairs"]["kept"] == 0
    assert g.load(o.id).data["qa"] == first and g.load(o.id).data["class"]["answers"] == "how"
    monkeypatch.setattr(vector, "available", lambda: True)
    monkeypatch.setattr(vector, "embed_fn", lambda ts: [[1.] * ca.DIM for t in ts])
    monkeypatch.setattr(classify, "configured", lambda: False)
    monkeypatch.setattr(qa, "run", lambda *_: pytest.fail("native adapter training"))
    report = sleep_cycle.run("agent test").data["schritte"]
    assert report["8m_agent_weights"]["state"] == "skipped"
    assert not {"8f_klassifizieren", "8i_trainingspaare", "8n_search_questions"} & report.keys()


def test_exclusions_and_shared_sources(company, monkeypatch):
    items = []
    for i in range(7):
        o, pairs = example(i)
        o.data["source"] = f"https://example.org/article/{i // 2} · Version {i}"
        g.save(o)
        agent_qualify.apply(o.id, dict(pairs=pairs, answers="how", memory="procedure"), "reader")
        vector.save(o.id, np.ones(ca.DIM), "test", o.text)
        items.append(g.load(o.id))
    items[2].visibility = "private"
    items[3].data["source"] = "stackexchange"
    items[4].mode = "withdrawn"
    items[5].data["content"] = "changed"
    for o in items[2:6]:
        g.save(o)
    monkeypatch.setattr(aw.dataset, "_eval_hold_out", lambda: ({items[6].id}, set(), set()))
    monkeypatch.setattr(qa, "_held_out", lambda group: group.endswith("/0"))
    ids, _, held, train, test = aw._corpus(company)
    assert set(ids) == {items[i].id for i in (0, 1, 5)}
    assert held == {items[0].id, items[1].id} and len(test) == 1 and not train
