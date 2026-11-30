# -*- coding: utf-8 -*-
"""批量拉A层375只腾讯行情, 解析财务字段, 升级打分"""
import json, os, time, urllib.request

BASE = '/home/user/a-stock-monitor'
SCREEN = os.path.join(BASE, 'data/tech_screen.json')
OUT_FIN = os.path.join(BASE, 'data/finance_data.json')
OUT_POOL = os.path.join(BASE, 'data/watch_pool.json')
OUT_TABLE = os.path.join(BASE, 'data/score_table.json')

def fetch_batch(symbols):
    url = 'http://qt.gtimg.cn/q=' + ','.join(symbols)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    raw = urllib.request.urlopen(req, timeout=15).read()
    return raw.decode('gbk', errors='replace')

def parse_line(line):
    """返回 {symbol: {roe, roa, div, rev_yoy, np_yoy}}"""
    import re
    m = re.search(r'v_(\w+)="([^"]*)"', line)
    if not m:
        return None, None
    sym = m.group(1)
    p = m.group(2).split('~')
    def f(i, default=None):
        try:
            v = p[i].strip()
            return float(v) if v else default
        except Exception:
            return default
    return sym, {
        'div_yield': f(64),    # 股息率%
        'roe': f(65),          # ROE%
        'roa': f(66),          # ROA%
        'rev_yoy': f(69),      # 营收同比%
        'np_yoy': f(70),       # 净利润同比%
    }

def to_symbol(code):
    if code.startswith('6'): return 'sh' + code
    if code.startswith(('0', '3')): return 'sz' + code
    return None

def score(s):
    t = s.get('tech', {})
    p = 0
    trend = t.get('weekly_state')
    if trend == '多头': p += 3
    elif trend == '数据不足': p += 2
    else: p += 1
    box = t.get('box_state')
    if box == '箱顶附近': p += 2
    elif box == '中轨': p += 1
    pe = s.get('pe')
    if pe is None: p += 0
    elif 5 <= pe <= 40: p += 2
    elif 0 < pe < 5 or 40 < pe <= 60: p += 1
    mom = t.get('chg20', 0)
    if mom > 0: p += 1
    amt = s.get('amt_yi', 0)
    if amt >= 50: p += 2
    else: p += 1
    # 财务维度
    fin = s.get('fin', {})
    roe = fin.get('roe')
    if roe is not None:
        if roe >= 20: p += 3
        elif roe >= 15: p += 2
        elif roe >= 10: p += 1
    np_yoy = fin.get('np_yoy')
    if np_yoy is not None:
        if np_yoy > 10: p += 2
        elif np_yoy > 0: p += 1
    rev_yoy = fin.get('rev_yoy')
    if rev_yoy is not None and rev_yoy > 0: p += 1
    div = fin.get('div_yield')
    if div is not None:
        if div >= 4: p += 2
        elif div >= 2: p += 1
    return p

def excluded(s):
    pe = s.get('pe')
    if pe is None: return True
    if pe <= 0 or pe > 100: return True
    return False

def main():
    screen = json.load(open(SCREEN, encoding='utf-8'))
    fin_map = {}
    symbols = []
    for s in screen:
        sym = to_symbol(s['code'])
        if sym:
            symbols.append(sym)
            s['_sym'] = sym

    # 分批拉(每批50)
    B = 50
    for i in range(0, len(symbols), B):
        batch = symbols[i:i+B]
        for attempt in range(3):
            try:
                raw = fetch_batch(batch)
                for line in raw.strip().split('\n'):
                    sym, fin = parse_line(line)
                    if sym and fin:
                        fin_map[sym] = fin
                break
            except Exception:
                time.sleep(1 + attempt)
        print(f'  已拉 {min(i+B, len(symbols))}/{len(symbols)}')
        time.sleep(0.3)

    n_fin = 0
    for s in screen:
        fin = fin_map.get(s.pop('_sym', None), {})
        s['fin'] = fin
        if fin: n_fin += 1
        s['score'] = score(s)
        s['excluded'] = excluded(s)

    eligible = [s for s in screen if not s['excluded']]
    eligible.sort(key=lambda x: (-x['score'], -x.get('amt_yi', 0)))
    pool = [s for s in eligible if s['score'] >= 9]
    if len(pool) < 50: pool = eligible[:50]
    elif len(pool) > 100: pool = pool[:100]
    for s in pool:
        if s['score'] >= 13: s['priority'] = 'A'
        elif s['score'] >= 11: s['priority'] = 'B'
        else: s['priority'] = 'C'

    pool_out = [{
        'code': s['code'], 'name': s['name'], 'score': s['score'],
        'priority': s['priority'],
        'close': s['tech'].get('close'), 'pe': s.get('pe'), 'pb': s.get('pb'),
        'amt_yi': s.get('amt_yi'), 'mcap_yi': s.get('mcap_yi'),
        'weekly_state': s['tech'].get('weekly_state'),
        'box_state': s['tech'].get('box_state'),
        'chg20': s['tech'].get('chg20'),
        'roe': s['fin'].get('roe'), 'roa': s['fin'].get('roa'),
        'div_yield': s['fin'].get('div_yield'),
        'rev_yoy': s['fin'].get('rev_yoy'), 'np_yoy': s['fin'].get('np_yoy'),
    } for s in pool]

    json.dump(fin_map, open(OUT_FIN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(pool_out, open(OUT_POOL, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(screen, open(OUT_TABLE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    print(f'\n财务数据拉到: {n_fin}/375只')
    print(f'观察池: {len(pool_out)}只')
    pri = {}
    for s in pool: pri[s['priority']] = pri.get(s['priority'], 0) + 1
    print(f'优先级: {pri}')
    print('\n=== 观察池TOP30 ===')
    for s in pool_out[:30]:
        print(f"[{s['priority']}] {s['name']}({s['code']}) 分{s['score']} PE{s['pe']} ROE{s['roe']}% "
              f"净利同比{s['np_yoy']}% 股息{s['div_yield']}% 周线{s['weekly_state']}")

if __name__ == '__main__':
    main()
