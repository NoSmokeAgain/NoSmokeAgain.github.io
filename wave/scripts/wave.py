"""
波浪點位：每日收盤後抓加權指數與觀察名單個股的日K，輸出 wave/data/wave.json。
點位計算（擺盪、斐波那契、觸發價、買區）在網頁端做，才能套上盤中即時價。
用法：python wave/scripts/wave.py          # 抓資料＋計算
      python wave/scripts/wave.py --calc   # 只用現有資料重算
"""
import json, math, os, re, sys, time
from datetime import date, datetime, timedelta, timezone

import requests

BASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DATA = os.path.join(BASE, "data")
PRICES = os.path.join(DATA, "prices")
TPE = timezone(timedelta(hours=8))
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) wave-levels"}
BACKFILL_MONTHS = 18
INDEX = "TAIEX"


# ----------------------------------------------------------------------
# 小工具
# ----------------------------------------------------------------------
def num(s):
    s = str(s).replace(",", "").replace("X", "").strip()
    try:
        v = float(s)
    except ValueError:
        return None
    return v if math.isfinite(v) else None


def jload(path, default=None):
    try:
        with open(path, encoding="utf-8") as fp:
            return json.load(fp)
    except FileNotFoundError:
        return default


def jsave(path, obj, pretty=False):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fp:
        if pretty:
            json.dump(obj, fp, ensure_ascii=False, indent=1)
        else:
            json.dump(obj, fp, ensure_ascii=False, separators=(",", ":"))


def get_json(url, params):
    for i in range(3):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=40)
            r.raise_for_status()
            return r.json()
        except Exception as e:  # 證交所偶爾擋太快的請求
            print("  retry", url, params, e)
            time.sleep(6 * (i + 1))
    return None


def roc_date(s):
    y, m, d = re.split(r"[/-]", s.strip())
    y = int(y)
    if y < 1911:
        y += 1911
    return f"{y:04d}-{int(m):02d}-{int(d):02d}"


def col(fields, *keys):
    for i, f in enumerate(fields):
        f = re.sub(r"\s", "", str(f))
        if all(k in f for k in keys):
            return i
    raise KeyError(f"找不到欄位 {keys}：{fields}")


def months_back(n):
    t = datetime.now(TPE).date().replace(day=1)
    out = []
    for _ in range(n):
        out.append(t)
        t = (t - timedelta(days=1)).replace(day=1)
    return out[::-1]


# ----------------------------------------------------------------------
# 抓資料（每月一個請求，已抓過的月份不重抓，只更新最近兩個月）
# ----------------------------------------------------------------------
def fetch_index_month(m):
    ymd = m.strftime("%Y%m01")
    j = get_json("https://www.twse.com.tw/rwd/zh/TAIEX/MI_5MINS_HIST", {"date": ymd, "response": "json"})
    if not j or j.get("stat") != "OK":
        return {}
    f = j["fields"]
    io_, ih, il, ic = col(f, "開盤"), col(f, "最高"), col(f, "最低"), col(f, "收盤")
    bars = {}
    for r in j["data"]:
        d = roc_date(r[0])
        bars[d] = [d, num(r[io_]), num(r[ih]), num(r[il]), num(r[ic]), 0]
    time.sleep(3)
    v = get_json("https://www.twse.com.tw/rwd/zh/afterTrading/FMTQIK", {"date": ymd, "response": "json"})
    if v and v.get("stat") == "OK":
        iv = col(v["fields"], "成交金額")
        for r in v["data"]:
            d = roc_date(r[0])
            if d in bars:
                bars[d][5] = round((num(r[iv]) or 0) / 1e8, 1)   # 億元
    return bars


def fetch_twse_month(code, m):
    j = get_json("https://www.twse.com.tw/rwd/zh/afterTrading/STOCK_DAY",
                 {"date": m.strftime("%Y%m01"), "stockNo": code, "response": "json"})
    if not j or j.get("stat") != "OK" or not j.get("data"):
        return {}, None
    f = j["fields"]
    iv, io_, ih, il, ic = col(f, "成交股數"), col(f, "開盤"), col(f, "最高"), col(f, "最低"), col(f, "收盤")
    name = None
    mt = re.search(r"\d+\s+(\S+)\s+各日", j.get("title", ""))
    if mt:
        name = mt.group(1)
    bars = {}
    for r in j["data"]:
        c = num(r[ic])
        if c is None:
            continue
        d = roc_date(r[0])
        bars[d] = [d, num(r[io_]) or c, num(r[ih]) or c, num(r[il]) or c, c, round((num(r[iv]) or 0) / 1000)]
    return bars, name


def fetch_tpex_month(code, m):
    j = get_json("https://www.tpex.org.tw/www/zh-tw/afterTrading/tradingStock",
                 {"code": code, "date": m.strftime("%Y/%m/01"), "response": "json"})
    try:
        t = j["tables"][0]
        f, rows = t["fields"], t["data"]
    except Exception:
        return {}, None
    if not rows:
        return {}, None
    iv, io_, ih, il, ic = col(f, "成交"), col(f, "開盤"), col(f, "最高"), col(f, "最低"), col(f, "收盤")
    bars = {}
    for r in rows:
        c = num(r[ic])
        if c is None:
            continue
        d = roc_date(r[0])
        bars[d] = [d, num(r[io_]) or c, num(r[ih]) or c, num(r[il]) or c, c, round(num(r[iv]) or 0)]
    return bars, (j.get("name") or None)


def update_series(code, name_hint=None):
    path = os.path.join(PRICES, f"{code}.json")
    old = jload(path, {"code": code, "name": name_hint, "market": None, "bars": [], "months": []})
    have = set(old.get("months", []))
    months = months_back(BACKFILL_MONTHS)
    recent = {m.strftime("%Y-%m") for m in months[-2:]}
    bars = {b[0]: b for b in old["bars"]}
    name, market = old.get("name") or name_hint, old.get("market")
    for m in months:
        key = m.strftime("%Y-%m")
        if key in have and key not in recent:
            continue
        if code == INDEX:
            got = fetch_index_month(m)
        else:
            got, nm = ({}, None)
            if market in (None, "twse"):
                got, nm = fetch_twse_month(code, m)
                if got:
                    market = "twse"
            if not got and market in (None, "tpex"):
                time.sleep(2)
                got, nm = fetch_tpex_month(code, m)
                if got:
                    market = "tpex"
            name = name or nm
        if got:
            bars.update(got)
            have.add(key)
        time.sleep(3)
    keep = {m.strftime("%Y-%m") for m in months}
    out = {"code": code, "name": name, "market": market,
           "bars": [bars[d] for d in sorted(bars) if d[:7] in keep],
           "months": sorted(k for k in have if k in keep)}
    jsave(path, out)
    print(f"{code} {name}: {len(out['bars'])} 根日K")
    return out


# ----------------------------------------------------------------------
def main():
    calc_only = "--calc" in sys.argv
    wl = jload(os.path.join(BASE, "watchlist.json"), {"stocks": []})
    codes = [s["code"] for s in wl["stocks"]]
    names = {s["code"]: s.get("name") for s in wl["stocks"]}
    series = {}
    for code in [INDEX] + codes:
        if calc_only:
            s = jload(os.path.join(PRICES, f"{code}.json"))
        else:
            try:
                s = update_series(code, names.get(code))
            except Exception as e:
                print("失敗", code, e)
                s = jload(os.path.join(PRICES, f"{code}.json"))
        if s:
            series[code] = s
    out = {"updated": None, "series": []}
    for code in [INDEX] + codes:
        if code in series and len(series[code]["bars"]) >= 60:
            s = series[code]
            out["series"].append({"code": code, "name": "加權指數" if code == INDEX else (s.get("name") or names.get(code)),
                                  "bars": s["bars"][-300:]})
    if out["series"]:
        out["updated"] = out["series"][0]["bars"][-1][0]
    jsave(os.path.join(DATA, "wave.json"), out)
    print("完成：", out["updated"], "檔數", len(out["series"]))


if __name__ == "__main__":
    main()
