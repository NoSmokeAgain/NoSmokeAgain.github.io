#!/usr/bin/env python3
"""每日更新的工具頁標題帶年份，跨年自動換。由 update-chips.yml 每天執行；只有年份變了才會改檔。
固定年份的內容（米其林、美股手續費、跑點、週年慶）不在這裡，內容更新時才手動改年份。"""
import re, pathlib, datetime
ROOT = pathlib.Path(__file__).resolve().parent.parent
Y = str(datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).year)
RULES = {
    "etf-top10/index.html": [(r"(<title>今日 ETF Top 10｜)(?:20\d\d )?", r"\g<1>%s "), (r'(og:title" content="今日 ETF Top 10)(?: 20\d\d)?', r"\g<1> %s")],
    "chip-screener/index.html": [(r"(<title>籌碼選股)(?: 20\d\d)?", r"\g<1> %s"), (r'(og:title" content="籌碼選股)(?: 20\d\d)?', r"\g<1> %s")],
    "wave/index.html": [(r"(<title>波浪點位)(?: 20\d\d)?", r"\g<1> %s"), (r'(og:title" content="波浪點位)(?: 20\d\d)?', r"\g<1> %s")],
}
for f, rules in RULES.items():
    p = ROOT / f; s = t = p.read_text(encoding="utf-8")
    for a, b in rules:
        t = re.sub(a, b % Y, t)
    if t != s:
        p.write_text(t, encoding="utf-8"); print("year", Y, f)
