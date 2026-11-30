# -*- coding: utf-8 -*-
"""全市场扫描 第3步: 拉候选池K线, 算箱体/周线趋势/突破/超跌, 输出技术面筛选。"""
import requests, json, os, time, math
import numpy as np

DATA_DIR = '/home/user/a-stock-monitor/data'
POOL = os.path.join(DATA_DIR, 'candidate_pool.json')
CACHE = os.path.join(DATA_DIR, 'kline_allmarket.pkl')
OUT = os.path.join(DATA_DIR, 'tech_screen.json')
HEADERS = {'User-Agent': 'Mozilla/5.0'}

def to_symbol(code):
    if code.startswith('6'): return 'sh' + code
    if code.startswith(('0','3')): return 'sz' + code
    return None

def fetch_kline(symbol, days=800):
    url = 'https://web.ifzq.gtimg.cn/appstock/app/fqkline/get'
    params = {'param': f'{symbol},day,,,{days},qfq'}
    for attempt in range(3):
        try:
            r = requests.get(url, params=params, headers=HEADERS, timeout=10)
            d = r.json()
            info = d.get('data', {}).get(symbol, {})
            kl = info.get('qfqday', []) or info.get('day', [])
            if kl:
                return kl
        except Exception:
            pass
        time.sleep(0.4 + attempt)
    return None

def parse_klines(lines):
    out = []
    for k in lines:
        try:
            out.append({'date': k[0], 'open': float(k[1]), 'close': float(k[2]),
                        'high': float(k[3]), 'low': float(k[4]), 'volume': float(k[5]) if len(k) > 5 else 0})
        except Exception:
            continue
    return out

def build_weekly(days):
    import datetime
    weeks = {}
    for d in days:
        dt = datetime.datetime.strptime(d['date'], '%Y-%m-%d')
        key = dt.isocalendar()[:2]
        if key not in weeks:
            weeks[key] = {'date': d['date'], 'close': d['close'], 'high': d['high'], 'low': d['low']}
        else:
            w = weeks[key]
            w['date'] = d['date']; w['close'] = d['close']
            w['high'] = max(w['high'], d['high']); w['low'] = min(w['low'], d['low'])
    return [weeks[k] for k in sorted(weeks)]

def analyze(days):
    """返回技术面状态"""
    n = len(days)
    if n < 60: return None
    closes = [d['close'] for d in days]
    highs = [d['high'] for d in days]
    lows = [d['low'] for d in days]
    cur = closes[-1]
    # 20日箱体
    box_top = max(highs[-20:]); box_bot = min(lows[-20:])
    pos = (cur - box_bot) / (box_top - box_bot) if box_top > box_bot else 0.5
    if pos > 0.8: box_state = '箱顶附近'
    elif pos < 0.2: box_state = '箱底附近'
    else: box_state = '中轨'
    # 突破/跌破
    breakout = cur > box_top
    breakdown = cur < box_bot
    # 周线趋势
    weeks = build_weekly(days)
    wcloses = [w['close'] for w in weeks]
    if len(wcloses) >= 20:
        wma20 = np.mean(wcloses[-20:])
        weekly_state = '多头' if cur > wma20 else '空头'
        weekly_ma20 = round(wma20, 2)
    else:
        weekly_state = '数据不足'; weekly_ma20 = None
    # 跌破20周低(超跌)
    if len(weeks) >= 20:
        w20_low = min(w['low'] for w in weeks[-20:])
        weekly_oversold = cur < w20_low
    else:
        weekly_oversold = False
    return {
        'close': round(cur, 2),
        'box_top': round(box_top, 2), 'box_bot': round(box_bot, 2),
        'box_state': box_state, 'breakout': breakout, 'breakdown': breakdown,
        'weekly_state': weekly_state, 'weekly_ma20': weekly_ma20,
        'weekly_oversold': weekly_oversold,
    }

def main():
    with open(POOL, encoding='utf-8') as f:
        pool_all = json.load(f)
    # 只取A层(活跃大盘), 对应文章的"400只池"
    pool = [s for s in pool_all if s.get('tier') == 'A(活跃大盘)']
    print(f'候选池(A层活跃大盘): {len(pool)}只')

    # 加载已有缓存
    cache = {}
    if os.path.exists(CACHE):
        import pickle
        with open(CACHE, 'rb') as f:
            cache = pickle.load(f)
    print(f'已有K线缓存: {len(cache)}只')

    results = []
    fail = 0
    for i, s in enumerate(pool):
        code = s['code']
        if code in cache:
            days = cache[code]
        else:
            symbol = to_symbol(code)
            if symbol is None:
                fail += 1; continue
            lines = fetch_kline(symbol)
            if lines is None:
                fail += 1; continue
            days = parse_klines(lines)
            cache[code] = days
            time.sleep(0.12)
        r = analyze(days)
        if r:
            results.append({**s, 'tech': r})
        if (i+1) % 100 == 0:
            print(f'  已处理 {i+1}/{len(pool)}')
    print(f'完成: 成功{len(results)} 失败{fail}')

    # 保存缓存
    import pickle
    with open(CACHE, 'wb') as f:
        pickle.dump(cache, f)
    print(f'K线缓存已保存: {len(cache)}只')

    # 技术面筛选统计
    box_top_n = sum(1 for r in results if r['tech']['breakout'])
    box_bot_n = sum(1 for r in results if r['tech']['breakdown'])
    oversold_n = sum(1 for r in results if r['tech']['weekly_oversold'])
    bull_n = sum(1 for r in results if r['tech']['weekly_state'] == '多头')
    print(f'\n技术面统计:')
    print(f'  突破20日箱顶: {box_top_n}只')
    print(f'  跌破20日箱底: {box_bot_n}只')
    print(f'  周线多头: {bull_n}只')
    print(f'  周线超跌(跌破20周低): {oversold_n}只')

    # 保存
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(results, f, ensure_ascii=False, indent=1)
    print(f'技术面结果已保存: {OUT}')

    # 输出信号最明确的
    print('\n=== 信号样本(突破箱顶/周线多头) ===')
    sig = [r for r in results if r['tech']['breakout'] or (r['tech']['weekly_state']=='多头' and r['tech']['box_state']=='箱顶附近')]
    sig.sort(key=lambda x: -x['amt_yi'])
    for r in sig[:15]:
        t = r['tech']
        print(f"  {r['name']}({r['code']}) 价{t['close']} 周线{t['weekly_state']} 箱体{t['box_state']} 成交额{r['amt_yi']}亿")

if __name__ == '__main__':
    main()
