"""Z7 label census: how many usable labels a read-only production copy holds for the pairwise query adapter.
Counts only (no model, no ranking, no outcome); run before the preregistration is frozen and reported in it.
Opens the copy with plain sqlite3 (mode=ro&immutable=1), never through vi_mcp.memory (its migration writes a backup).
Usage: python3 -I label_census.py PATH/vi.db  -> JSON on stdout (aggregates only, no query text, no object ids)."""
import json
import sqlite3
import sys
from collections import Counter, defaultdict


def census(path: str) -> dict:
    c = sqlite3.connect(f"file:{path}?mode=ro&immutable=1", uri=True)
    out: dict = {}
    rows = c.execute("SELECT search, ts, search_ts, query, search_kind, object_id, grade, version FROM relevance_judgment").fetchall()
    out["judgments"] = len(rows)
    out["grades"] = {str(k): v for k, v in sorted(Counter(r[6] for r in rows).items(), key=lambda kv: (kv[0] is None, kv[0] or 0))}
    out["judge_versions"] = len({r[7] for r in rows})
    out["search_kinds"] = dict(Counter(r[4] for r in rows))
    per = defaultdict(lambda: {"pos": set(), "neg": set(), "mid": set(), "ts": None, "query": None})
    for search, ts, sts, query, kind, oid, grade, _v in rows:
        e = per[search]
        e["ts"] = sts or ts
        e["query"] = " ".join(str(query or "").split())
        (e["pos"] if grade is not None and grade >= 2 else e["neg"] if grade == 0 else e["mid"]).add(oid)
    out["judged_searches"] = len(per)
    paired = [s for s, e in per.items() if e["pos"] and e["neg"]]
    out["searches_with_pos_and_neg"] = len(paired)
    out["searches_with_pos_only"] = sum(1 for e in per.values() if e["pos"] and not e["neg"])
    out["searches_with_no_pos"] = sum(1 for e in per.values() if not e["pos"])
    out["pairs_total"] = sum(len(per[s]["pos"]) * len(per[s]["neg"]) for s in paired)
    out["distinct_query_texts_paired"] = len({per[s]["query"] for s in paired})
    ts = sorted(per[s]["ts"] for s in paired if per[s]["ts"])
    out["paired_time_range"] = [ts[0][:10], ts[-1][:10]] if ts else None
    out["paired_by_month"] = dict(sorted(Counter(t[:7] for t in ts).items()))
    # searches with at least one positive whose object has a stored vector (the adapter needs vectors)
    have_vec = {r[0] for r in c.execute("SELECT id FROM vector")}
    out["vectors"] = len(have_vec)
    out["paired_with_vectors_both_sides"] = sum(
        1 for s in paired if (per[s]["pos"] & have_vec) and (per[s]["neg"] & have_vec))
    # session context available? search_log rows by conversation
    sl = c.execute("SELECT ts, instance, conversation, query FROM search_log").fetchall()
    out["search_log_rows"] = len(sl)
    out["search_log_conversations"] = len({r[2] for r in sl})
    out["search_log_instances"] = len({r[1] for r in sl})
    sl_q = {(" ".join(str(r[3] or "").split())) for r in sl}
    out["paired_queries_found_in_search_log"] = sum(1 for s in paired if per[s]["query"] in sl_q)
    st = c.execute("SELECT state, model, dim, ts FROM query_adapter").fetchone()
    out["query_adapter_state"] = {"state": st[0], "model": st[1], "dim": st[2], "ts": st[3]} if st else None
    return out


if __name__ == "__main__":
    print(json.dumps(census(sys.argv[1]), indent=1, sort_keys=True))
