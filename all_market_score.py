# -*- coding: utf-8 -*-
"""
全市场扫描第二层：A层375只深度打分 → 观察池50-100只。
打分维度(可复算):
  趋势分  weekly_state 多头=3 数据不足=2 空头=1
  箱体分  box_state 箱顶附近=2 中轨=1 箱底附近=0
  估值分  5<=pe<=40=2; 0<pe<5或40<pe<=60=1; pe<=0或>60或缺失=0
  动量分  近20日涨幅>0=1; <=0=0
  流动性  成交额>=50亿=2; 10-50亿=1
总分0-10, 取>=6为观察池; 若不足50只则按分补足到50, 超100只取前100。
"""
import json, pickle, os

BASE = '/home/user/a-stock-monitor'
SCREEN = os.path.join(BASE, 'data/tech_screen.json')
PKL = os.path.join(BASE, 'data/kline_allmarket.pkl')
OUT_POOL = os.path.join(BASE, 'data/watch_pool.json')
OUT_TABLE = os.path.join(BASE, 'data/score_table.json')

def score(s):
    t = s.get('tech', {})
    p = 0
    trend = t.get('weekly_state')
    if trend == '多头': p += 3
    elif trend == '数据不足': p += 2
    else: p += 1  # 空头
    box = t.get('box_state')
    if box == '箱顶附近': p += 2
    elif box == '中轨': p += 1
    else: p += 0  # 箱底附近
    pe = s.get('pe')
    if pe is None:
        p += 0
    elif 5 <= pe <= 40: p += 2
    elif 0 < pe < 5 or 40 < pe <= 60: p += 1
    else: p += 0
    mom = t.get('chg20', 0)
    if mom > 0: p += 1
    amt = s.get('amt_yi', 0)
    if amt >= 50: p += 2
    else: p += 1
    return p

def excluded(s):
    """硬排除: 亏损 / 估值离谱 / 无PE。先排除后证明。"""
    pe = s.get('pe')
    if pe is None:
        return True
    if pe <= 0 or pe > 100:
        return True
    return False

def main():
    screen = json.load(open(SCREEN, encoding='utf-8'))
    klines = {}
    if os.path.exists(PKL):
        with open(PKL, 'rb') as f:
            klines = pickle.load(f)

    # 补近20日动量
    for s in screen:
        code = s['code']
        kl = klines.get(code, [])
        if len(kl) >= 21:
            closes = [x['close'] for x in kl]
            s['tech']['chg20'] = round((closes[-1] / closes[-21] - 1) * 100, 2)
        else:
            s['tech']['chg20'] = 0.0

    for s in screen:
        s['score'] = score(s)
        s['excluded'] = excluded(s)

    eligible = [s for s in screen if not s['excluded']]
    eligible.sort(key=lambda x: (-x['score'], -x.get('amt_yi', 0)))

    pool = [s for s in eligible if s['score'] >= 6]
    if len(pool) < 50:
        pool = eligible[:50]
    elif len(pool) > 100:
        pool = pool[:100]

    # 优先级: 9-10=A, 7-8=B, 6=C
    for s in pool:
        if s['score'] >= 9: s['priority'] = 'A'
        elif s['score'] >= 7: s['priority'] = 'B'
        else: s['priority'] = 'C'

    # 输出观察池(精简字段)
    pool_out = [{
        'code': s['code'], 'name': s['name'], 'score': s['score'],
        'priority': s['priority'],
        'close': s['tech'].get('close'), 'pe': s.get('pe'), 'pb': s.get('pb'),
        'amt_yi': s.get('amt_yi'), 'mcap_yi': s.get('mcap_yi'),
        'weekly_state': s['tech'].get('weekly_state'),
        'box_state': s['tech'].get('box_state'),
        'chg20': s['tech'].get('chg20'),
    } for s in pool]

    json.dump(pool_out, open(OUT_POOL, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(screen, open(OUT_TABLE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    n_excluded = sum(1 for s in screen if s['excluded'])
    n_eligible = len(eligible)
    print(f'观察池: {len(pool_out)}只 (A/B/C分层)')
    print(f'排除(亏损/无PE/PE>100): {n_excluded}只; 合格池: {n_eligible}只')
    print(f'评分>=6的: {sum(1 for s in eligible if s["score"]>=6)}只')
    pri = {}
    for s in pool: pri[s['priority']] = pri.get(s['priority'], 0) + 1
    print(f'优先级分布: {pri}')
    print('\n=== 观察池TOP30 ===')
    for s in pool_out[:30]:
        print(f"[{s['priority']}] {s['name']}({s['code']}) 分{s['score']} 价{s['close']} PE{s['pe']} "
              f"周线{s['weekly_state']} 箱体{s['box_state']} 20日{s['chg20']}%")

if __name__ == '__main__':
    main()
