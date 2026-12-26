from tempfile import TemporaryDirectory
from pathlib import Path
from vi_mcp import memory
from research.vi_candidates.index import retrieve,fuse

with TemporaryDirectory() as tmp:
    memory.open_db(Path(tmp)/'test.db')
    try:
        docs=[('one','p','alpha prüfen','',[]),('two','p','alpha prüfen','',[]),
              ('three','q','other','',['service:beta']),('four','r','abc','alpha',[])]
        queries=['alpha prüfen','beta','', 'gamma']
        rows=list(retrieve(docs,queries))
        assert rows==list(retrieve(reversed(docs),queries))
        assert rows[0][1][0]==('p','one') and len(rows[0][0])==2
        assert rows[1]==([],[('q','three')])
        assert rows[2:]==[([],[]),([],[])]
        assert list(retrieve([],queries))==[([],[])]*4
        assert fuse(['p','q','q'],['q','r'])==['q','p','r']
        assert fuse(['a','b'],[])==['a','b']
    finally:
        memory.close_db()
from research.vi_candidates.extra import supplement
assert supplement(['p'],[('p','x'),('q','y')],[('q','z'),('r','w')],2)==[('q','z'),('r','w')]
assert supplement([],[],[('a','1')],0)==[]
assert supplement([],[],[('a','1')])==[('a','1')]
from research.vi_candidates.identity import align
tags=['page:123','space:qa']
assert align('old/123',tags,[('new',tags)]*3)=='new'
assert align('old/123',tags,[('new',tags),('other',tags)])=='old/123'
assert align('old/1234',tags,[('new',tags)])=='old/1234'
assert align('old/123',tags,[('new',['page:123','space:dev'])])=='old/123'
print('Candidate, identity and supplement checks passed')
