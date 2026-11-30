#!/bin/bash
# 全市场扫描 + 吸筹识别 + 情绪闸门 一键刷新
# 用法: bash refresh_all.sh   (建议工作日15:10之后跑, 收盘数据已定)
set -e
cd "$(dirname "$0")"

echo "========== 1/3 大盘情绪闸门(全市场涨跌家数) =========="
python3 market_sentiment.py

echo ""
echo "========== 2/3 吸筹识别(主力净流入+涨幅小+位置低) =========="
python3 accumulate_scan.py

echo ""
echo "========== 3/3 观察池HTML =========="
python3 gen_scan_html.py

echo ""
echo "全部完成。"
echo "  情绪: data/market_sentiment.json"
echo "  吸筹: data/accumulate_candidates.json"
echo "  观察池: templates/market_scan.html"
