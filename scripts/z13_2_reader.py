"""Z13-2 reader arms (PREREG_Z13_2 §5): the model answers from page text, in a fixed JSON form, no rules.

  python3 scripts/z13_2_reader.py --arm f|k --items I --searches S --oracle-rows O.jsonl --kb KB --db DB --tokenizer T --out OUT
    arm f (R_f): the pages the oracle-goal fetch needs when it starts from no page (arm O_min's rows), in fetch order
    arm k (R_k): the retrieval candidates that are inventory pages, in rank order
  Each page in its reader view (z13_2_view.py). Pages beyond PAGE_TOKENS are dropped from the end; the item is marked truncated.
  The model URL comes from Z13_2_LLM_URL; long prompts run only inside --window (coordinator slot).
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from z13_feasibility import place  # noqa: E402
from z13_2_kb import Kb2, short  # noqa: E402
from z13_2_llm import BATCH, call, guard, parse_window  # noqa: E402
from z13_2_solve import Pages  # noqa: E402
from z13_2_view import view  # noqa: E402

PAGE_TOKENS = 15000      # the prompt limit is 16k tokens; the rest is system prompt, question and form
SYSTEM = """You answer one question about servers using only the inventory pages given below. Do not use outside knowledge.
Reply with one JSON object and nothing else. If the pages do not allow an answer, reply {"answer": "unknown", "reason": "..."}."""
FORMS = {
    "count": 'Answer form: {"answer": N} with N a whole number.',
    "set": ('Answer form: {"answer": ["guest", ...], "not_checkable": ["guest", ...]}. "answer" lists the guests (as named in the '
            'node\'s guest table) for which the question holds. "not_checkable" lists the node\'s guests for which the pages give no '
            'information to decide (for example a guest without its own page{extra}). Use [] for an empty list.'),
    "agree": ('Answer form: {"answer": "agree"} or {"answer": "disagree"} or {"answer": "one_source"}. agree: the guest\'s own page '
              '("Proxmox-Host") and the Proxmox nodes\' guest tables name the same node; disagree: two different nodes are named '
              '(by the page and a table, or by two tables); one_source: only the page or only the tables name a node.'),
    "os": 'Answer form: {"answer": ["operating system", ...]} listing each operating system once, exactly as written on the pages.',
}
KIND = {"count_guests": "count", "count_stopped": "count", "count_containers": "count", "absent_unit": "set",
        "with_image": "set", "agree": "agree", "node_os": "os"}


def form(typ):
    f = FORMS[KIND[typ]]
    return f.replace("{extra}", ", or whose page lists no systemd units" if typ == "absent_unit" else "")


def build_prompt(pages_text, item, tok):
    views, used, trunc = [], 0, False
    for t in pages_text:
        v = view(t, item["type"])
        n = len(tok.encode(v).ids)
        if used + n > PAGE_TOKENS:
            trunc = True
            continue
        views.append(v)
        used += n
    user = "Pages:\n\n" + "\n\n---\n\n".join(views) + f"\n\nQuestion: {item['question']}\n{form(item['type'])}"
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}], used, trunc, len(views)


def parse(reply):
    s = (reply or "").strip()
    s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s)
    m = re.search(r"\{.*\}", s, re.S)
    if not m:
        return None
    try:
        d = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None
    return d if isinstance(d, dict) and "answer" in d else None


def norm(item, d):
    """The reader's answer in the reference's form, or ("unknown"|"malformed")."""
    a = d.get("answer")
    if a == "unknown":
        return "unknown"
    k = KIND[item["type"]]
    try:
        if k == "count":
            return int(a) if not isinstance(a, bool) and float(a) == int(a) else "malformed"
        if k == "agree":
            return a if a in ("agree", "disagree", "one_source") else "malformed"
        if not isinstance(a, list):
            return "malformed"
        if k == "set":
            return sorted({short(str(x).strip()) for x in a})
        return sorted({str(x).strip() for x in a})
    except (TypeError, ValueError):
        return "malformed"


def score_reader(item, d):
    ref = item["reference"]
    if "state" in ref:
        return "reference_state"
    if d is None:
        return "no_answer"
    a = norm(item, d)
    if a in ("unknown", "malformed"):
        return a
    if a != ref["answer"]:
        return "wrong"
    cov = ref.get("coverage") or {}
    uncovered = cov.get("not_inventoried", 0) + cov.get("units_not_listed", 0)
    if KIND[item["type"]] == "set" and not ref["answer"] and uncovered and not d.get("not_checkable"):
        return "wrong_bare_none"        # an empty answer that hides the uncovered guests (PREREG_Z13_2 §3.2)
    return "right"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", choices=("f", "k"), required=True)
    for x in ("items", "searches", "kb", "db", "tokenizer", "out"):
        ap.add_argument("--" + x, required=True)
    ap.add_argument("--oracle-rows")
    ap.add_argument("--window")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--dry", action="store_true", help="build prompts and count tokens only; no model call")
    a = ap.parse_args(argv)
    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(a.tokenizer)
    url = None if a.dry else os.environ["Z13_2_LLM_URL"]
    window = parse_window(a.window)
    kb, pages = Kb2(a.kb), Pages.from_db(a.db)
    items = [json.loads(x) for x in open(a.items)][: a.limit or None]
    srch = {r["id"]: r for r in map(json.loads, open(a.searches)) if r.get("valid")}
    orows = {r["id"]: r for r in map(json.loads, open(a.oracle_rows))} if a.oracle_rows else {}
    out = Path(a.out)
    done = {json.loads(x)["id"] for x in out.read_text().splitlines()} if out.exists() else set()
    todo = [i for i in items if i["id"] in srch and i["id"] not in done and (a.arm == "k" or i["id"] in orows)]
    log = lambda m: print(datetime.now(timezone.utc).strftime("%H:%M:%S"), m, flush=True)  # noqa: E731
    log(f"reader {a.arm}: {len(items)} items, {len(done)} done, {len(todo)} to run")
    with out.open("a") as f:
        for n, it in enumerate(todo):
            if url and n % BATCH == 0:
                log(f"{n}/{len(todo)} probe {guard(url, 'long', window, log)} s")
            if a.arm == "f":
                objs = orows[it["id"]]["result"]["pages"]
            else:
                objs = [o for o in place(srch[it["id"]]["ranked"], srch[it["id"]]["plan"]) if o in kb.by_page]
            msgs, used, trunc, kept = build_prompt([pages.text[o] for o in objs if o in pages.text], it, tok)
            row = {"id": it["id"], "type": it["type"], "lang": it["lang"], "form": it["form"], "arm": a.arm,
                   "pages": len(objs), "pages_kept": kept, "page_tokens": used, "truncated": trunc}
            if a.dry:
                f.write(json.dumps(row) + "\n")
                continue
            try:
                reply, s, fp, ptok, fin = call(url, msgs)
                d = parse(reply)
                rounds = [{"reply": reply, "s": s, "fp": fp, "prompt_tokens": ptok, "finish": fin}]
                if d is None:
                    msgs += [{"role": "assistant", "content": reply},
                             {"role": "user", "content": "Reply with exactly one JSON object in the answer form, nothing else."}]
                    reply, s, fp, ptok, fin = call(url, msgs)
                    d = parse(reply)
                    rounds.append({"reply": reply, "s": s, "fp": fp, "prompt_tokens": ptok, "finish": fin})
            except RuntimeError as e:
                row.update(valid=False, error=str(e))
                f.write(json.dumps(row) + "\n")
                f.flush()
                continue
            row.update(valid=True, rounds=rounds, parsed=d, score=score_reader(it, d))
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
    log("done")


if __name__ == "__main__":
    main()
