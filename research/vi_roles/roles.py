"""Offline-only object features and a VI Clingo policy over already authorized hits."""
from itertools import combinations
import re
from vi_mcp import logic

ACTIONS = {
    'install': ('install','einricht','setup','deploy'),
    'remove': ('lösch','entfern','delete','remove'),
    'fix': ('fehler','problem','error','fail','beheb','repair'),
    'check': ('prüf','check','test','status','monitor'),
    'access': ('zugriff','berechtig','permission','access','login','anmeld'),
    'change': ('änder','konfigur','config','update','anpass'),
    'recover': ('backup','restore','wiederherstell','sicherun'),
}
STOP = set('der die das wie eine einer eines sind mit und oder von für den dem ein auf aus was bei ist ich kann wird man'
           ' welche welcher sich haben wenn nicht auch bitte the and for with how what from this that'.split())
FIELDS = ('entity','action','context','topic','title','identifier','coverage')
def words(s):
    return {w for w in re.findall(r'[^\W_]+',s.casefold()) if len(w)>=3 and w not in STOP}

def actions(tokens):
    return {k for k,prefixes in ACTIONS.items() if any(t.startswith(prefixes) for t in tokens)}

def symbols(text,tags):
    title=words(text.split('\n')[0][:140])
    content=words(text[:600])
    groups={}
    for tag in tags:
        k,_,v=tag.partition(':')
        groups.setdefault(k,set()).update(words(v))
    def combine(*keys):
        return set().union(*(groups.get(k,set()) for k in keys))
    return (combine('host','service','tool','application','project'),actions(content),
            combine('area','space','location','environment'),combine('topic','label'),
            title,content)

def features(query,obj):
    q=words(query)
    entity,act,context,topic,title,body=obj
    return frozenset(k for k,ok in zip(FIELDS,(
        q & entity, actions(q) & act, q & context, q & topic, q & title,
        any(any(c.isdigit() for c in w) for w in q & body),
        bool(q) and 2*len(q & body)>=len(q))) if ok)

def candidates():
    return [()] + [c for n in (1,2) for c in combinations(sorted(FIELDS),n)]

def promote(flags, rule):
    return sorted(range(len(flags)), key=lambda i: not flags[i].issuperset(rule))

def fit(rows):
    def loss(rule):
        hits=sum(g[promote(f,rule)[0]]>=2 for f,g in rows)
        return -hits,len(rule),rule
    return min(candidates(),key=loss)

def compile_rule(rule):
    """Compile the selected rule over binary facts. No user text enters solver source."""
    if rule not in candidates():
        raise ValueError('unknown rule')
    truth={}
    for n in range(len(rule)+1):
        for subset in combinations(rule,n):
            source=['candidate(1)']+[f'{k}(1)' for k in subset]
            source.append('selected(X) <= '+' & '.join(['candidate(X)']+[f'{k}(X)' for k in rule]))
            result=logic.check('\n'.join(source))
            if (not result['vollstaendig'] or result['zustand']!='erfuellt'
                    or result['modelle']!=1 or result['evidenz']!='inferred'):
                raise RuntimeError('indeterminate VI inference')
            truth[frozenset(subset)]='selected(1)' in result['folgerungen']
            assert truth[frozenset(subset)] == (len(subset)==len(rule))
    def apply(flags):
        return sorted(range(len(flags)),key=lambda i:not truth[flags[i].intersection(rule)])
    return apply
