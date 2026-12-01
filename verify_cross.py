import pickle, statistics as st
d = pickle.load(open('data/kline_allmarket.pkl','rb'))

def stats(rets):
    n=len(rets)
    if n==0: return (0,0,0,0)
    m=st.mean(rets); s=st.stdev(rets) if n>1 else 0
    t=m/(s/n**0.5) if s>0 else 0
    win=sum(1 for r in rets if r>0)/n*100
    return (n, m*100, win, t)

body_ratio=0.15     # 实体/振幅 <=15% 视为十字线
vol_mult=2.0        # 倍量
drop_pct=-0.03      # 前5日跌幅<=-3% 视为"一路下跌之后"
sig_up=[];sig_dn=[];base=[]
sig_up_v=[];sig_dn_v=[]  # 只要倍量、不要位置
all1=[]
for code,ks in d.items():
    n=len(ks)
    if n<60: continue
    for i in range(30,n-6):
        hi,lo,op,cl,vo = ks[i]['high'],ks[i]['low'],ks[i]['open'],ks[i]['close'],ks[i]['volume']
        rng=hi-lo
        if rng<=0: continue
        prev5 = ks[i-5]['close']/ks[i]['close']-1   # 前5日到十字线日的涨跌
        vol5 = st.mean([ks[j]['volume'] for j in range(i-5,i)])
        body=abs(cl-op)
        r1=ks[i+2]['close']/ks[i+1]['close']-1
        all1.append(ks[i+1]['close']/ks[i]['close']-1)
        if body/rng > body_ratio: continue
        is_vol = vo >= vol_mult*vol5
        nxt=ks[i+1]
        if is_vol:
            if nxt['close']>hi:   sig_up_v.append(r1)
            elif nxt['close']<lo: sig_dn_v.append(r1)
        if is_vol and prev5 < drop_pct:
            if nxt['close']>hi:   sig_up.append(r1)
            elif nxt['close']<lo: sig_dn.append(r1)
print("全样本日均收益      ", "n=%d 均值=%.3f%% 胜率=%.1f%%" % (len(all1), st.mean(all1)*100, sum(1 for r in all1 if r>0)/len(all1)*100))
for nm,s in [("十字线+倍量+突破上沿(看涨)",sig_up_v),("十字线+倍量+跌破下沿(看跌)",sig_dn_v),
             ("十字线+倍量+暴跌后+突破上沿",sig_up),("十字线+倍量+暴跌后+跌破下沿",sig_dn)]:
    n,m,w,t = stats(s)
    print(f"{nm:<26} n={n:<5} 持有1日均值={m:+.3f}% 胜率={w:.1f}% t={t:+.2f}")
