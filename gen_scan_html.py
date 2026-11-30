# -*- coding: utf-8 -*-
"""生成全市场扫描漏斗 HTML 报告页(含财务维度+毛利率+负债率)"""
import json, os

BASE = '/home/user/a-stock-monitor'
POOL = json.load(open(os.path.join(BASE, 'data/watch_pool.json'), encoding='utf-8'))
OUT = os.path.join(BASE, 'templates/market_scan.html')

def fmt(v, suf=''):
    if v is None: return '-'
    return f'{v:.1f}{suf}'

rows = []
for s in POOL:
    pri = s['priority']
    color = {'A': '#e74c3c', 'B': '#f39c12', 'C': '#7f8c8d'}[pri]
    pe = s.get('pe') or '-'
    roe = s.get('roe')
    gm = s.get('gross_margin')
    dr = s.get('debt_ratio')
    np_yoy = s.get('np_yoy')
    div = s.get('div_yield')
    chg = s.get('chg20') or 0
    chg_color = '#c0392b' if chg > 0 else '#27ae60'
    np_color = '#c0392b' if (np_yoy or 0) > 0 else '#27ae60'
    roe_txt = fmt(roe) if roe is not None else '-'
    gm_txt = fmt(gm) if gm is not None else '-'
    dr_txt = fmt(dr) if dr is not None else '-'
    np_txt = fmt(np_yoy) if np_yoy is not None else '-'
    div_txt = fmt(div) if div is not None else '-'
    rows.append(f"""<tr>
<td><b style="color:{color}">{pri}</b></td>
<td>{s['name']}</td>
<td>{s['code']}</td>
<td style="text-align:right">{s['score']}</td>
<td style="text-align:right">{s['close']}</td>
<td style="text-align:right">{pe}</td>
<td style="text-align:right">{roe_txt}</td>
<td style="text-align:right">{gm_txt}</td>
<td style="text-align:right">{dr_txt}</td>
<td style="text-align:right;color:{np_color}">{np_txt}</td>
<td style="text-align:right">{div_txt}</td>
<td style="text-align:right">{s['amt_yi']:.0f}亿</td>
<td>{s['weekly_state']}</td>
<td>{s['box_state']}</td>
<td style="text-align:right;color:{chg_color}">{chg:+.1f}%</td>
</tr>""")

html = f"""<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>全市场扫描漏斗 - 观察池</title>
<style>
body{{font-family:-apple-system,'PingFang SC','Microsoft YaHei',sans-serif;margin:20px;background:#f5f6f8;color:#222}}
h1{{font-size:22px;margin-bottom:4px}}
.sub{{color:#888;font-size:13px;margin-bottom:16px}}
.funnel{{display:flex;flex-wrap:wrap;gap:12px;margin-bottom:20px}}
.step{{background:#fff;border-radius:10px;padding:14px 18px;flex:1;min-width:130px;box-shadow:0 1px 3px rgba(0,0,0,.08)}}
.step .n{{font-size:26px;font-weight:700;color:#2c3e50}}
.step .t{{font-size:12px;color:#888;margin-top:2px}}
table{{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,.08);font-size:13px}}
th,td{{padding:9px 10px;border-bottom:1px solid #eee;text-align:left;white-space:nowrap}}
th{{background:#2c3e50;color:#fff;font-weight:600;position:sticky;top:0}}
tr:hover td{{background:#f0f7ff}}
.note{{margin-top:16px;background:#fff8e6;border-left:4px solid #f39c12;padding:12px 14px;font-size:13px;color:#7a5c00;border-radius:6px}}
.legend{{margin:10px 0 16px;font-size:13px}}
.legend b{{margin-right:16px}}
</style>
</head>
<body>
<h1>全市场扫描漏斗 · 观察池</h1>
<div class="sub">数据日期 2026-11-27 收盘 · 财务=腾讯行情+新浪财经(2025年报) · 更新于 2026-11-30</div>

<div class="funnel">
<div class="step"><div class="n">5565</div><div class="t">全A股</div></div>
<div class="step"><div class="n">5098</div><div class="t">剔除ST/退市</div></div>
<div class="step"><div class="n">4084</div><div class="t">成交额≥0.5亿</div></div>
<div class="step"><div class="n">375</div><div class="t">A层(≥10亿&≥100亿)</div></div>
<div class="step"><div class="n">271</div><div class="t">合格池(剔亏损/PE>100)</div></div>
<div class="step"><div class="n">100</div><div class="t">观察池(A7/B23/C70)</div></div>
</div>

<div class="legend">
<b style="color:#e74c3c">A级(15-17分)</b>
<b style="color:#f39c12">B级(13-14分)</b>
<b style="color:#7f8c8d">C级(10-12分)</b>
打分=周线3+箱体2+估值2+动量1+流动性2+ROE3+净利增速2+营收增速1+股息2+毛利率2
</div>

<table>
<thead><tr>
<th>级</th><th>名称</th><th>代码</th><th>分</th><th>价</th><th>PE</th><th>ROE</th><th>毛利率</th><th>负债率</th><th>净利同比</th><th>股息</th><th>成交额</th><th>周线</th><th>箱体</th><th>20日</th>
</tr></thead>
<tbody>
{''.join(rows)}
</tbody>
</table>

<div class="note">
<b>口径说明</b>：本表是<u>观察池（候选名单），不是买入信号</u>。筛选=技术面(周线趋势+箱体+动量)+估值(PE)+盈利质量(ROE)+商业模式(毛利率)+成长(净利/营收同比)+回报(股息)+流动性，全部可复算。
财务来源：ROE/ROA/股息/增速=腾讯行情；毛利率/负债率=新浪财经2025年报。银行等金融股毛利率为空属正常(无此概念)。
缺口：行业分类尚未接入。
</div>
</body>
</html>"""

open(OUT, 'w', encoding='utf-8').write(html)
print(f'已生成: {OUT} ({len(rows)}行)')
