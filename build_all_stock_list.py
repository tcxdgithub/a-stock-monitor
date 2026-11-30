# -*- coding: utf-8 -*-
"""全市场扫描 第1步(东方财富接口): 拉全A股票列表+行情, 粗筛剔除ST/退市, 保存。"""
import requests, json, os, time, math
import numpy as np

DATA_DIR = '/home/user/a-stock-monitor/data'
OUT = os.path.join(DATA_DIR, 'all_stock_basic.json')
HEADERS = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}

def fetch_page(pn, pz=100):
    url = 'http://82.push2.eastmoney.com/api/qt/clist/get'
    params = {
        'pn': pn, 'pz': pz, 'po': 1, 'np': 1, 'fltt': 2, 'invt': 2,
        'fid': 'f6', 'fs': 'm:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23',
        'fields': 'f2,f3,f5,f6,f8,f9,f12,f14,f20,f23,f26'
    }
    r = requests.get(url, params=params, headers=HEADERS, timeout=15)
    return r.json()

def main():
    data = fetch_page(1)
    if not data.get('data') or not data['data'].get('diff'):
        print('接口异常:', json.dumps(data, ensure_ascii=False)[:300]); return
    total = data['data']['total']
    print(f'全A股票总数: {total}')

    all_rows = []
    pages = math.ceil(total / 100)
    for pn in range(1, pages + 1):
        d = fetch_page(pn)
        if d.get('data') and d['data'].get('diff'):
            diff = d['data']['diff']
            if isinstance(diff, list):
                all_rows.extend(diff)
            else:
                all_rows.extend(diff.values())
        if pn % 10 == 0:
            print(f'  已拉 {pn}/{pages} 页, 累计 {len(all_rows)} 条')
        time.sleep(0.25)
    print(f'拉到 {len(all_rows)} 条')

    def to_float(v):
        try:
            return float(v) if v not in (None, '', '-', '--') else 0.0
        except Exception:
            return 0.0

    result = []; st_count = 0
    for row in all_rows:
        code = row.get('f12', '')
        name = row.get('f14', '')
        amt = to_float(row.get('f6'))
        mcap = to_float(row.get('f20'))
        if 'ST' in name.upper() or '退' in name:
            st_count += 1; continue
        result.append({
            'code': code, 'name': name,
            'amt_yi': round(amt/1e8, 2),
            'mcap_yi': round(mcap/1e8, 2),
            'pe': row.get('f9', ''), 'pb': row.get('f23', ''),
            'turnover': row.get('f8', ''),
        })
    print(f'剔除ST/退市: {st_count}只, 粗筛后: {len(result)}只')

    amts = np.array([r['amt_yi'] for r in result if r['amt_yi'] > 0])
    print(f'\n成交额分布: 中位数{np.median(amts):.2f}亿 均值{amts.mean():.2f}亿')
    print(f'  <0.5亿(流动性死): {(amts<0.5).sum()}只')
    print(f'  0.5-2亿: {((amts>=0.5)&(amts<2)).sum()}只')
    print(f'  2-10亿: {((amts>=2)&(amts<10)).sum()}只')
    print(f'  >10亿: {(amts>=10).sum()}只')

    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(f'\n已保存: {OUT}')

if __name__ == '__main__':
    main()
