# -*- coding: utf-8 -*-
"""批量拉新浪财务指标(毛利率/负债率/ROE/增速), 合并到打分"""
import json, os, re, time, urllib.request

BASE = '/home/user/a-stock-monitor'
SCREEN = os.path.join(BASE, 'data/score_table.json')
OUT_FIN = os.path.join(BASE, 'data/sina_finance.json')
OUT_POOL = os.path.join(BASE, 'data/watch_pool.json')
OUT_TABLE = os.path.join(BASE, 'data/score_table.json')

UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}

def fetch_fin(code):
    url = f'https://money.finance.sina.com.cn/corp/go.php/vFD_FinancialGuideLine/stockid/{code}/ctrl/2025/displaytype/4.phtml'
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=UA)
            raw = urllib.request.urlopen(req, timeout=12).read()
            html = raw.decode('gb2312', errors='replace')
            if '财务指标' in html or 'financialratios' in html:
                return html
        except Exception:
            pass
        time.sleep(0.5 + attempt)
    return None

def get_val(html, tc):
    m = re.search(rf"financialratios{tc}'[^>]*>[^<]*</a></td><td>([^<]*)</td>", html)
    if not m:
        return None
    v = m.group(1).strip()
    if v in ('', '--'):
        return None
    try:
        return float(v)
    except Exception:
        return None

def parse_fin(code, html):
    cost_rate = get_val(html, 31)      # 主营业务成本率%
    gross = (100 - cost_rate) if cost_rate is not None else None
    return {
        'gross_margin': gross,          # 毛利率(反推)
        'debt_ratio': get_val(html, 56),   # 资产负债率%
        'roe_annual': get_val(html, 59),   # 净资产收益率%(年报)
        'rev_yoy': get_val(html, 43),      # 营收增长率%
        'np_yoy': get_val(html, 44),       # 净利润增长率%
    }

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
    # 腾讯财务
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
    # 新浪财务: 毛利率
    gm = s.get('sina_fin', {}).get('gross_margin')
    if gm is not None:
        if gm >= 40: p += 2
        elif gm >= 20: p += 1
    return p

def excluded(s):
    pe = s.get('pe')
    if pe is None: return True
    if pe <= 0 or pe > 100: return True
    return False

def main():
    screen = json.load(open(SCREEN, encoding='utf-8'))
    n_ok = 0
    for i, s in enumerate(screen):
        code = s['code']
        html = fetch_fin(code)
        if html:
            s['sina_fin'] = parse_fin(code, html)
            n_ok += 1
        else:
            s['sina_fin'] = {}
        if (i + 1) % 50 == 0:
            print(f'  已拉 {i+1}/{len(screen)}, 成功{n_ok}')
        time.sleep(0.15)

    for s in screen:
        s['score'] = score(s)
        s['excluded'] = excluded(s)

    eligible = [s for s in screen if not s['excluded']]
    eligible.sort(key=lambda x: (-x['score'], -x.get('amt_yi', 0)))
    pool = [s for s in eligible if s['score'] >= 10]
    if len(pool) < 50: pool = eligible[:50]
    elif len(pool) > 100: pool = pool[:100]
    for s in pool:
        if s['score'] >= 15: s['priority'] = 'A'
        elif s['score'] >= 13: s['priority'] = 'B'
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
        'gross_margin': s['sina_fin'].get('gross_margin'),
        'debt_ratio': s['sina_fin'].get('debt_ratio'),
    } for s in pool]

    json.dump({s['code']: s.get('sina_fin', {}) for s in screen}, open(OUT_FIN, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(pool_out, open(OUT_POOL, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(screen, open(OUT_TABLE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    print(f'\n新浪财务拉到: {n_ok}/{len(screen)}只')
    print(f'观察池: {len(pool_out)}只')
    pri = {}
    for s in pool: pri[s['priority']] = pri.get(s['priority'], 0) + 1
    print(f'优先级: {pri}')
    print('\n=== 观察池TOP25 ===')
    for s in pool_out[:25]:
        print(f"[{s['priority']}] {s['name']}({s['code']}) 分{s['score']} PE{s['pe']} ROE{s['roe']}% "
              f"毛利率{s['gross_margin']}% 负债率{s['debt_ratio']}% 净利同比{s['np_yoy']}%")

if __name__ == '__main__':
    main()
