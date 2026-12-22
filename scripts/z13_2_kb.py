"""Z13-2 facts (PREREG_Z13_2 §3): the inventory facts (vi-facts kb.lp) in the Z13-2 vocabulary, indexed by page object, with the
parser defects of §3.3 refused and counted, plus an independent reference in plain Python (§3.4: references from the full fact set;
the rules in z13_2_rules.lp must reproduce it with the oracle goal, development check).

Entities are short names (first DNS label, lower case). A short name that belongs to more than one inventoried host is ambiguous:
it gets no page (title lookup says `ambiguous`), and items are never built on it.

Vocabulary (clingo facts, all strings quoted):
  page(O,S)               object O is the inventory page of the host with short name S
  attr(S,K,V,O)           K in os, gateway, type, pve_role, pve_host (value: the node's short name), it_site
  ip(S,V,O)
  guest(N,Vmid,G,Status,O)  node N's guest table on O lists guest G (short) with Status running|stopped
  unit(S,U,O)             S runs systemd unit U (enabled or running)
  container(S,C,I,O)      S runs container C from image I (state running or restarting)
  units_listed(S,O)       the page of S lists systemd units (else absence of a unit cannot be decided: coverage)
"""
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

FACT = re.compile(r'^(kb|kb_src|kb_ip|kb_guest|kb_unit|kb_container)\((.*)\)\.$')
KEYS = ("os", "gateway", "type", "pve_role", "pve_host", "it_site")
GUEST_TYPES = ("qemu", "lxc")
GUEST_STATUS = ("running", "stopped")
RUNNING = ("running", "restarting")
HEADER = {"guest": ("Typ", "Status"), "container": ("Zustand",)}


def q(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def short(h: str) -> str:
    return h.split(".")[0].lower()


class Kb2:
    def __init__(self, path):
        rows = defaultdict(list)
        for line in Path(path).read_text().splitlines():
            m = FACT.match(line.strip())
            if m:
                rows[m.group(1)].append(json.loads("[" + m.group(2) + "]"))
        self.refused = Counter()
        hosts_by_short = defaultdict(set)
        page_of_host = {}
        for h, o, _c in rows["kb_src"]:
            hosts_by_short[short(h)].add(h)
            page_of_host[h] = o
        self.ambiguous = {s for s, hs in hosts_by_short.items() if len(hs) > 1}
        self.refused["ambiguous_short_name"] = len(self.ambiguous)
        self.page = {s: page_of_host[next(iter(hs))] for s, hs in hosts_by_short.items() if len(hs) == 1}   # short -> object
        self.short_of = {o: s for s, o in self.page.items()}
        own = lambda h: short(h) if short(h) in self.page and page_of_host.get(h) == self.page[short(h)] else None  # noqa: E731
        self.attr, self.ips, self.guests, self.units, self.containers = (defaultdict(dict), defaultdict(set), defaultdict(list),
                                                                          defaultdict(set), defaultdict(list))
        for h, k, v in rows["kb"]:
            s = own(h)
            if s is None:
                self.refused["fact_of_ambiguous_host"] += 1
            elif k in KEYS:
                self.attr[s][k] = short(v) if k == "pve_host" else v
            else:
                self.refused[f"kb_key_{k}"] += 1
        for h, v in rows["kb_ip"]:
            if (s := own(h)) is not None:
                self.ips[s].add(v)
        for n, vmid, typ, g, status in rows["kb_guest"]:
            s = own(n)
            if typ in HEADER["guest"] or status in HEADER["guest"]:
                self.refused["table_header_row"] += 1
            elif typ not in GUEST_TYPES or status not in GUEST_STATUS:
                self.refused["guest_row_not_parsed"] += 1
            elif s is not None:
                self.guests[s].append((vmid, short(g), status))
        for h, u, _how in rows["kb_unit"]:
            if (s := own(h)) is not None:
                self.units[s].add(u)
        for h, c, i, state in rows["kb_container"]:
            s = own(h)
            if state in HEADER["container"]:
                self.refused["table_header_row"] += 1
            elif state not in RUNNING:
                self.refused["container_state_not_parsed"] += 1
            elif s is not None:
                self.containers[s].append((c, i))
        self.by_page = {o: self._facts(s, o) for s, o in self.page.items()}

    def _facts(self, s, o):
        f = [f"page({q(o)},{q(s)})."]
        f += [f"attr({q(s)},{q(k)},{q(v)},{q(o)})." for k, v in sorted(self.attr[s].items())]
        f += [f"ip({q(s)},{q(v)},{q(o)})." for v in sorted(self.ips[s])]
        f += [f"guest({q(s)},{q(vmid)},{q(g)},{q(st)},{q(o)})." for vmid, g, st in sorted(set(self.guests[s]))]
        f += [f"unit({q(s)},{q(u)},{q(o)})." for u in sorted(self.units[s])]
        if self.units[s]:
            f.append(f"units_listed({q(s)},{q(o)}).")
        f += [f"container({q(s)},{q(c)},{q(i)},{q(o)})." for c, i in sorted(set(self.containers[s]))]
        return f

    def facts(self, pages) -> list[str]:
        out = []
        for o in dict.fromkeys(pages):
            out += self.by_page.get(o, [])
        return out

    # --- gazetteers for the goal grammar (mechanical, the whole store) ---
    def known_names(self) -> frozenset:
        names = set(self.page) | self.ambiguous
        for rows in self.guests.values():
            names |= {g for _v, g, _s in rows}
        return frozenset(names)

    def known_units(self) -> frozenset:
        return frozenset(u for us in self.units.values() for u in us)

    def known_images(self) -> frozenset:
        return frozenset(i for cs in self.containers.values() for _c, i in cs)

    # --- node of a host: the host's own page (pve_host) and every node table listing it ---
    def nodes_of(self, s) -> set:
        ns = {n for n, rows in self.guests.items() if any(g == s for _v, g, _st in rows)}
        if self.attr[s].get("pve_host"):
            ns.add(self.attr[s]["pve_host"])
        return ns


# --- the reference (plain Python over ALL facts; PREREG_Z13_2 §3.4, §5) ---
def reference(kb: Kb2, item) -> dict:
    """{"answer": ..., "coverage": {...}} or {"state": named} — the same definitions the rules implement."""
    t, a = item["type"], item["args"]
    if t in ("count_guests", "count_stopped"):
        n = a["node"]
        if n not in kb.page:
            return {"state": "unknown_entity"}
        rows = {(v, g, st) for v, g, st in kb.guests[n]}
        return {"answer": len({v for v, _g, st in rows if t == "count_guests" or st == "stopped"})}
    if t == "count_containers":
        h = a["host"]
        if h not in kb.page:
            return {"state": "unknown_entity"}
        return {"answer": len({c for c, _i in kb.containers[h]})}
    if t in ("absent_unit", "with_image"):
        n = a["node"]
        if n not in kb.page:
            return {"state": "unknown_entity"}
        members = sorted({g for _v, g, _s in kb.guests[n]})
        inv = [g for g in members if g in kb.page]
        not_inv = [g for g in members if g not in kb.page]
        if t == "absent_unit":
            decided = [g for g in inv if kb.units[g]]
            ans = [g for g in decided if a["unit"] not in kb.units[g]]
            cov = {"inventoried": len(decided), "not_inventoried": len(not_inv), "units_not_listed": len(inv) - len(decided)}
        else:
            ans = [g for g in inv if any(i == a["image"] for _c, i in kb.containers[g])]
            cov = {"inventoried": len(inv), "not_inventoried": len(not_inv)}
        return {"answer": sorted(ans), "coverage": cov}
    if t == "agree":
        g = a["guest"]
        from_page = {kb.attr[g]["pve_host"]} if g in kb.page and kb.attr[g].get("pve_host") else set()
        from_tables = {n for n, rows in kb.guests.items() if any(x == g for _v, x, _s in rows)}
        nodes = from_page | from_tables
        if not nodes:
            return {"state": "unknown_entity"}
        if len(nodes) > 1:
            return {"answer": "disagree"}
        return {"answer": "agree" if from_page and from_tables else "one_source"}
    if t == "node_os":
        hosts = sorted(s for s, cs in kb.containers.items() if any(i == a["image"] for _c, i in cs))
        if not hosts:
            return {"state": "unknown_entity"}
        nodes = {n for h in hosts for n in kb.nodes_of(h)}
        no_node = [h for h in hosts if not kb.nodes_of(h)]
        vals = sorted({kb.attr[n]["os"] for n in nodes if n in kb.page and kb.attr[n].get("os")})
        return {"answer": vals, "coverage": {"hosts": len(hosts), "hosts_without_node": len(no_node),
                                             "nodes": len(nodes), "nodes_without_os": len([n for n in nodes if n not in kb.page
                                                                                           or not kb.attr[n].get("os")])}}
    raise ValueError(f"unknown item type {t!r}")
