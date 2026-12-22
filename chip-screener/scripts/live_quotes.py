"""
盤中即時股價（模擬持股顯示用）：抓證交所 MIS 即時報價，寫到 data/sim/live.json。
由 .github/workflows/live-quotes.yml 在盤中每 10 分鐘跑一次。策略判斷不用這份資料。
"""
import json, os, time
from datetime import datetime, timedelta, timezone

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
SIM = os.path.join(HERE, "..", "data", "sim")
TPE = timezone(timedelta(hours=8))
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) chip-screener"}


def num(s):
    try:
        v = float(str(s).replace(",", "").split("_")[0])
        return v if v > 0 else None
    except Exception:
        return None


def mis(codes):
    s = requests.Session(); s.headers.update(UA)
    s.get("https://mis.twse.com.tw/stock/index.jsp", timeout=6)
    ch = "|".join(f"{m}_{c}.tw" for c, m in codes.items())
    r = s.get("https://mis.twse.com.tw/stock/api/getStockInfo.jsp",
              params={"ex_ch": ch, "json": 1, "delay": 0, "_": int(time.time() * 1000)},
              headers={"Referer": "https://mis.twse.com.tw/stock/index.jsp"}, timeout=8)
    out = {}
    for x in r.json().get("msgArray", []):
        last = num(x.get("z")) or num(x.get("b")) or num(x.get("a")) or num(x.get("pz"))
        d = x.get("d") or ""
        out[x.get("c")] = {"last": last, "prev": num(x.get("y")), "open": num(x.get("o")), "high": num(x.get("h")),
                           "low": num(x.get("l")), "time": x.get("t"), "date": f"{d[:4]}-{d[4:6]}-{d[6:]}" if d else None}
    return out


def yahoo(c, m):
    sym = f"{c}.{'TWO' if m == 'otc' else 'TW'}"
    r = requests.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}",
                     params={"interval": "1d", "range": "1d"}, headers=UA, timeout=8)
    meta = r.json()["chart"]["result"][0]["meta"]
    t = datetime.fromtimestamp(meta["regularMarketTime"], TPE)
    return {"last": meta.get("regularMarketPrice"), "prev": meta.get("chartPreviousClose") or meta.get("previousClose"),
            "high": meta.get("regularMarketDayHigh"), "low": meta.get("regularMarketDayLow"),
            "time": t.strftime("%H:%M:%S"), "date": t.strftime("%Y-%m-%d"), "src": "yahoo"}


def spark(syms):
    """Yahoo spark：一次最多 20 檔，回傳 {sym: [(YYYYMMDD, close), ...], ...}, {sym: (last, HH:MM)}"""
    r = requests.get("https://query1.finance.yahoo.com/v7/finance/spark",
                     params={"symbols": ",".join(syms), "range": "1mo", "interval": "1d"}, headers=UA, timeout=15)
    hist, now = {}, {}
    for it in r.json().get("spark", {}).get("result", []) or []:
        for resp in it.get("response", []) or []:
            sym = it.get("symbol") or resp.get("meta", {}).get("symbol")
            ts = resp.get("timestamp") or []
            cl = ((resp.get("indicators") or {}).get("quote") or [{}])[0].get("close") or []
            hist[sym] = [(datetime.fromtimestamp(t, TPE).strftime("%Y%m%d"), c) for t, c in zip(ts, cl) if c]
            m = resp.get("meta", {})
            if m.get("regularMarketPrice"):
                now[sym] = (m["regularMarketPrice"], datetime.fromtimestamp(m.get("regularMarketTime", 0), TPE).strftime("%m/%d %H:%M"))
    return hist, now


def week_prices():
    """選股名單的「本週一收盤 → 現價」，寫到 data/week_px.json（網頁表格用）。"""
    c = json.load(open(os.path.join(HERE, "..", "data", "chips.json"), encoding="utf-8"))
    basis = c["dates"][-1]
    codes = {s["c"]: ("TWO" if s["m"] == "上櫃" else "TW") for s in c["stocks"]
             if s.get("st_c12") or s.get("st_c1") or s.get("st_c2")}
    syms = {f"{k}.{v}": k for k, v in codes.items()}
    keys = list(syms)
    mon, now, mon_d, at = {}, {}, None, None
    for i in range(0, len(keys), 20):
        try:
            hist, nw = spark(keys[i:i + 20])
        except Exception as e:
            print("spark 失敗", type(e).__name__); continue
        for sym, rows in hist.items():
            code = syms.get(sym)
            after = [x for x in rows if x[0] > basis]
            if code and after:
                mon[code] = round(after[0][1], 2)
                mon_d = mon_d or after[0][0]
        for sym, (px, t) in nw.items():
            if syms.get(sym):
                now[syms[sym]] = round(px, 2); at = max(at or t, t)
        time.sleep(0.3)
    out = {"basis": basis, "mon_date": mon_d, "at": at, "mon": mon, "now": now}
    json.dump(out, open(os.path.join(HERE, "..", "data", "week_px.json"), "w", encoding="utf-8"), separators=(",", ":"))
    print("本週漲跌", len(mon), "/", len(now), "/", len(codes))


def main():
    codes = {}
    for f in ("e.json", "big.json", "margin.json"):
        try:
            for p in json.load(open(os.path.join(SIM, f), encoding="utf-8")).get("positions", []):
                codes[p["c"]] = "otc" if p.get("m") == "上櫃" else "tse"
        except Exception:
            pass
    if not codes:
        print("沒有持股"); return
    out = {}
    try:
        out = mis(codes)
    except Exception as e:
        print("MIS 失敗：", type(e).__name__)
    for c, m in codes.items():
        if c in out and out[c].get("last"):
            continue
        try:
            out[c] = yahoo(c, m)
        except Exception as e:
            print("Yahoo 失敗", c, type(e).__name__)
    if not out:
        raise SystemExit("沒有報價")
    json.dump({"at": datetime.now(TPE).strftime("%Y-%m-%d %H:%M"), "quotes": out},
              open(os.path.join(SIM, "live.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print("即時報價", len(out), "檔")


if __name__ == "__main__":
    try:
        main()
    except SystemExit as e:
        print(e)
    week_prices()
