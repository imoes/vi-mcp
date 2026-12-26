def supplement(original, lexical, symbolic, budget=4):
    """Preserve existing groups. Return at most budget extra page/object pairs."""
    if budget < 0:
        raise ValueError('negative budget')
    seen=set(original)
    result=[]
    from itertools import zip_longest
    for pair in zip_longest(symbolic,lexical):
        for hit in pair:
            if len(result)==budget:
                return result
            if hit is not None and hit[0] not in seen:
                seen.add(hit[0])
                result.append(hit)
    return result
