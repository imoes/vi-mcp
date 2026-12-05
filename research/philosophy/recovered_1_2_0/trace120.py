"""The kollektiv 1.2.0 judge answer of kit35 stage B, from facts — assembled from code recovered read-only from the transcript of the
old coordinator session d42f00b9 (RECOVERY.md here). Nothing below re-implements a trace step: each step is the recovered source,
loaded verbatim:
  count_trace          tool_result_kit8_60_86.txt (build_kit8.py lines 60-85 as printed by `sed -n 60,86p` on 18.11.2026 12:18:23Z)
  value check          value_trace.py   (Write 16.11.2026 16:33:17Z, never changed afterwards)
  duty check           duty_trace.py    (Write 16.11.2026 12:34:55Z, never changed afterwards)
  statement line       build_kit28_record.py `statements` + `add_line` (Write 17.11.2026 09:07:15Z)
  copy form + h7       build_kit31_replayed_record.py `statements_line` + `full_trace` (Write 18.11 07:31:33Z + 4 patches, RECOVERY.md)
  composition          build_kit20.py lines 43-60 (reading + count + value (kit22 patch) + duty + verdict) — written out below
RECONSTRUCTED (not recovered, named): the regexes LINE and SOURCE that build_kit8.py defined above line 60, and this glue. The
acceptance test (accept_test.py) decides whether the whole reproduces kit35's rows; a single miss means the generator is not used."""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import duty_trace as dt  # noqa: E402
import value_trace as vt  # noqa: E402

# RECONSTRUCTED: the facts are in pt.facts_text form, e.g. "line(s1, pos, fam_a, y)"; four captures each, as count_trace unpacks them.
LINE = re.compile(r"line\((\w+),\s*(\w+),\s*(\w+),\s*(\w+)\)")
SOURCE = re.compile(r"source\((\w+),\s*(\w+),\s*(\w+),\s*(\w+)\)")


def _load(text, names, extra):
    ns = dict(extra)
    exec(compile(text, "<recovered>", "exec"), ns)
    return [ns[n] for n in names]


def _slice(path, start, end):
    s = Path(path).read_text(encoding="utf-8")
    return s[s.index(start):s.index(end)]


def build(ph, pt):
    """returns answer(pkg, facts_text, reading) -> the full judge answer (reading = the row's own Facts block, 'Facts:\\n…')"""
    # RECOVERED (build_kit30.py patch, tool call toolu_01TvCs8UGQUXJN9WWJYb6kS8, 17.11.2026 20:51:51Z): "a check result keeps at most
    # MAX_SHOWN = 200 derived atoms; worlds of 10–12 statements derive more … For building data the cap is lifted here only."
    import importlib
    importlib.import_module(ph.__name__.rsplit(".", 1)[0] + ".notation").MAX_SHOWN = 10 ** 6
    kit8 =(HERE / "tool_result_kit8_60_86.txt").read_text(encoding="utf-8").split("\n=====\n")[0]
    (count_trace,) = _load(kit8, ["count_trace"], {"re": re, "ph": ph, "LINE": LINE, "SOURCE": SOURCE})
    statements, add_line = _load(_slice(HERE / "build_kit28_record.py", "SUBJ = re.compile", "if K28.exists()"),
                                 ["statements", "add_line"], {"re": re})
    statements_line, full_trace = _load(_slice(HERE / "build_kit31_replayed_record.py", "def statements_line", "# ---- evaluation worlds"),
                                        ["statements_line", "full_trace"], {"re": re, "STMT": "copy"})

    def answer(pkg, facts_text, reading, facts_tuples):
        derived = {x.replace(" ", "") for x in ph.solve(pkg, facts_text)["folgerungen"]}
        v = pt.verdict(pkg, facts_tuples)
        trace = (count_trace(pkg, facts_text) + "\n\n" + vt.checked_value_trace(derived) + "\n\n" + dt.checked_trace(derived))
        a = reading + "\n\n" + trace + "\n\n" + pt.speak(pkg, v)
        a, ok = add_line(a, facts_text)
        assert ok
        a = statements_line(a, facts_text)
        return full_trace(a, {})
    return answer
