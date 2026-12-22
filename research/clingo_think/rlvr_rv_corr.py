import json, math, random, sys
rows=[json.loads(x) for x in open(sys.argv[1])]
def r(a,b):
    n=len(a); ma=sum(a)/n; mb=sum(b)/n
    sa=sum((x-ma)**2 for x in a); sb=sum((x-mb)**2 for x in b)
    return None if sa*sb==0 else sum((x-ma)*(y-mb) for x,y in zip(a,b))/math.sqrt(sa*sb)
R=[x["r"] for x in rows]; V=[x["v"] for x in rows]; I=[x["item"] for x in rows]
print("n",len(rows),"mean r",sum(R)/len(R),"sum v",sum(V),"sum item",sum(I),"trunc",sum(x["truncated"] for x in rows),"groups",len({(x["step"],x["id"]) for x in rows}))
print("r(R,V)",r(R,V),"r(R,item)",r(R,I))
# what |r| an independent coin gives on these same verdicts (5000 redraws, fixed seed)
rnd=random.Random("ct-z12-rlvr:corr-null"); z=[]
for _ in range(5000):
    z.append(abs(r([float(rnd.random()<.5) for _ in R],V)))
obs=abs(r(R,V))
print("null P(|r|<0.05)",sum(x<.05 for x in z)/5000,"null 95% |r|",sorted(z)[4749],"null P(|r|>=obs)",sum(x>=obs-1e-12 for x in z)/5000)
