"""Z18 (PREREG_Z18.md §5): sentences of a context and the statement of a question, by code.

- A context is split after '.', '!' or '?' when whitespace and an upper-case letter, a digit or a quote follow; a list of premises
  (FOLIO) is taken as it is, one sentence per item.
- The statement of a question is the text after its last '?' (e.g. "Based on the above information, is the following statement true,
  false, or uncertain? X" -> "X"), else after a leading "True or false:", else the whole question.
"""
import re

_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])")


def sentences(context):
    if isinstance(context, list):
        return [s.strip() for s in context if isinstance(s, str) and s.strip()]
    return [s.strip() for s in _END.split(context.strip()) if s.strip()]


def statement(question):
    q = question.strip()
    if "?" in q.rstrip("?"):
        tail = q[q.rstrip("?").rfind("?") + 1:].strip()
        if tail:
            return tail
    m = re.match(r"(?i)\s*true or false\s*:\s*(.+)", q)
    return m.group(1).strip() if m else q
