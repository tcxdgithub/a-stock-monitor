# -*- coding: utf-8 -*-
"""
大盘情绪闸门: 涨跌家数 + 平均股价填坑。
数据源: 腾讯行情批量接口(qt.gtimg.cn), 全市场约5100只。
输出: data/market_sentiment.json
用法: 交易决策前先过情绪闸门, 情绪过热/填坑完成时提示拐点。
"""
import json, os, re, time, urllib.request
from datetime import datetime

BASE = '/home/user/a-stock-monitor'
BASIC = os.path.join(BASE, 'data/all_stock_basic.json')
OUT = os.path.join(BASE, 'data/market_sentiment.json')
HIST = os.path.join(BASE, 'data/market_sentiment_history.json')

UA = {'User-Agent': 'Mozilla/5.0'}

def to_symbol(code):
    if code.startswith('6'): return 'sh' + code
    if code.startswith(('0', '3')): return 'sz' + code
    if code.startswith(('4', '8')): return 'bj' + code
    return None

def fetch_batch(symbols):
    url = 'http://qt.gtimg.cn/q=' + ','.join(symbols)
    req = urllib.request.Request(url, headers=UA)
    raw = urllib.request.urlopen(req, timeout=15).read()
    return raw.decode('gbk', errors='replace')

def main():
    basic = json.load(open(BASIC, encoding='utf-8'))
    codes = [s['code'] for s in basic]
    syms = []
    for c in codes:
        s = to_symbol(c)
        if s:
            syms.append(s)

    up = down = flat = 0
    prices = []
    n_ok = 0
    B = 50
    for i in range(0, len(syms), B):
        batch = syms[i:i+B]
        for attempt in range(3):
            try:
                raw = fetch_batch(batch)
                for line in raw.strip().split('\n'):
                    m = re.search(r'v_(\w+)="([^"]*)"', line)
                    if not m:
                        continue
                    p = m.group(2).split('~')
                    if len(p) < 33:
                        continue
                    try:
                        price = float(p[3])
                        chg = float(p[32])
                    except Exception:
                        continue
                    if price <= 0:
                        continue
                    prices.append(price)
                    n_ok += 1
                    if chg > 0: up += 1
                    elif chg < 0: down += 1
                    else: flat += 1
                break
            except Exception:
                time.sleep(0.5 + attempt)
        time.sleep(0.12)

    avg_price = round(sum(prices) / len(prices), 3) if prices else None
    median = round(sorted(prices)[len(prices)//2], 3) if prices else None
    ratio = round(up / down, 2) if down > 0 else None

    today = datetime.now().strftime('%Y-%m-%d')
    result = {
        'date': today,
        'up': up, 'down': down, 'flat': flat,
        'up_down_ratio': ratio,
        'avg_price': avg_price,
        'median_price': median,
        'total': n_ok,
    }

    # 涨跌家数拐点判断: 下跌家数 > 上涨家数 = 情绪见顶/转弱
    if down > up:
        result['signal'] = '情绪转弱'
        result['note'] = '下跌家数多于上涨家数, 短期情绪拐点可能临近, 谨慎'
    elif up > down * 3:
        result['signal'] = '情绪过热'
        result['note'] = '普涨(涨家数是跌家数3倍以上), 情绪亢奋, 注意追高风险'
    else:
        result['signal'] = '正常'
        result['note'] = '涨跌家数正常, 情绪平稳'

    json.dump(result, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    # 累积历史, 用于"平均股价填坑"判断
    hist = []
    if os.path.exists(HIST):
        hist = json.load(open(HIST, encoding='utf-8'))
    hist.append(result)
    hist = hist[-120:]  # 保留120天
    json.dump(hist, open(HIST, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    # 平均股价填坑: 近20日低点反弹幅度
    if len(hist) >= 5 and avg_price:
        lows = [h['avg_price'] for h in hist if h.get('avg_price')]
        low = min(lows)
        rebound = (avg_price / low - 1) * 100 if low else 0
        result['avg_price_low_20d'] = low
        result['avg_price_rebound_pct'] = round(rebound, 2)
        if rebound >= 5:
            result['fill_pit'] = '已填坑'
            result['note'] += '; 平均股价已从低点反弹%.1f%%, 短期坑填完, 拐点临近' % rebound
        else:
            result['fill_pit'] = '填坑中'
        json.dump(result, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    print(f'日期 {today} | 涨{up} 跌{down} 平{flat} | 涨跌比{ratio}')
    print(f'平均股价 {avg_price} | 中位数 {median}')
    print(f'信号: {result["signal"]} | {result["note"]}')

if __name__ == '__main__':
    main()
