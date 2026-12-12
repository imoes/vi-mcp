"""Z1 bridge check, stage 0 (DRAFT_PREREG_Z1_bridge.md): an alias table from Wikidata by English Wikipedia title.
Input side only: the paragraph titles of the given 2Wiki question files; never questions or answers. Read-only requests to the public
Wikidata API (wbgetentities, sites=enwiki, at most 50 titles per request, one request in flight, a pause between requests), a generic
User-Agent without names or addresses. Resumable: titles already in OUT are not asked again.
Output, one line per title: {"title", "qid" (or null), "label", "aliases"} — English label and aliases only.
usage: wikidata_aliases.py OUT.jsonl SET.json ...      (refuses any file named *fresh8*)"""
import json
import sys
import urllib.error
import time
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://www.wikidata.org/w/api.php"
AGENT = "research-alias-lookup/0.1 (batch, read-only)"
BATCH, PAUSE, TRIES = 50, 2.0, 6


def titles_of(paths):
    out = []
    for p in paths:
        assert "fresh8" not in Path(p).name, "the reserved set is never read"
        for x in json.load(open(p)):
            out += [t for t, _ in x["context"]]
    return list(dict.fromkeys(out))


def request(titles, opener=urllib.request.urlopen, sleep=time.sleep):
    """one batch; on 429/503 wait as the server says (Retry-After, else 30 s doubling) and ask again, at most TRIES times"""
    for k in range(TRIES):
        try:
            resp = _request(titles, opener)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503) or k == TRIES - 1:
                raise
            wait = e.headers.get("Retry-After") if e.headers else None
            sleep(float(wait) if wait and wait.isdigit() else 30.0 * 2 ** k)
            continue
        err = resp.get("error")
        if not err:
            return resp
        if err.get("code") != "maxlag" or k == TRIES - 1:
            raise RuntimeError(f"API error {err.get('code')}")   # never written as 'no item'
        sleep(30.0 * 2 ** k)
    raise RuntimeError("unreachable")


def _request(titles, opener):
    q = urllib.parse.urlencode({"action": "wbgetentities", "sites": "enwiki", "titles": "|".join(titles), "props": "labels|aliases|sitelinks",
                                "languages": "en", "sitefilter": "enwiki", "maxlag": "5", "format": "json"})
    req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": AGENT})
    with opener(req) as r:
        return json.loads(r.read().decode())


def parse(resp, titles):
    """{title: row}; a title without an item gets qid None (counted, never dropped silently)"""
    found = {}
    for qid, e in resp.get("entities", {}).items():
        t = e.get("sitelinks", {}).get("enwiki", {}).get("title")
        if "missing" in e or not t:
            continue
        found[t] = {"title": t, "qid": qid, "label": e.get("labels", {}).get("en", {}).get("value"),
                    "aliases": [a["value"] for a in e.get("aliases", {}).get("en", [])]}
    norm = {k.replace("_", " "): v for k, v in found.items()}
    return {t: norm.get(t, {"title": t, "qid": None, "label": None, "aliases": []}) for t in titles}


def main(out, sets, opener=urllib.request.urlopen, pause=PAUSE):
    done = {json.loads(line)["title"] for line in open(out)} if Path(out).exists() else set()
    todo = [t for t in titles_of(sets) if t not in done]
    with open(out, "a") as f:
        for k in range(0, len(todo), BATCH):
            part = todo[k:k + BATCH]
            for row in parse(request(part, opener), part).values():
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            time.sleep(pause)
    rows = [json.loads(line) for line in open(out)]
    print(json.dumps({"titles": len(rows), "with_item": sum(r["qid"] is not None for r in rows), "asked_now": len(todo)}))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
