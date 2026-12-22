"""Z13-3 agent arms (PREREG_Z13_3): the same 35B as Z13-2P, with open-ended, paged access to the same facts.

  python3 z13_3_agent.py build-sql --kb KB.lp --out FACTS.sqlite
  python3 z13_3_agent.py run --arm sql --items I --sqlite FACTS.sqlite --out OUT [--cap 20] [--window A/B] [--limit N] [--dry]
  python3 z13_3_agent.py run --arm page --items I --db VI.db --out OUT [--cap 20] [--window A/B] [--limit N] [--dry]

A_sql reads the facts of the frozen z13_2_kb.Kb2 (the facts S can use, after the same refusals) in six read-only SQLite tables.
A_page searches the inventory pages (Z13-2's Pages.from_db, mode=ro) and reads their Z13-2 reader views (z13_2_view), in parts.
Each round the model replies with one JSON object: a tool call, or the final answer in the reader's answer form (z13_2_reader).
- Round cap: at most CAP replies that are not a final answer (tool calls and format errors alike). Then one forced-answer call.
- Three identical consecutive tool calls, or a prompt above CONTEXT_GUARD tokens, also lead to the forced-answer call.
- A row is invalid if a model call fails after 3 attempts (z13_2_llm.call) or the forced answer does not parse.
- Call budget (--budget-file): one JSON file {"limit": L, "used": U} shared by both arms' processes. Before an item, CAP + 1
  calls (its maximum) are reserved under an exclusive lock, and the unused part is returned after it; a guard probe reserves 1.
  If a reservation does not fit, the process stops cleanly before the item, so U never exceeds L; rows resume by id.
- The window is checked before every item (no model call): once it is over, the process stops before the next item, and a later
  run with the same items file, output file and budget file continues with the first item that has no row. A row once written
  (valid or not) is never run again. An item started inside the window runs to its end.
- Scored by the frozen z13_2_reader.score_reader, as R_f. Temperature 0, thinking off, no token cap (z13_2_llm).
The model URL comes from Z13_2_LLM_URL; the load guard and the window are Z13-2's (z13_2_llm.guard, kind "long").
"""
import argparse
import fcntl
import json
import os
import random
import re
import sqlite3
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import z13_2_llm  # noqa: E402  (called through the module, so the long-prompt lock launcher can wrap chat)
from z13_2_kb import Kb2  # noqa: E402
from z13_2_reader import form, score_reader  # noqa: E402
from z13_2_solve import Pages  # noqa: E402
from z13_2_view import view  # noqa: E402

CAP = 20
SQL_ROWS = 200          # rows returned per SQL call
SQL_SECONDS = 10.0      # a query running longer is stopped and reported
SEARCH_PAGE = 10        # page titles per search result page
PART_CHARS = 20_000     # characters per part of a page view
CONTEXT_GUARD = 110_000  # prompt tokens; the server's context is 131,072 per slot
SCHEMA_SEED = "z13-3-schema"

TABLES = {
    "host": ("name", "page", "os", "gateway", "type", "pve_role", "pve_host", "it_site"),
    "ip": ("host", "ip"),
    "guest": ("node", "vmid", "guest", "status"),
    "unit": ("host", "unit"),
    "units_listed": ("host",),
    "container": ("host", "name", "image"),
}
NOTES = """Notes on the data:
- Every name is a short host name: the first DNS label, in lower case.
- host: one row per host that has an inventory page. pve_host is the Proxmox node that the host's own page names.
- guest: the guest table on a Proxmox node's page: one row per guest (virtual machine or LXC container) of that node; status is
  running or stopped. A guest that appears in guest but not in host has no inventory page, so nothing is known about its units or
  containers.
- unit: systemd units a host runs (enabled or running). units_listed: the hosts whose page lists systemd units at all. For a host
  that is not in units_listed, whether it runs a unit cannot be decided: such a guest belongs in "not_checkable", not in "answer".
- container: Docker containers running on a host, with their image."""

SYSTEM_SQL = """You answer one question about servers. You have read-only SQL access (SQLite) to an inventory database that was parsed
from the inventory pages. Use only what your queries return; do not use outside knowledge.

{schema}

{notes}

Each turn, reply with exactly one JSON object and nothing else:
- {{"tool": "sql", "query": "SELECT ..."}} runs one SQL query (SELECT only). At most {rows} rows come back per call, together with
  the total row count; use LIMIT and OFFSET for more. An error comes back as its message.
- Or the final answer, in the answer form given with the question. If the data do not allow an answer, reply
  {{"answer": "unknown", "reason": "..."}}.
You may make at most {cap} tool calls."""

SYSTEM_PAGE = """You answer one question about servers using only the inventory pages, which you can search and read. Do not use outside
knowledge.

Each turn, reply with exactly one JSON object and nothing else:
- {{"tool": "search", "term": "...", "page": 1}} lists the inventory pages whose text contains the term as a whole word (not case
  sensitive), {n} per result page, as "page_id | title", with the total number of hits. Ask for page 2, 3, ... for more.
- {{"tool": "read", "page_id": "...", "part": 1}} returns a page's view: its title, its server information and the sections that
  belong to this kind of question, in parts of {part} characters. The reply says how many parts there are. Copy the page_id
  exactly as the search lists it, including the part before the colon (for example "insight:doc-...").
- Or the final answer, in the answer form given with the question. If the pages do not allow an answer, reply
  {{"answer": "unknown", "reason": "..."}}.
You may make at most {cap} tool calls."""

FORCED = "No more tool calls are allowed. Give the final answer now: exactly one JSON object in the answer form, nothing else."
FORMAT = 'Format error: reply with exactly one JSON object, either a tool call ("tool": ...) or the final answer ("answer": ...).'


# ---------------------------------------------------------------- data
def build_sql(kb_path, out):
    """Deterministic: rows inserted in sorted order, no timestamps; the same kb.lp gives the same file."""
    kb = Kb2(kb_path)
    out = Path(out)
    if out.exists():
        out.unlink()
    con = sqlite3.connect(out)
    for t, cols in TABLES.items():
        con.execute(f"create table {t} ({', '.join(cols)})")
    con.executemany("insert into host values (?,?,?,?,?,?,?,?)",
                    sorted((s, o, *(kb.attr[s].get(k) for k in TABLES["host"][2:])) for s, o in kb.page.items()))
    con.executemany("insert into ip values (?,?)", sorted((s, v) for s, vs in kb.ips.items() for v in vs))
    con.executemany("insert into guest values (?,?,?,?)", sorted({(n, v, g, st) for n, rr in kb.guests.items() for v, g, st in rr}))
    con.executemany("insert into unit values (?,?)", sorted((s, u) for s, us in kb.units.items() for u in us))
    con.executemany("insert into units_listed values (?)", sorted((s,) for s, us in kb.units.items() if us))
    con.executemany("insert into container values (?,?,?)",
                    sorted({(s, c, i) for s, cs in kb.containers.items() for c, i in cs}))
    con.commit()
    counts = {t: con.execute(f"select count(*) from {t}").fetchone()[0] for t in TABLES}
    con.execute("vacuum")
    con.close()
    return counts


def schema_text(con):
    rng = random.Random(SCHEMA_SEED)
    parts = ["Tables (columns, then three example rows drawn at random from the table):"]
    for t, cols in TABLES.items():
        rows = con.execute(f"select * from {t} order by {', '.join(cols)}").fetchall()
        sample = rng.sample(rows, min(3, len(rows)))
        parts.append(f"{t}({', '.join(cols)})  -- {len(rows)} rows")
        parts += ["  " + json.dumps(list(r), ensure_ascii=False) for r in sample]
    return "\n".join(parts)


class SqlTool:
    def __init__(self, path):
        self.con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        ok = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}
        self.con.set_authorizer(lambda action, *_a: sqlite3.SQLITE_OK if action in ok else sqlite3.SQLITE_DENY)

    def __call__(self, args):
        q = args.get("query")
        if not isinstance(q, str) or not q.strip():
            return "error: the call needs a \"query\" string"
        t0 = time.time()
        self.con.set_progress_handler(lambda: 1 if time.time() - t0 > SQL_SECONDS else 0, 10_000)
        try:
            cur = self.con.execute(q)
            cols = [d[0] for d in cur.description or []]
            rows = cur.fetchall()
        except (sqlite3.Error, sqlite3.Warning) as e:
            return f"error: {type(e).__name__}: {e}"
        finally:
            self.con.set_progress_handler(None, 0)
        head = f"columns: {json.dumps(cols)}\ntotal rows: {len(rows)}"
        if len(rows) > SQL_ROWS:
            head += f" (showing the first {SQL_ROWS}; use LIMIT/OFFSET for more)"
        return head + "\n" + "\n".join(json.dumps(list(r), ensure_ascii=False) for r in rows[:SQL_ROWS])


class PageTool:
    def __init__(self, pages: Pages, typ):
        self.pages, self.typ = pages, typ
        self.title = {o: next((ln[2:].strip() for ln in t.splitlines() if ln.startswith("# ")), "") for o, t in pages.text.items()}

    def __call__(self, args):
        if args.get("tool") == "search":
            term, page = args.get("term"), args.get("page", 1)
            if not isinstance(term, str) or not term.strip() or not isinstance(page, int) or page < 1:
                return "error: search needs a \"term\" string and a \"page\" number >= 1"
            pat = re.compile(r"(?<![A-Za-z0-9_-])" + re.escape(term.strip()) + r"(?![A-Za-z0-9_-])", re.I)
            hits = [o for o in sorted(self.pages.text) if pat.search(self.pages.text[o])]
            n_pages = max(1, -(-len(hits) // SEARCH_PAGE))
            sel = hits[(page - 1) * SEARCH_PAGE: page * SEARCH_PAGE]
            return (f"total hits: {len(hits)}; result page {page} of {n_pages}\n"
                    + "\n".join(f"{o} | {self.title[o]}" for o in sel))
        o, part = args.get("page_id"), args.get("part", 1)
        if o not in self.pages.text:
            return f"error: no inventory page with page_id {json.dumps(o)}"
        if not isinstance(part, int) or part < 1:
            return "error: read needs a \"part\" number >= 1"
        v = view(self.pages.text[o], self.typ)
        n = max(1, -(-len(v) // PART_CHARS))
        if part > n:
            return f"error: the page has {n} part(s)"
        return f"page {o}, part {part} of {n}\n\n" + v[(part - 1) * PART_CHARS: part * PART_CHARS]


# ---------------------------------------------------------------- the call budget
class Budget:
    def __init__(self, path):
        self.path = Path(path) if path else None

    def _update(self, delta, check):
        with open(self.path, "r+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            b = json.loads(f.read())
            if check and b["used"] + delta > b["limit"]:
                return False, b
            b["used"] += delta
            f.seek(0)
            f.truncate()
            f.write(json.dumps(b))
            return True, b

    def reserve(self, n):
        return True if self.path is None else self._update(n, True)[0]

    def release(self, n):
        if self.path is not None and n:
            self._update(-n, False)

    def state(self):
        return None if self.path is None else json.loads(self.path.read_text())


# ---------------------------------------------------------------- the loop
def parse_obj(reply):
    s = re.sub(r"^```(?:json)?\s*|\s*```$", "", (reply or "").strip())
    m = re.search(r"\{.*\}", s, re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    return d if isinstance(d, dict) else None


def classify(d, arm):
    """'answer' | 'tool' | 'format'"""
    if d is None:
        return "format"
    if "answer" in d and "tool" not in d:
        return "answer"
    if d.get("tool") in (("sql",) if arm == "sql" else ("search", "read")):
        return "tool"
    return "format"


def run_item(url, arm, item, system, tool, cap):
    msgs = [{"role": "system", "content": system},
            {"role": "user", "content": f"Question: {item['question']}\n{form(item['type'])}"}]
    rounds, last_calls, used, fmt = [], [], 0, 0
    ended, d = None, None
    while True:
        forced = ended is not None
        if forced:
            msgs.append({"role": "user", "content": FORCED})
        reply, s, fp, ptok, fin = z13_2_llm.call(url, msgs)
        o = parse_obj(reply)
        k = classify(o, arm)
        r = {"reply": reply, "s": s, "fp": fp, "prompt_tokens": ptok, "finish": fin, "kind": k, "forced": forced}
        rounds.append(r)
        msgs.append({"role": "assistant", "content": reply})
        if k == "answer":
            d = o
            ended = ended or "answer"
            break
        if forced:
            ended = ended + "_unparsed"
            break
        used += 1
        if k == "format":
            fmt += 1
            msgs.append({"role": "user", "content": FORMAT})
        else:
            call = json.dumps(o, sort_keys=True, ensure_ascii=False)
            res = tool(o)
            r.update(call=o, result_chars=len(res), tool_error=res.startswith("error:"))
            msgs.append({"role": "user", "content": "Tool result:\n" + res})
            last_calls.append(call)
        if used >= cap:
            ended = "cap"
        elif len(last_calls) >= 3 and len(set(last_calls[-3:])) == 1:
            ended = "repeat"
        elif ptok and ptok > CONTEXT_GUARD:
            ended = "context"
    return rounds, used, fmt, ended, d


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build-sql")
    b.add_argument("--kb", required=True)
    b.add_argument("--out", required=True)
    r = sub.add_parser("run")
    r.add_argument("--arm", choices=("sql", "page"), required=True)
    for x in ("items", "out"):
        r.add_argument("--" + x, required=True)
    for x in ("sqlite", "db", "window"):
        r.add_argument("--" + x)
    r.add_argument("--cap", type=int, default=CAP)
    r.add_argument("--limit", type=int, default=0)
    r.add_argument("--dry", action="store_true", help="build the prompts only; no model call")
    r.add_argument("--budget-file", help="shared call budget {\"limit\": L, \"used\": U}")
    a = ap.parse_args(argv)
    if a.cmd == "build-sql":
        print(json.dumps(build_sql(a.kb, a.out)))
        return
    log = lambda m: print(datetime.now(timezone.utc).strftime("%H:%M:%S"), m, flush=True)  # noqa: E731
    url = None if a.dry else os.environ["Z13_2_LLM_URL"]
    window = z13_2_llm.parse_window(a.window)
    if a.arm == "sql":
        st = SqlTool(a.sqlite)
        system = SYSTEM_SQL.format(schema=schema_text(st.con), notes=NOTES, rows=SQL_ROWS, cap=a.cap)
        tools = lambda _it: st  # noqa: E731
    else:
        pages = Pages.from_db(a.db)
        system = SYSTEM_PAGE.format(n=SEARCH_PAGE, part=PART_CHARS, cap=a.cap)
        tools = lambda it: PageTool(pages, it["type"])  # noqa: E731
    items = [json.loads(x) for x in open(a.items)][: a.limit or None]
    out = Path(a.out)
    done = {json.loads(x)["id"] for x in out.read_text().splitlines()} if out.exists() else set()
    todo = [i for i in items if i["id"] not in done]
    log(f"agent {a.arm}: {len(items)} items, {len(done)} done, {len(todo)} to run, cap {a.cap}")
    if a.dry:
        print(system)
        return
    budget = Budget(a.budget_file)
    with out.open("a") as f:
        for n, it in enumerate(todo):
            if not z13_2_llm.allowed("long", window):   # checked before every item, so a run stops at an item boundary
                log(f"window {window} over before item {n + 1}/{len(todo)}: stop cleanly, resume by id; budget {budget.state()}")
                break
            if n % z13_2_llm.BATCH == 0:
                if not budget.reserve(1):
                    log(f"BUDGET reached before the probe: {budget.state()}; stop cleanly")
                    break
                log(f"{n}/{len(todo)} probe {z13_2_llm.guard(url, 'long', window, log)} s")
            if not budget.reserve(a.cap + 1):
                log(f"BUDGET reached before item {n + 1}/{len(todo)}: {budget.state()}; stop cleanly")
                break
            row = {"id": it["id"], "type": it["type"], "lang": it["lang"], "form": it["form"], "arm": a.arm, "cap": a.cap}
            t0 = time.time()
            try:
                rounds, used, fmt, ended, d = run_item(url, a.arm, it, system, tools(it), a.cap)
            except RuntimeError as e:   # up to 3 attempts per call were made; the reservation is kept in full
                row.update(valid=False, error=str(e), seconds=round(time.time() - t0, 1))
                f.write(json.dumps(row) + "\n")
                f.flush()
                continue
            valid = not ended.endswith("_unparsed")
            budget.release(a.cap + 1 - len(rounds))
            row.update(valid=valid, ended=ended, tool_calls=used - fmt, format_errors=fmt, model_calls=len(rounds),
                       seconds=round(time.time() - t0, 1), rounds=rounds, parsed=d,
                       score=score_reader(it, d) if valid else None)
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
    log(f"done; budget {budget.state()}")


if __name__ == "__main__":
    main()
