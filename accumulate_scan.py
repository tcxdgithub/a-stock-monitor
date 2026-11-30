# -*- coding: utf-8 -*-
"""吸筹识别: 主力净流入多 + 涨幅小 + 位置低(新浪资金流接口)"""
import json, os, time, urllib.request

BASE = '/home/user/a-stock-monitor'
POOL = os.path.join(BASE, 'data/watch_pool.json')
OUT = os.path.join(BASE, 'data/accumulate_candidates.json')

UA = {'User-Agent': 'Mozilla/5.0'}

def to_symbol(code):
    if code.startswith('6'): return 'sh' + code
    if code.startswith(('0', '3')): return 'sz' + code
    return None

def fetch_fundflow(sym):
    url = f'https://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/MoneyFlow.ssl_qsfx_zjlrqs?page=1&num=2&sort=opendate&asc=0&daima={sym}'
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=UA)
            raw = urllib.request.urlopen(req, timeout=12).read()
            data = json.loads(raw.decode('utf-8', errors='replace'))
            if data and isinstance(data, list):
                return data[0]  # 最新一天
        except Exception:
            pass
        time.sleep(0.4 + attempt)
    return None

def pos_score(box_state):
    if box_state == '箱底附近': return 0.1
    if box_state == '中轨': return 0.5
    if box_state == '箱顶附近': return 0.9
    return 0.5

def main():
    pool = json.load(open(POOL, encoding='utf-8'))
    rows = []
    n_ok = 0
    for i, s in enumerate(pool):
        sym = to_symbol(s['code'])
        if not sym:
            continue
        d = fetch_fundflow(sym)
        if not d:
            continue
        n_ok += 1
        r0_net = float(d.get('r0_net', 0)) / 1e8      # 主力净流入(亿)
        chg = float(d.get('changeratio', 0)) * 100     # 涨跌幅%
        netamount = float(d.get('netamount', 0)) / 1e8 # 总净流入(亿)
        pos = pos_score(s.get('box_state', ''))

        # 吸筹评分: 主力净流入(0-3) + 涨幅(0-3) + 位置(0-3)
        inflow_s = 3 if r0_net >= 5 else (2 if r0_net >= 1 else (1 if r0_net > 0 else 0))
        chg_s = 3 if chg <= 0 else (2 if chg <= 1 else (1 if chg <= 2 else 0))
        pos_s = 3 if pos <= 0.2 else (2 if pos <= 0.5 else (1 if pos <= 0.8 else 0))
        score = inflow_s + chg_s + pos_s

        rows.append({
            'name': s['name'], 'code': s['code'], 'score': score,
            'r0_net': round(r0_net, 2), 'netamount': round(netamount, 2),
            'chg': round(chg, 2), 'box_state': s.get('box_state', ''),
            'close': s.get('close'), 'pe': s.get('pe'),
            'roe': s.get('roe'), 'inflow_s': inflow_s, 'chg_s': chg_s, 'pos_s': pos_s,
        })
        if (i + 1) % 25 == 0:
            print(f'  已拉 {i+1}/{len(pool)}, 成功{n_ok}')
        time.sleep(0.15)

    rows.sort(key=lambda x: (-x['score'], -x['r0_net']))
    json.dump(rows, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    print(f'\n资金流拉到: {n_ok}/{len(pool)}只')
    strong = [r for r in rows if r['score'] >= 6]
    weak = [r for r in rows if r['score'] == 5]
    print(f'强吸筹(≥6分): {len(strong)}只; 弱吸筹(5分): {len(weak)}只')

    print('\n=== 吸筹候选(主力净流入多+涨幅小+位置低) TOP25 ===')
    print(f'{"名称":<10}{"代码":<8}{"分":<4}{"主力净流入":<12}{"总净流入":<10}{"今日%":<8}{"箱体":<10}')
    for r in rows[:25]:
        flag = '★' if r['score'] >= 6 else ''
        print(f'{r["name"]:<10}{r["code"]:<8}{r["score"]:<4}{r["r0_net"]:>8.2f}亿{r["netamount"]:>8.2f}亿'
              f'{r["chg"]:>7.2f}%{r["box_state"]:<10}{flag}')

if __name__ == '__main__':
    main()
