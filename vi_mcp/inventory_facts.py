"""Z13 stage A: clingo facts from the inventory pages (label:kb-inventar) an instance may see — fixed rules, no model.

Ported from the research parser (vi-facts `kb_pages.py`) and its re-keying (Z13-2 `Kb2`), byte for byte in what they produce
(tests/test_inventory_rules.py, test 1). Two steps, as in the research:

1. `parse(object_id, content)` → the page's `kb_*` fact lines and the reasons something was skipped:
     kb_host(H) · kb_src(H, Object, Collected) · kb(H, Key, Value) · kb_ip(H, Ip) · kb_ip4(H, A, B, C, D) · kb_unit(H, Unit, How) ·
     kb_container(H, Name, Image, State) · kb_guest(Node, Vmid, Type, Guest, State)
2. `Kb(lines)` re-keys them by short name (first DNS label, lower case) and page object, refuses and counts parser defects, and gives
   the facts of the Z13 vocabulary per page:
     page(O,S) · attr(S,K,V,O) · ip(S,V,O) · guest(N,Vmid,G,Status,O) · unit(S,U,O) · container(S,C,I,O) · units_listed(S,O)
   Every fact carries the object id O of the page that states it. A short name held by more than one host is ambiguous: it has no
   page, and no item is built on it.

Collection (`for_viewer`): active `label:kb-inventar` objects VISIBLE to the asking instance, through the memory's own filter (mode,
quarantine, archive, visibility) — a page the viewer may not see yields no fact. Facts are built on access: each page is parsed when a
question needs the inventory and cached per content hash; there is no background pass. No VI edge is read.
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
from collections import Counter, OrderedDict, defaultdict

from . import memory as g

LABEL = "label:kb-inventar"

# ── step 1: the page parser (vi-facts kb_pages.py, 7275ce2) ─────────────────────────────────────────────────────────────────────────
FQDN = re.compile(r'^(?=.{4,253}$)[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)*\.[a-z]{2,}$')
KEYS = {'Standort': 'it_site', 'Servertyp': 'type', 'Proxmox-Rolle': 'pve_role', 'Proxmox-Host': 'pve_host',
        'Betriebssystem': 'os', 'Standard-Gateway': 'gateway'}
SITE_SPELLING = {'IT München': 'IT Muenchen'}
SECTION = re.compile(r'(?ms)^## [^\n]*> ([^>\n]+)\n(.*?)(?=^## |\Z)')
IPV4 = re.compile(r'^\d{1,3}(\.\d{1,3}){3}$')


def quote(value) -> str:
    return '"' + str(value).replace('\\', '\\\\').replace('"', '\\"').replace('\n', ' ') + '"'


def cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.split(' | ')]


def table(body: str, first_column: str, skipped: Counter | None = None) -> list[list[str]]:
    """Rows of a 'a | b | c' table whose header starts with first_column. A row of another width is left out as in the research,
    and (not in the research) counted in `skipped` as table_row_wrong_width."""
    lines = [line for line in body.splitlines() if ' | ' in line]
    if not lines or cells(lines[0])[0] != first_column:
        return []
    width = len(cells(lines[0]))
    rows = list(map(cells, lines[1:]))
    if skipped is not None and (wrong := sum(1 for row in rows if len(row) != width)):
        skipped['table_row_wrong_width'] += wrong
    return [row for row in rows if len(row) == width]


#: skip reasons the port counts and the research parser did not (it left these out without a count); the fact lines are unchanged
NEW_SKIP_REASONS = ("table_row_wrong_width", "value_with_separator")


def parse(object_id: str, content: str) -> tuple[list[str], Counter]:
    """Fact lines of one page, and the reasons something was skipped. Pure."""
    lines, skipped = [], Counter()
    title = re.match(r'# \[KB\] (\S+)', content or '')
    host = title.group(1).lower() if title else ''
    if not FQDN.match(host):
        return [], Counter(page_without_host_title=1)
    q = quote(host)
    collected = re.search(r'(?m)^Erhoben am \| (\S+)', content)
    lines += [f'kb_host({q}).', f'kb_src({q},{quote(object_id)},{quote(collected.group(1) if collected else "")}).']
    for line in content.splitlines():
        key, _, value = line.partition(' | ')
        value = value.strip()
        if key in KEYS and value and value != '-' and ' | ' not in value:
            lines.append(f'kb({q},{quote(KEYS[key])},{quote(SITE_SPELLING.get(value, value))}).')
        elif key in KEYS and ' | ' in value:
            skipped['value_with_separator'] += 1  # not in the research (left out there without a count)
        elif key == 'IPv4-Adressen':
            for ip in (part.strip() for part in value.split(',')):
                if IPV4.match(ip) and all(int(part) < 256 for part in ip.split('.')):
                    lines += [f'kb_ip({q},{quote(ip)}).', f'kb_ip4({q},{",".join(str(int(p)) for p in ip.split("."))}).']
                elif ip and ip != '-':
                    skipped['ip_not_parsed'] += 1
    for name, body in SECTION.findall(content):
        name = name.strip()
        if name in ('Aktivierte Dienste (Autostart)', 'Laufende Dienste'):
            how = 'enabled' if name.startswith('Aktivierte') else 'running'
            first = next((line for line in body.splitlines() if line.strip()), '')
            for unit in (part.strip() for part in first.split(',')):
                unit = re.sub(r'\s*\(.*\)$', '', unit).removesuffix('.service')
                if re.fullmatch(r'[\w@.:-]+', unit):
                    lines.append(f'kb_unit({q},{quote(unit)},{quote(how)}).')
                elif unit:
                    skipped['unit_not_parsed'] += 1
        elif name == 'Laufende Docker-Container':
            for row in table(body, 'Name', skipped):
                lines.append(f'kb_container({q},{quote(row[0])},{quote(row[1])},{quote(row[2])}).')
        elif name == 'Proxmox Gäste':
            for row in table(body, 'VMID', skipped):
                lines.append(f'kb_guest({q},{quote(row[0])},{quote(row[1])},{quote(row[2].lower())},{quote(row[3])}).')
    return lines, skipped


# ── step 2: the Z13 vocabulary (research Kb2, b5d35604) ─────────────────────────────────────────────────────────────────────────────
FACT = re.compile(r'^(kb|kb_src|kb_ip|kb_guest|kb_unit|kb_container)\((.*)\)\.$')
ATTR_KEYS = ("os", "gateway", "type", "pve_role", "pve_host", "it_site")
GUEST_TYPES = ("qemu", "lxc")
GUEST_STATUS = ("running", "stopped")
RUNNING = ("running", "restarting")
HEADER = {"guest": ("Typ", "Status"), "container": ("Zustand",)}


def q(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def short(h: str) -> str:
    return h.split(".")[0].lower()


class Kb:
    """The inventory facts of one set of pages, re-keyed by short name and page object. `lines` must be the sorted, de-duplicated
    union of the pages' parse() lines (the research read them in that order from kb.lp; the order decides which value of a key a
    page keeps and the order of a node's guests)."""

    def __init__(self, lines):
        rows = defaultdict(list)
        self.refused = Counter()
        #: not in the research: a second value of one key on one page (the research kept the last one without counting it), a fact
        #: line its own reader could not read (the research would have stopped) — counted here, never silent
        self.dropped = Counter()
        for line in lines:
            m = FACT.match(line.strip())
            if m:
                try:
                    rows[m.group(1)].append(json.loads("[" + m.group(2) + "]"))
                except ValueError:
                    self.dropped["fact_line_not_read"] += 1
        hosts_by_short = defaultdict(set)
        page_of_host = {}
        for h, o, _c in rows["kb_src"]:
            hosts_by_short[short(h)].add(h)
            page_of_host[h] = o
        self.ambiguous = {s for s, hs in hosts_by_short.items() if len(hs) > 1}
        self.refused["ambiguous_short_name"] = len(self.ambiguous)
        self.page = {s: page_of_host[next(iter(hs))] for s, hs in hosts_by_short.items() if len(hs) == 1}   # short -> object
        self.short_of = {o: s for s, o in self.page.items()}

        def own(h):
            return short(h) if short(h) in self.page and page_of_host.get(h) == self.page[short(h)] else None
        self.attr, self.ips, self.guests, self.units, self.containers = (defaultdict(dict), defaultdict(set), defaultdict(list),
                                                                          defaultdict(set), defaultdict(list))
        for h, k, v in rows["kb"]:
            s = own(h)
            if s is None:
                self.refused["fact_of_ambiguous_host"] += 1
            elif k in ATTR_KEYS:
                if k in self.attr[s]:
                    self.dropped["second_value_of_a_key"] += 1
                self.attr[s][k] = short(v) if k == "pve_host" else v
            else:
                self.refused[f"kb_key_{k}"] += 1
        for h, v in rows["kb_ip"]:
            if (s := own(h)) is not None:
                self.ips[s].add(v)
        for n, vmid, typ, gst, status in rows["kb_guest"]:
            s = own(n)
            if typ in HEADER["guest"] or status in HEADER["guest"]:
                self.refused["table_header_row"] += 1
            elif typ not in GUEST_TYPES or status not in GUEST_STATUS:
                self.refused["guest_row_not_parsed"] += 1
            elif s is not None:
                self.guests[s].append((vmid, short(gst), status))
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
        f += [f"guest({q(s)},{q(vmid)},{q(gst)},{q(st)},{q(o)})." for vmid, gst, st in sorted(set(self.guests[s]))]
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

    # gazetteers for the intent check and the goal grammar (mechanical, every page the viewer may see)
    def known_names(self) -> frozenset:
        names = set(self.page) | self.ambiguous
        for rows in self.guests.values():
            names |= {gst for _v, gst, _s in rows}
        return frozenset(names)

    def known_units(self) -> frozenset:
        return frozenset(u for us in self.units.values() for u in us)

    def known_images(self) -> frozenset:
        return frozenset(i for cs in self.containers.values() for _c, i in cs)

    def nodes_of(self, s) -> set:
        """The node of a host: its own page (pve_host) and every node table listing it."""
        ns = {n for n, rows in self.guests.items() if any(gst == s for _v, gst, _st in rows)}
        if self.attr[s].get("pve_host"):
            ns.add(self.attr[s]["pve_host"])
        return ns


class Pages:
    """The stored text of the inventory pages at hand, for the model-free mention search of the fetch loop."""
    MENTION_MAX = 50  # pages per mention search (research MENTION_MAX); more are cut and the search is named truncated

    def __init__(self, texts: dict):
        self.text = texts

    def mention(self, term: str) -> tuple[list[str], bool]:
        """Pages whose text names TERM as a whole word (case-insensitive), in object-id order; (pages, truncated)."""
        pat = re.compile(r"(?<![A-Za-z0-9_-])" + re.escape(term) + r"(?![A-Za-z0-9_-])", re.I)
        hits = [o for o in sorted(self.text) if pat.search(self.text[o])]
        return hits[:self.MENTION_MAX], len(hits) > self.MENTION_MAX


# ── collection on access: the viewer's pages, parsed per content hash ──────────────────────────────────────────────────────────────
PARSE_CACHE_MAX = 50_000  # parsed pages kept (one entry per object id and content)
KB_CACHE_MAX = 8          # built fact sets kept (one per distinct set of visible pages)
_parsed: OrderedDict = OrderedDict()
_kbs: OrderedDict = OrderedDict()
_cache_lock = threading.Lock()


def content_hash(object_id: str, content: str) -> str:
    return hashlib.sha256(f"{object_id}\0{content}".encode()).hexdigest()


def parsed(object_id: str, content: str) -> tuple[list[str], Counter]:
    """parse() with a cache per object id and content hash."""
    h = content_hash(object_id, content)
    with _cache_lock:
        if h in _parsed:
            _parsed.move_to_end(h)
            return _parsed[h]
    out = parse(object_id, content)
    with _cache_lock:
        _parsed[h] = out
        while len(_parsed) > PARSE_CACHE_MAX:
            _parsed.popitem(last=False)
    return out


def forget() -> None:
    with _cache_lock:
        _parsed.clear()
        _kbs.clear()


def build(texts: dict) -> tuple[Kb, Counter]:
    """{object id: content} → (Kb, parser skip counts). The lines are the sorted union, as the research's kb.lp."""
    lines, skipped = set(), Counter()
    for oid in sorted(texts):
        found, skip = parsed(oid, texts[oid])
        lines.update(found)
        skipped.update(skip)
    return Kb(sorted(lines)), skipped


def visible_texts(viewer: str) -> dict:
    """{object id: content} of the active label:kb-inventar objects this instance may see — the memory's own filter (mode, quarantine,
    archive, visibility), not raw SQL. Outside any index restriction of the search that asks: the inventory is one store."""
    token = g.search_index.set(None)
    try:
        ids = g.ids_for_filter(LABEL, viewer=viewer)
    finally:
        g.search_index.reset(token)
    objs = g.load_many(ids)
    return {oid: str((o.data or {}).get("content") or "") for oid, o in objs.items() if g.visible_to(o, viewer)}


def for_viewer(viewer: str) -> tuple[Kb, Pages, Counter]:
    """The facts and pages the viewer may see, built on access; a fact set is reused while the visible pages and their content stay
    the same (the key is the hash of every (object id, content hash) pair, so two viewers who see the same pages share it)."""
    texts = visible_texts(viewer)
    key = hashlib.sha256("\n".join(f"{o}\t{content_hash(o, texts[o])}" for o in sorted(texts)).encode()).hexdigest()
    with _cache_lock:
        if key in _kbs:
            _kbs.move_to_end(key)
            kb, skipped = _kbs[key]
            return kb, Pages(texts), skipped
    kb, skipped = build(texts)
    with _cache_lock:
        _kbs[key] = (kb, skipped)
        while len(_kbs) > KB_CACHE_MAX:
            _kbs.popitem(last=False)
    return kb, Pages(texts), skipped
