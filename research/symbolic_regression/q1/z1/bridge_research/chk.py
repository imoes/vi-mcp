import json,sys,collections
d=json.load(open(sys.argv[1]))
c=collections.Counter()
for x in d:
    if x['type']!='compositional': continue
    c['n']+=1
    ev=x['evidences']; eid=x['evidences_id']
    if len(ev)!=2: c['not2']+=1; continue
    bridge=ev[0][2]; s2=ev[1][0]
    if eid[0][2]==eid[1][0]: c['qid_join']+=1
    if bridge==s2: c['str_join']+=1
    ctx={t:' '.join(s) for t,s in x['context']}
    sf_titles=[t for t,_ in x['supporting_facts']]
    gold=list(dict.fromkeys(sf_titles))
    q=x['entity_ids'].split('_')
    if eid[1][0] in q: c['bridgeQID_in_entity_ids']+=1
    if bridge in ctx: c['bridge_is_a_context_title']+=1
    if bridge in gold: c['bridge_is_gold_title']+=1
    p1=ev[0][0]
    if p1 in ctx and bridge in ctx[p1]: c['bridge_str_in_p1_text']+=1
    if bridge in gold and bridge in ctx and bridge in ctx[bridge]: c['bridge_str_in_own_p2_text']+=1
    if bridge in gold:
        first=ctx[bridge].split()[:2]
        if ' '.join(bridge.split()[:1]) in ' '.join(ctx[bridge].split()[:8]): c['bridge_firstword_in_p2_first8']+=1
for k,v in c.items(): print(k,v, round(100*v/c['n'],1))
