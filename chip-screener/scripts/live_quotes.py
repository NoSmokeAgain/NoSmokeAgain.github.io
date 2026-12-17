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
    main()
