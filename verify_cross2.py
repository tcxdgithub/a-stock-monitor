import pickle, statistics as st
d = pickle.load(open('data/kline_allmarket.pkl','rb'))
recs=[]
for code,ks in d.items():
    n=len(ks)
    if n<60: continue
    for i in range(30,n-6):
        hi,lo,op,cl,vo = ks[i]['high'],ks[i]['low'],ks[i]['open'],ks[i]['close'],ks[i]['volume']
        rng=hi-lo
        if rng<=0: continue
        if abs(cl-op)/rng > 0.15: continue
        vol5 = st.mean([ks[j]['volume'] for j in range(i-5,i)])
        if vo < 2.0*vol5: continue
        nxt=ks[i+1]
        side = 1 if nxt['close']>hi else (-1 if nxt['close']<lo else 0)
        if side==0: continue
        r1=ks[i+2]['close']/nxt['close']-1
        r3=ks[i+4]['close']/nxt['close']-1
        r5=ks[i+6]['close']/nxt['close']-1
        recs.append((ks[i]['date'][:4], side, r1, r3, r5))
def s(rows,k):
    n=len(rows); m=st.mean([r[k] for r in rows]); sd=st.stdev([r[k] for r in rows]) if n>1 else 0
    t=m/(sd/n**0.5) if sd>0 else 0; w=sum(1 for r in rows if r[k]>0)/n*100
    return f"n={n:<4} 均值={m*100:+.2f}% 胜率={w:.0f}% t={t:+.1f}"
ups=[r for r in recs if r[1]==1]; dns=[r for r in recs if r[1]==-1]
print("【看涨：突破上沿】持有1日", s(ups,2), "| 3日", s(ups,3), "| 5日", s(ups,4))
print("【看跌：跌破下沿】持有1日", s(dns,2), "| 3日", s(dns,3), "| 5日", s(dns,4))
print("\n分年（看涨/1日）:")
for y in ["2023","2024","2025","2026"]:
    rs=[r for r in ups if r[0]==y]
    print(" ", y, s(rs,2) if rs else "n=0")
print("分年（看跌/1日）:")
for y in ["2023","2024","2025","2026"]:
    rs=[r for r in dns if r[0]==y]
    print(" ", y, s(rs,2) if rs else "n=0")
