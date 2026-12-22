"""Synthetic fixture for the Z13 / Z13-2 examiner artifact: a fictional inventory with the schema of `kb.lp`, a page store with the
schema `Pages.from_db` reads, templated items with references computed by the frozen `z13_2_kb.reference`, and search rows.
Everything is invented (names under example.test, addresses in 198.51.100.0/24); deterministic.

  python3 z13_2_fixture.py OUT_DIR
  -> OUT_DIR/kb.lp, pages.db, items.jsonl (Z13-2), searches.jsonl, z13_questions.jsonl, z13_searches.jsonl
"""
import json
import random
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from z13_2_kb import Kb2, q, reference  # noqa: E402

SEED = "z13-2-fixture-2026"
DOM = "example.test"
UNITS = ("sshd", "cron", "rsync", "chrony", "nginx", "postfix")
IMAGES = ("fixture/web:1.2", "fixture/db:16", "fixture/cache:7")
OS = ("Debian 12 (fixture), x86_64", "Debian 13 (fixture), x86_64")


def build(out):
    o = Path(out)
    o.mkdir(parents=True, exist_ok=True)
    r = random.Random(SEED)
    nodes = [f"pve{k}" for k in (1, 2, 3)]
    vms = [f"vm{k:02d}" for k in range(1, 25)]
    facts, pages = [], {}

    def page(h, body):
        oid = f"fixture:page-{h}"
        facts.append(f"kb_src({q(h + '.' + DOM)},{q(oid)},\"fixture\").")
        pages[oid] = f"# [KB] {h}.{DOM}\n\n" + body
    placement = {v: nodes[k % 3] for k, v in enumerate(vms)}
    for k, n in enumerate(nodes):
        fq = f"{n}.{DOM}"
        facts += [f"kb({q(fq)},\"pve_role\",\"host\").", f"kb({q(fq)},\"os\",{q(OS[k % 2])}).",
                  f"kb({q(fq)},\"gateway\",\"198.51.100.1\").", f"kb_ip({q(fq)},\"198.51.100.{10 + k}\")."]
        rows = []
        for j, v in enumerate([v for v in vms if placement[v] == n]):
            st = "stopped" if (j + k) % 4 == 0 else "running"
            typ = "lxc" if j % 5 == 0 else "qemu"
            facts.append(f"kb_guest({q(fq)},\"{100 + j}\",\"{typ}\",{q(v)},\"{st}\").")
            rows.append(f"| {100 + j} | {typ} | {v} | {st} |")
        page(n, "## Proxmox Gäste\n\n| VMID | Typ | Name | Status |\n|---|---|---|---|\n" + "\n".join(rows) + "\n")
    for k, v in enumerate(vms):
        fq = f"{v}.{DOM}"
        if k in (3, 10):
            continue                                     # two guests without an inventory page (not inventoried)
        host_attr = placement[v] if k != 7 else nodes[(nodes.index(placement[v]) + 1) % 3]   # one disagreement
        if k not in (5, 17):                             # two pages without pve_host (one_source)
            facts.append(f"kb({q(fq)},\"pve_host\",{q(host_attr)}).")
        facts += [f"kb({q(fq)},\"pve_role\",\"guest\").", f"kb({q(fq)},\"os\",{q(OS[k % 2])}).",
                  f"kb_ip({q(fq)},\"198.51.100.{100 + k}\")."]
        body = "## Serverinformationen\n\nPVE-Host: " + host_attr + "\n"
        if k % 6 != 2:                                   # some pages list no units
            us = [u for u in UNITS if r.random() < 0.6]
            facts += [f"kb_unit({q(fq)},{q(u)},\"enabled\")." for u in us]
            body += "\n## Aktivierte Dienste (Autostart)\n\n" + "\n".join(f"- {u}" for u in us) + "\n"
        if k % 3 == 0:
            cs = [(f"c{k}-{m}", IMAGES[(k // 3 + m) % 3]) for m in range(1 + (k // 3) % 3)]
            facts += [f"kb_container({q(fq)},{q(c)},{q(i)},\"running\")." for c, i in cs]
            body += "\n## Laufende Docker-Container\n\n" + "\n".join(f"| {c} | {i} | running |" for c, i in cs) + "\n"
        page(v, body)
    (o / "kb.lp").write_text("\n".join(facts) + "\n")
    db = o / "pages.db"
    if db.exists():
        db.unlink()
    con = sqlite3.connect(db)
    con.execute("create table object (id text primary key, data text, mode text)")
    con.execute("create table tag (object_id text, tag text)")
    for oid, text in sorted(pages.items()):
        con.execute("insert into object values (?, ?, 'active')", (oid, json.dumps({"content": text})))
        con.execute("insert into tag values (?, 'label:kb-inventar')", (oid,))
    con.commit()
    con.close()
    kb = Kb2(o / "kb.lp")
    tmpl = json.loads((Path(__file__).resolve().parent / "z13_2_templates.json").read_text())
    specs = [("count_guests", {"node": "pve1"}), ("count_stopped", {"node": "pve2"}), ("count_containers", {"host": "vm01"}),
             ("absent_unit", {"node": "pve1", "unit": "rsync"}), ("with_image", {"node": "pve1", "image": IMAGES[0]}),
             ("agree", {"guest": "vm02"}), ("agree", {"guest": "vm08"}), ("agree", {"guest": "vm06"}),
             ("node_os", {"image": IMAGES[1]})]
    items, searches = [], []
    for k, (t, a) in enumerate(specs):
        for lang in ("en", "de"):
            form = k % 3
            text = tmpl[t][lang][form].format(**{**a, "node": a.get("node", ""), "host": a.get("host", ""),
                                                  "guest": a.get("guest", ""), "unit": a.get("unit", ""),
                                                  "image": a.get("image", "")})
            goal = [t, *({"absent_unit": [a.get("node"), a.get("unit")], "with_image": [a.get("node"), a.get("image")]}
                         .get(t) or [next(iter(a.values())), None])]
            it = {"id": f"fixture-{t}-{k:02d}-{lang}", "type": t, "lang": lang, "form": form, "question": text, "args": a,
                  "goal": goal, "anchor": "|".join(a.values()), "side": "fixture"}
            it["reference"] = reference(kb, it)
            items.append(it)
            anchor = next((v for v in a.values() if v in kb.page), None)
            ranked = [kb.page[anchor]] if anchor else []
            ranked += [p for p in sorted(kb.by_page) if p not in ranked][:3]
            searches.append({"id": it["id"], "gold": [], "valid": True, "ranked": ranked, "plan": []})
    (o / "items.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in items))
    (o / "searches.jsonl").write_text("".join(json.dumps(x) + "\n" for x in searches))
    zq, zs = [], []
    for v in ("vm01", "vm05", "vm09"):
        n = placement[v]
        gold = [kb.page[v], kb.page[n]]
        for rel in ("os", "gateway", "ip"):
            qid = f"z6:{v}:{rel}:en"
            zq.append({"id": qid, "vm": f"{v}.{DOM}", "node": f"{n}.{DOM}", "relation": rel, "lang": "en",
                       "question": f"What is the {rel} of the Proxmox host that runs the VM {v}?", "gold": gold})
            zs.append({"id": qid, "gold": gold, "valid": True, "ranked": gold + [p for p in sorted(kb.by_page) if p not in gold][:2],
                       "plan": []})
    (o / "z13_questions.jsonl").write_text("".join(json.dumps(x) + "\n" for x in zq))
    (o / "z13_searches.jsonl").write_text("".join(json.dumps(x) + "\n" for x in zs))
    print(json.dumps({"facts": len(facts), "pages": len(pages), "items": len(items), "z13_questions": len(zq),
                      "references": [x["reference"] for x in items[::2]]}, ensure_ascii=False))


if __name__ == "__main__":
    build(sys.argv[1])
