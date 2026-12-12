"""Z1-F (PREREG_Z1_F.md §3 step 5, §6): open the reserved set ONCE. CPU.
  open FRESH.json EXPECTED_SHA256 LAST_KNOWN_READ_ISO TOKENIZER.json KIT_DIR
1. manifest.json: os.stat of FRESH (size, mtime, atime, ctime, mode, uid) is written BEFORE any byte is read.
2. Stop unless atime <= LAST_KNOWN_READ_ISO (the last known code read; ext4 relatime: atime moves only when it is older than mtime
   or than 24 h, so this shows "no read since about 24 h after the last atime update", not more).
3. sha256 of FRESH; stop unless it equals EXPECTED_SHA256.
4. One pass, gold-free except for the gold-paragraph choice (qread_rows.gold_paras uses the supporting titles, as every Z1 arm):
   KIT_DIR/dev_fresh8_800.json  a byte copy, for the list reads (fresh7's slot reads its dev file the same way)
   KIT_DIR/items_fresh8.json    the chain questions with their gold paragraphs (qread_rows.items), for A1
   KIT_DIR/rows_fresh8.jsonl    the chain items encoded for the span reader (span_data.context/encode/row), for the GPU host
   KIT_DIR/ctx_fresh8.json      their context, offsets and sequence ids (stays on the CPU host, for fz1_score.py fresh)
The manifest gets the sha256 of every output and the counts (no question text, no answer)."""
import datetime as dt
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def iso(t):
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def stat_record(p):
    st = os.stat(p)
    return {"size": st.st_size, "mtime": iso(st.st_mtime), "atime": iso(st.st_atime), "ctime": iso(st.st_ctime),
            "mode": oct(st.st_mode & 0o7777), "uid": st.st_uid, "atime_epoch": st.st_atime}


def atime_ok(atime_epoch, last_known_iso):
    last = dt.datetime.strptime(last_known_iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc).timestamp()
    return atime_epoch <= last


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def open_set(fresh_p, expected, last_known, tok_p, kit):
    kit = Path(kit); kit.mkdir(parents=True, exist_ok=True)
    man = {"file": Path(fresh_p).name, "stat_before_any_read": stat_record(fresh_p), "last_known_read": last_known,
           "stamp": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    json.dump(man, open(kit / "manifest.json", "w"), indent=1)
    man["atime_ok"] = atime_ok(man["stat_before_any_read"]["atime_epoch"], last_known)
    if not man["atime_ok"]:
        json.dump(man, open(kit / "manifest.json", "w"), indent=1)
        sys.exit("STOP: atime is later than the last known code read")
    man["sha256"] = sha(fresh_p)
    man["sha_ok"] = man["sha256"] == expected
    if not man["sha_ok"]:
        json.dump(man, open(kit / "manifest.json", "w"), indent=1)
        sys.exit("STOP: sha256 differs")
    import qread_rows as QR
    import span_data as SD
    shutil.copyfile(fresh_p, kit / "dev_fresh8_800.json")
    QR.items(str(kit / "items_fresh8.json"), [fresh_p])
    items = sorted(json.load(open(kit / "items_fresh8.json")), key=lambda x: x["id"])
    tok = SD.load_tok(tok_p)
    ctx, trunc = {}, 0
    with open(kit / "rows_fresh8.jsonl", "w") as f:
        for x in items:
            c = SD.context(x["paras"])
            ids, offs, sid = SD.encode(tok, x["question"], c)
            trunc += len(ids) >= SD.MAX_LEN
            f.write(json.dumps(SD.row(x["id"], ids, sid), separators=(",", ":")) + "\n")
            ctx[x["id"]] = {"context": c, "offsets": offs, "seq": sid}
    json.dump(ctx, open(kit / "ctx_fresh8.json", "w"), ensure_ascii=False, sort_keys=True)
    man["counts"] = {"chain_items": len(items), "truncated_rows": trunc,
                     "paragraphs_per_item": sorted({len(x["paras"]) for x in items})}
    man["outputs"] = {n: sha(kit / n) for n in ("dev_fresh8_800.json", "items_fresh8.json", "rows_fresh8.jsonl", "ctx_fresh8.json")}
    json.dump(man, open(kit / "manifest.json", "w"), indent=1)
    print(json.dumps(man, indent=1))


if __name__ == "__main__":
    if len(sys.argv) == 7 and sys.argv[1] == "open":
        open_set(*sys.argv[2:])
    else:
        print(__doc__)
        sys.exit(2)
