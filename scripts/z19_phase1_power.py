"""Z19 Phase 1 power (PREREG_Z19_PHASE1 §6): the table on the coordinator's pinned design-only counts (2026-12-25), and a
simulation of the §8 harm confidence sequence (Howard et al. 1810.08240, Thm. 4 / Eq. 24, Eq. 25). Reads no data.
Run: python3 scripts/z19_phase1_power.py  (numpy; the second simulation block below is the one quoted in §6.2)."""
import math, numpy as np
per_day=254.4; held=0.2061; ok=0.948
sizes={1:275,2:169,3:98,4:2285}; tot=sum(sizes.values()); kmean=sum(k*v for k,v in sizes.items())/tot
pk=np.array([sizes[k]/tot for k in (1,2,3,4)])
def table(rho, days_list, nt_frac=0.4):
    varG=0.25*(1/(1-rho)+1/rho)
    for D in days_list:
        N=per_day*D*(1-held)*ok*kmean; Nt=nt_frac*N
        ame=2.80*math.sqrt(0.25/(N*rho*(1-rho)))
        se=math.sqrt(varG/Nt)
        print(f"rho={rho} D={D} pairs={N:,.0f} test={Nt:,.0f} AME(all)={ame*100:.1f}pp AUTOC+-={2.487*se/0.3466*100:.1f}pp top10={2.487*se/0.2303*100:.1f}pp Qini+-={2.487*se*math.sqrt(1/12)/0.125*100:.1f}pp withheld/hint={held+(1-held)*rho:.2f}")
print(f"k mean {kmean:.3f}; pairs/day labelled {per_day*(1-held)*ok*kmean:.0f}; coin pairs/day {per_day*(1-held)*kmean:.0f}")
for rho in (0.15,0.20,0.25): table(rho,(28,56,91))
# days to reach 41,100 coin pairs (design)
for rate in (254.4,380):
    print(f"rate {rate}: days to 41,100 coin pairs = {41100/(rate*(1-held)*kmean):.0f}")
# F3: CS sensitivity by simulation
def cs_lower(X, c0):
    Xp=(X+c0)/(2*c0); t=np.arange(1,len(X)+1)
    mean=np.cumsum(Xp)/t
    prev=np.concatenate([[0.5],mean[:-1]])  # predictable mean for V
    V=np.cumsum((Xp-prev)**2); Vv=np.maximum(V,1)
    ll=np.log(np.log(2*Vv))
    rad=np.sqrt(1.7*Vv*(ll+3.8)+3.4*ll+13)/t
    lo=(mean-rad)*2*c0-c0
    return lo, rad*2*c0
def sim(rho, n, delta, rng, base=0.5):
    k=rng.choice([1,2,3,4],size=n,p=pk); P=(1-rho)**k
    Z=rng.random(n)<P
    y=np.where(Z, rng.random(n)<base+delta/2, rng.random(n)<base-delta/2).astype(float)
    t=np.arange(1,n+1); yhat=np.concatenate([[0.5],np.cumsum(y)[:-1]/t[:-1]])
    X=(Z-P)/(P*(1-P))*(y-yhat)
    c0=1/min(min(p,1-p) for p in [(1-rho)**kk for kk in (1,2,3,4)])
    return cs_lower(X,c0), c0
rng=np.random.default_rng(20261225)
for rho in (0.15,0.25):
  n=int(41100/kmean*ok)
  (lo,rad),c0=sim(rho,n,0.0,rng)
  print(f"rho {rho}: c0={c0:.2f} n_actions={n} radius at end={rad[-1]*100:.1f}pp")
  for d in (0.04,0.06,0.08,0.10,0.12):
    hits_end=0; hits_any=0
    for r in range(200):
      (lo,_),_=sim(rho,n,d,rng); hits_end+=lo[-1]>0; hits_any+=(lo>0).any()
    print(f"   delta {d*100:.0f}pp: stop by end in {hits_any/200:.0%} of runs")
  (lo,_),_=sim(rho,n,0.0,rng)
rng=np.random.default_rng(20261226)
rho=0.25; n=int(41100/kmean*ok)
for d in (0.0,0.02,0.03,0.04):
    hits=0
    for r in range(400):
        (lo,_),_=sim(rho,n,d,rng); hits+=(lo>0).any()
    print(f"delta {d*100:.0f}pp: stop by end in {hits/400:.1%} of 400 runs")
n28=int(254.4*28*(1-held)*ok)
(lo,rad),_=sim(rho,n28,0.0,rng); print("radius after 28 days", round(rad[-1]*100,1),"pp; n",n28)
