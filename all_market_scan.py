# -*- coding: utf-8 -*-
"""全市场扫描 第2步: 流动性/市值过滤 + 分层, 输出第一版全市场地图和候选池。"""
import json, os
import numpy as np

DATA_DIR = '/home/user/a-stock-monitor/data'
BASIC = os.path.join(DATA_DIR, 'all_stock_basic.json')
OUT_POOL = os.path.join(DATA_DIR, 'candidate_pool.json')

def main():
    with open(BASIC, encoding='utf-8') as f:
        stocks = json.load(f)
    print(f'粗筛后输入: {len(stocks)}只\n')

    # 第一层: 流动性 + 市值过滤
    liquid = [s for s in stocks if s['amt_yi'] >= 0.5]  # 成交额>=0.5亿
    print(f'流动性过滤(成交额>=0.5亿): {len(stocks)} -> {len(liquid)}只 (剔除{len(stocks)-len(liquid)})')

    # 市值分布
    mcaps = np.array([s['mcap_yi'] for s in liquid if s['mcap_yi'] > 0])
    print(f'市值分布: 中位数{np.median(mcaps):.0f}亿')
    print(f'  <30亿(小盘): {(mcaps<30).sum()}只')
    print(f'  30-100亿(中盘): {((mcaps>=30)&(mcaps<100)).sum()}只')
    print(f'  100-500亿(大盘): {((mcaps>=100)&(mcaps<500)).sum()}只')
    print(f'  >500亿(超大盘): {(mcaps>=500).sum()}只')

    # 第二层: 分层(流动性 x 市值)
    def tier(s):
        amt = s['amt_yi']; mc = s['mcap_yi']
        if amt >= 10 and mc >= 100: return 'A(活跃大盘)'
        if amt >= 2 and mc >= 30: return 'B(活跃中盘)'
        if amt >= 0.5: return 'C(一般)'
        return 'D(冷门)'
    for s in liquid:
        s['tier'] = tier(s)

    from collections import Counter
    cnt = Counter(s['tier'] for s in liquid)
    print('\n分层统计:')
    for t in ['A(活跃大盘)','B(活跃中盘)','C(一般)','D(冷门)']:
        print(f'  {t}: {cnt.get(t,0)}只')

    # 候选池: A+B 层(约400-800只)
    pool = [s for s in liquid if s['tier'] in ('A(活跃大盘)','B(活跃中盘)')]
    print(f'\n候选池(A+B层): {len(pool)}只')

    # PE/PB 有效统计
    pes = []
    for s in pool:
        try:
            pe = float(s['pe'])
            if 0 < pe < 100: pes.append(pe)
        except Exception: pass
    if pes:
        a = np.array(pes)
        print(f'候选池PE: 中位数{np.median(a):.1f} (仅统计0<PE<100的{len(a)}只)')

    with open(OUT_POOL, 'w', encoding='utf-8') as f:
        json.dump(pool, f, ensure_ascii=False, indent=1)
    print(f'候选池已保存: {OUT_POOL}')

if __name__ == '__main__':
    main()
