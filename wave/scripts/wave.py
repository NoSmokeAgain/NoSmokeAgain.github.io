"""
波浪點位：用擺盪高低點＋斐波那契，算大盤與個股的觸發價、買區、失效價、目標價。

方法取自 @fanny55520 的做法，只保留能機械化的部分：
- 兩個級數的擺盪（母級、子級），門檻依波動度自動調整
- 回撤 0.382 / 0.5 / 0.618 / 0.786，等幅 1.0 / 1.618
- 多方觸發＝子級最近高點，空方觸發＝子級最近低點（收盤確認）
- 有效重疊 0.7：反彈超過前段跌幅 0.7，下跌推動視為被化解
- 回檔量縮＝健康回檔
- 不同級數價位相距 0.6% 內視為共振區
波浪名稱（第幾浪）不自動判定。

輸出 wave/data/wave.json 給網頁讀。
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
# 擺盪與點位
# ----------------------------------------------------------------------
def atr_pct(bars, n=20):
    tr = []
    for i in range(1, len(bars)):
        h, l, pc = bars[i][2], bars[i][3], bars[i - 1][4]
        tr.append(max(h - l, abs(h - pc), abs(l - pc)) / pc)
    tr = tr[-n:]
    return sum(tr) / len(tr) if tr else 0.02


def zigzag(bars, pct):
    """回傳已確認的擺盪點 [(i, price, 'H'|'L')] 與目前尚未確認的極值。"""
    H = [b[2] for b in bars]
    L = [b[3] for b in bars]
    n = len(bars)
    piv, up, hi, lo = [], None, 0, 0
    for i in range(1, n):
        if up is None:
            if H[i] > H[hi]:
                hi = i
            if L[i] < L[lo]:
                lo = i
            if H[hi] >= L[lo] * (1 + pct) and lo < hi:
                piv.append((lo, L[lo], "L")); up = True
            elif L[lo] <= H[hi] * (1 - pct) and hi < lo:
                piv.append((hi, H[hi], "H")); up = False
        elif up:
            if H[i] >= H[hi]:
                hi = i
            elif L[i] <= H[hi] * (1 - pct):
                piv.append((hi, H[hi], "H")); up = False; lo = i
        else:
            if L[i] <= L[lo]:
                lo = i
            elif H[i] >= L[lo] * (1 + pct):
                piv.append((lo, L[lo], "L")); up = True; hi = i
    cur = None
    if up is True:
        cur = (hi, H[hi], "H")
    elif up is False:
        cur = (lo, L[lo], "L")
    return piv, cur


def trend_of(piv):
    hs = [p[1] for p in piv if p[2] == "H"][-2:]
    ls = [p[1] for p in piv if p[2] == "L"][-2:]
    if len(hs) < 2 or len(ls) < 2:
        return "不明"
    if hs[1] > hs[0] and ls[1] > ls[0]:
        return "多頭"
    if hs[1] < hs[0] and ls[1] < ls[0]:
        return "空頭"
    return "震盪"


def avg_vol(bars, a, b):
    seg = [x[5] for x in bars[a:b + 1] if x[5]]
    return sum(seg) / len(seg) if seg else 0


def degree(bars, pct, label):
    piv, cur = zigzag(bars, pct)
    close = bars[-1][4]
    last = len(bars) - 1
    d = {"label": label, "pct": round(pct * 100, 1), "trend": trend_of(piv),
         "pivots": [[bars[i][0], round(p, 2), t] for i, p, t in piv[-8:]],
         "levels": []}
    if cur:
        d["extreme"] = [bars[cur[0]][0], round(cur[1], 2), cur[2]]
    if len(piv) < 3:
        return d
    p1 = piv[-1]                       # 最後確認的擺盪點＝目前這一段的起點
    p0 = piv[-2]                       # 上一段的起點
    leg_dir = "down" if p1[2] == "H" else "up"
    d["leg"] = {"dir": leg_dir, "from": [bars[p1[0]][0], round(p1[1], 2)],
                "bars": last - p1[0]}
    prev_len = abs(p1[1] - p0[1])
    # 量能：目前這段 vs 上一段
    v_now, v_prev = avg_vol(bars, p1[0] + 1, last), avg_vol(bars, p0[0] + 1, p1[0])
    d["vol_ratio"] = round(v_now / v_prev, 2) if v_prev else None
    L = d["levels"]
    for r in (0.382, 0.5, 0.618, 0.786):
        if leg_dir == "down":   # 回檔：上一段漲幅的回撤
            L.append({"p": p1[1] - r * prev_len, "k": f"{label}回撤 {r}"})
        else:                   # 反彈：上一段跌幅的回補
            L.append({"p": p1[1] + r * prev_len, "k": f"{label}反彈 {r}"})
    if len(piv) >= 3:
        a_len = abs(piv[-2][1] - piv[-3][1])   # 與目前同方向的前一段
        for r in (1.0, 1.618):
            p = p1[1] - r * a_len if leg_dir == "down" else p1[1] + r * a_len
            if p > 0:
                L.append({"p": p, "k": f"{label}等幅 {r}"})
    # 觸發價：最近一個在現價之上的高點、之下的低點
    cand = piv + ([cur] if cur else [])
    highs = [x for x in cand if x[2] == "H" and x[1] > close]
    lows = [x for x in cand if x[2] == "L" and x[1] < close]
    if highs:
        h = highs[-1]
        d["bull"] = {"p": round(h[1], 2), "date": bars[h[0]][0]}
        L.append({"p": h[1], "k": f"{label}前高"})
    if lows:
        lw = lows[-1]
        d["bear"] = {"p": round(lw[1], 2), "date": bars[lw[0]][0]}
        L.append({"p": lw[1], "k": f"{label}前低"})
    # 有效重疊 0.7：下跌段的反彈超過 0.7 → 下跌推動被化解
    if leg_dir == "up" and p0[2] == "H":
        d["overlap07"] = round(p1[1] + 0.7 * prev_len, 2)
    elif leg_dir == "down" and p0[2] == "L":
        d["overlap07"] = round(p1[1] - 0.7 * prev_len, 2)
    for x in L:
        x["p"] = round(x["p"], 2)
    return d


def confluence(levels, close, tol=0.006):
    pts = sorted(levels, key=lambda x: x["p"])
    groups, cur = [], []
    for x in pts:
        if cur and (x["p"] - cur[0]["p"]) / close > tol:
            groups.append(cur); cur = []
        cur.append(x)
    if cur:
        groups.append(cur)
    out = []
    for g in groups:
        degs = {x["k"][:2] for x in g}
        if len(g) >= 2 and len(degs) >= 2:
            out.append({"lo": g[0]["p"], "hi": g[-1]["p"], "items": [x["k"] for x in g]})
    return out


def analyze(series):
    bars = series["bars"]
    if len(bars) < 60:
        return None
    a = atr_pct(bars)
    child = min(max(2 * a, 0.03), 0.12)
    mother = min(child * 2.2, 0.3)
    sub, big = degree(bars, child, "子級"), degree(bars, mother, "母級")
    close = bars[-1][4]
    allv = sub["levels"] + big["levels"]
    res = {"code": series["code"], "name": series.get("name"), "date": bars[-1][0],
           "close": close, "chg": round((close / bars[-2][4] - 1) * 100, 2),
           "atr": round(a * 100, 2), "sub": sub, "big": big,
           "zones": confluence(allv, close),
           "chart": [[b[0], b[1], b[2], b[3], b[4]] for b in bars[-160:]]}
    return res


# ----------------------------------------------------------------------
# 判讀
# ----------------------------------------------------------------------
def fmt(p):
    return f"{p:,.2f}".rstrip("0").rstrip(".")


def market_view(r):
    sub, big, c = r["sub"], r["big"], r["close"]
    bull, bear = sub.get("bull"), sub.get("bear")
    score = {"多頭": 1, "空頭": -1}.get(big["trend"], 0) + {"多頭": 1, "空頭": -1}.get(sub["trend"], 0)
    ov = sub.get("overlap07")
    if sub.get("leg", {}).get("dir") == "up" and ov and c > ov:
        score += 1          # 下跌推動被化解
    if sub.get("leg", {}).get("dir") == "down" and ov and c < ov:
        score -= 1
    bias = "偏多" if score >= 2 else "偏空" if score <= -2 else "震盪"
    lines = []
    if bull:
        lines.append(f"收盤站上 {fmt(bull['p'])}（子級前高 {bull['date'][5:]}）→ 短線轉強")
    if bear:
        lines.append(f"收盤跌破 {fmt(bear['p'])}（子級前低 {bear['date'][5:]}）→ 短線轉弱")
    if ov:
        word = "化解下跌推動" if sub["leg"]["dir"] == "up" else "破壞上漲推動"
        lines.append(f"有效重疊 0.7 位置 {fmt(ov)}：越過代表{word}")
    vr = sub.get("vol_ratio")
    if vr:
        lines.append(f"這段量能是上一段的 {vr:.2f} 倍" + ("（量縮）" if vr < 0.8 else "（量增）" if vr > 1.2 else ""))
    r["view"] = {"bias": bias, "score": score, "lines": lines}
    return r


def stock_view(r):
    sub, big, c = r["sub"], r["big"], r["close"]
    piv = sub["pivots"]
    v = {"state": "資料不足", "rank": 9}
    r["view"] = v
    if len(piv) < 2 or "leg" not in sub:
        return r
    p1 = piv[-1]; p0 = piv[-2]
    vr = sub.get("vol_ratio")
    big_bear = big["trend"] == "空頭"
    if p1[2] == "H":                        # 目前在回檔：上一段 p0(L) → p1(H)
        L0, H1 = p0[1], p1[1]
        rng = H1 - L0
        z_hi, z_lo = H1 - 0.382 * rng, H1 - 0.618 * rng
        v.update(zone=[round(z_lo, 2), round(z_hi, 2)], stop=L0,
                 t1=H1, t2=round((z_lo + z_hi) / 2 + rng, 2))
        if c < L0:
            v.update(state="結構失效", note="跌破起漲點", rank=8)
        elif c > z_hi:
            v.update(state="等回檔", note=f"回到 {fmt(z_hi)} 以下才進買區", rank=3)
        elif c >= z_lo:
            ok = vr is not None and vr < 0.8
            v.update(state="進入買區" + ("＋量縮" if ok else ""), note="0.382～0.618 回檔區", rank=0 if ok else 1)
        else:
            v.update(state="深回檔", note=f"低於 0.618；0.786 在 {fmt(H1 - 0.786 * rng)}，跌破 {fmt(L0)} 失效", rank=4)
    else:                                   # 目前在上漲：上一段 p0(H) → p1(L)
        H0, L1 = p0[1], p1[1]
        rng = H0 - L1
        prog = (c - L1) / rng if rng else 0
        higher_low = len(piv) >= 3 and L1 > piv[-3][1]
        v.update(stop=L1)
        if c > H0:
            tg = [L1 + rng * r for r in (1.618, 2.0, 2.618, 3.618) if L1 + rng * r > c * 1.01]
            v.update(state="突破前高", note=f"等回測 {fmt(H0)} 不破再進", zone=[round(H0 * 0.985, 2), round(H0, 2)],
                     rank=2)
            if tg:
                v["t1"] = round(tg[0], 2)
                if len(tg) > 1:
                    v["t2"] = round(tg[1], 2)
        elif higher_low and prog <= 0.382:
            v.update(state="起漲初段", note="低點墊高，離失效價近", zone=[round(L1, 2), round(L1 + 0.382 * rng, 2)],
                     t1=H0, t2=round(L1 + rng * 1.618, 2), rank=1)
        else:
            v.update(state="反彈中", note=f"上方壓力 {fmt(L1 + 0.618 * rng)}（0.618）", t1=H0, rank=5)
    if big_bear and v["rank"] < 5:
        v["note"] = (v.get("note", "") + "；母級空頭，只適合短打").lstrip("；")
        v["rank"] += 2
    if v["state"] in ("進入買區", "進入買區＋量縮", "起漲初段", "突破前高") and v.get("t1") and v.get("stop") and v["t1"] > c > v["stop"]:
        v["rr"] = round((v["t1"] - c) / (c - v["stop"]), 2)
    for k in ("stop", "t1", "t2"):
        if k in v:
            v[k] = round(v[k], 2)
    return r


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
    out = {"updated": datetime.now(TPE).strftime("%Y-%m-%d %H:%M"),
           "market": None, "stocks": [],
           "fanny": jload(os.path.join(BASE, "fanny.json"))}
    if INDEX in series:
        r = analyze(series[INDEX])
        if r:
            r["name"] = "加權指數"
            out["market"] = market_view(r)
    for code in codes:
        if code in series:
            r = analyze(series[code])
            if r:
                r["name"] = r["name"] or names.get(code)
                out["stocks"].append(stock_view(r))
    if out["market"]:
        out["updated"] = out["market"]["date"] + " 收盤"
    out["stocks"].sort(key=lambda x: (x["view"]["rank"], -(x["view"].get("rr") or 0)))
    jsave(os.path.join(DATA, "wave.json"), out)
    print("完成：", out["updated"], "個股", len(out["stocks"]))


if __name__ == "__main__":
    main()
