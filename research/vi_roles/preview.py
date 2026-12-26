"""Experimental, opt-in preview. The caller supplies already authorized VI search hits."""
from research.vi_roles.roles import compile_rule, features, symbols

def previewer():
    """Initialize in an isolated VI with an open database, before processing requests."""
    ordering = compile_rule(('coverage','title'))

    def preview(query, hits, group_of=lambda o:o.id):
        """Return a new list. Preserve the first four distinct groups, and order within groups.

        For page scoring pass evaluation.group_of. Otherwise use object-level ordering.
        Never fetch new hits, execute an action or write a rating.
        """
        hits = list(hits)
        groups = [group_of(o) for o in hits]
        eligible = list(dict.fromkeys(groups))[:4]
        flags = [features(query, symbols(o.text, o.hashtags)) for o in hits]
        proposed = list(dict.fromkeys(groups[i] for i in ordering(flags) if groups[i] in eligible))
        # Change only the first representative of each of the four groups.
        # If a group has repeated chunks, maintain their relative order.
        if len(eligible) < 2 or eligible == proposed:
            return hits
        first = [groups.index(k) for k in proposed]
        return [hits[i] for i in first] + [o for i,o in enumerate(hits) if i not in first]
    return preview
