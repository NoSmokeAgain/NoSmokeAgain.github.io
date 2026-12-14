"""
籌碼＋基本面選股：輸出 data/chips.json 給網頁讀。

每日（收盤後）
- 證交所 三大法人買賣超 T86（上市）
- 櫃買中心 三大法人買賣明細（上櫃）
- 證交所 / 櫃買 個股收盤行情
每週
- 集保 股權分散表 1-5（大戶比例、股東人數）
每月 / 每季（有新資料才抓）
- 公開資訊觀測站 每月營收彙總表（累計營收年增率）
- 公開資訊觀測站 綜合損益表彙總表（累季毛利率、營業利益率，與去年同期比）

已抓過的資料存在 data/ 底下各資料夾，每次只補新的。
任何一個來源失敗都不會中斷其他來源，log 會印出原因。
"""
import csv, io, json, math, os, re, sys, time, traceback
from collections import OrderedDict
from datetime import date, datetime, timedelta, timezone

import requests

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
DIR = {k: os.path.join(ROOT, k) for k in ("t86", "tpex", "tdcc", "fund", "margin")}
MARGIN_DAYS = 41      # 融資餘額保留幾個交易日（8 週比較要 40 日前）
MARGIN_OFFSETS = (0, 5, 10, 20, 40)   # 輸出：今天、5／10／20／40 個交易日前的融資餘額
KEEP_DAYS = 60     # 存幾個交易日（算連買週數要用）
OUT_DAYS = 20      # 網頁顯示幾個交易日
WEEKS = 9          # 網頁讀最近幾週集保（8 週變化需要 9 個快照）；檔案永久保留
TPE = timezone(timedelta(hours=8))
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) chip-screener"}
MOPS = "https://mopsov.twse.com.tw"


def num(s):
    s = str(s).replace(",", "").replace("%", "").strip()
    try:
        v = float(s)
    except ValueError:
        return None
    return v if math.isfinite(v) else None   # pandas 空格會變 nan，JSON 不吃


def n0(s):
    return num(s) or 0.0


def is_stock(code):
    # 一般股票：4 碼數字、非 00 開頭（排除 ETF / 受益憑證）
    return len(code) == 4 and code.isdigit() and not code.startswith("00")


def jload(path, default=None):
    try:
        with open(path, encoding="utf-8") as fp:
            return json.load(fp)
    except FileNotFoundError:
        return default


def jsave(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fp:
        json.dump(clean(obj), fp, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def clean(o):
    if isinstance(o, float):
        return o if math.isfinite(o) else None
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, list):
        return [clean(v) for v in o]
    return o


def get(url, **kw):
    r = requests.get(url, headers=UA, timeout=60, **kw)
    r.raise_for_status()
    return r


def find_col(fields, *keys, exclude=()):
    """回傳第一個名稱同時包含所有 keys 的欄位索引。"""
    for i, f in enumerate(fields):
        f = re.sub(r"\s", "", str(f))
        if all(k in f for k in keys) and not any(x in f for x in exclude):
            return i
    raise KeyError(f"找不到欄位 {keys}；實際欄位：{fields}")


# ======================================================================
# 三大法人
# ======================================================================
def fetch_t86(d: date):
    j = get("https://www.twse.com.tw/rwd/zh/fund/T86",
            params={"date": d.strftime("%Y%m%d"), "selectType": "ALLBUT0999", "response": "json"}).json()
    if j.get("stat") != "OK" or not j.get("data"):
        return None
    f = j["fields"]
    i_f = find_col(f, "外陸資買賣超")
    i_fd = find_col(f, "外資自營商買賣超")
    i_t = find_col(f, "投信買賣超")
    i_d = next(i for i, x in enumerate(f) if x.strip() == "自營商買賣超股數")
    out = {}
    for row in j["data"]:
        code = row[0].strip()
        if is_stock(code):
            out[code] = {"n": row[1].strip(),
                         "f": round((n0(row[i_f]) + n0(row[i_fd])) / 1000),
                         "t": round(n0(row[i_t]) / 1000),
                         "d": round(n0(row[i_d]) / 1000)}
    return out


def fetch_tpex_inst(d: date):
    """上櫃三大法人。櫃買網站改版過，兩個端點都試。"""
    roc = f"{d.year - 1911}/{d:%m/%d}"
    tries = [
        ("https://www.tpex.org.tw/www/zh-tw/insti/dailyTrade",
         {"type": "Daily", "sect": "EW", "date": d.strftime("%Y/%m/%d"), "response": "json"}),
        ("https://www.tpex.org.tw/web/stock/3insti/daily_trade/3itrade_hedge_result.php",
         {"l": "zh-tw", "o": "json", "se": "EW", "t": "D", "d": roc}),
    ]
    last_err = None
    for url, params in tries:
        try:
            j = get(url, params=params).json()
        except Exception as e:
            last_err = e
            continue
        if "tables" in j and j["tables"]:
            fields, rows = j["tables"][0].get("fields", []), j["tables"][0].get("data", [])
        else:
            fields, rows = j.get("fields", []), j.get("aaData", [])
        if not rows:
            return None
        # 櫃買欄位名重複（都叫「買賣超股數」），用固定位置：
        # 2-4 外資(不含外資自營商) 5-7 外資自營商 8-10 外資合計 11-13 投信 14-16 自營(自行) 17-19 自營(避險) 20-22 自營合計 23 三大合計
        if len(rows[0]) < 24:
            raise RuntimeError(f"櫃買欄位數不對：{fields}")
        i_f, i_t, i_d = 10, 13, 22
        out = {}
        for row in rows:
            code = str(row[0]).strip()
            if is_stock(code):
                out[code] = {"n": str(row[1]).strip(),
                             "f": round(n0(row[i_f]) / 1000),
                             "t": round(n0(row[i_t]) / 1000),
                             "d": round(n0(row[i_d]) / 1000)}
        return out
    raise RuntimeError(f"櫃買三大法人抓不到：{last_err}")


def update_daily():
    """以上市 T86 決定交易日，上櫃跟著同一組日期補。"""
    for k in ("t86", "tpex"):
        os.makedirs(DIR[k], exist_ok=True)
    have = {fn[:8] for fn in os.listdir(DIR["t86"]) if fn.endswith(".json")}
    d, got, tries = datetime.now(TPE).date(), [], 0
    while len(got) < KEEP_DAYS and tries < KEEP_DAYS * 2 + 20:
        key = d.strftime("%Y%m%d")
        if key in have:
            got.append(key)
        elif d.weekday() < 5:
            data = fetch_t86(d)
            time.sleep(3)  # 證交所會擋太快的請求
            if data:
                jsave(os.path.join(DIR["t86"], key + ".json"), data)
                got.append(key)
                print("T86", key, len(data))
        d -= timedelta(days=1)
        tries += 1
    got.sort()
    tpex_have = {fn[:8] for fn in os.listdir(DIR["tpex"]) if fn.endswith(".json")}
    tpex_fail = 0
    for key in reversed(got):
        if key in tpex_have or tpex_fail >= 3:
            continue
        try:
            data = fetch_tpex_inst(datetime.strptime(key, "%Y%m%d").date())
            if data:
                jsave(os.path.join(DIR["tpex"], key + ".json"), data)
                print("TPEx", key, len(data))
        except Exception as e:
            tpex_fail += 1
            print("TPEx 失敗", key, e, file=sys.stderr)
        time.sleep(2)
    for k in ("t86", "tpex"):
        for fn in os.listdir(DIR[k]):
            if fn[:8] not in got:
                os.remove(os.path.join(DIR[k], fn))
    return got


# ======================================================================
# 收盤行情
# ======================================================================
def fetch_quotes():
    out = {}
    try:
        for x in get("https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL").json():
            c = x.get("Code", "").strip()
            if is_stock(c):
                out[c] = {"m": "上市", "n": x.get("Name", "").strip(), "p": n0(x.get("ClosingPrice")),
                          "chg": n0(x.get("Change")), "v": round(n0(x.get("TradeVolume")) / 1000)}
    except Exception as e:
        print("上市行情失敗", e, file=sys.stderr)
    try:
        for x in get("https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes").json():
            c = str(x.get("SecuritiesCompanyCode", "")).strip()
            if is_stock(c):
                out[c] = {"m": "上櫃", "n": str(x.get("CompanyName", "")).strip(), "p": n0(x.get("Close")),
                          "chg": n0(x.get("Change")),
                          "v": round(n0(x.get("TradingShares") or x.get("TradeVolume")) / 1000)}
    except Exception as e:
        print("上櫃行情失敗", e, file=sys.stderr)
    return out


# ======================================================================
# 集保大戶
# ======================================================================
def update_tdcc():
    os.makedirs(DIR["tdcc"], exist_ok=True)
    try:
        text = get("https://opendata.tdcc.com.tw/getOD.ashx?id=1-5").content.decode("utf-8-sig", "replace")
        # 持股分級 → 五個群組：0 ≤10張(1-3) 1 10-50張(4-8) 2 50-400張(9-11) 3 400-1000張(12-14) 4 >1000張(15)
        grp = {1: 0, 2: 0, 3: 0, 4: 1, 5: 1, 6: 1, 7: 1, 8: 1, 9: 2, 10: 2, 11: 2, 12: 3, 13: 3, 14: 3, 15: 4}
        snap, key = {}, None
        for row in list(csv.reader(io.StringIO(text)))[1:]:
            if len(row) < 6:
                continue
            key, code, lvl = row[0].strip(), row[1].strip(), int(n0(row[2]))
            if not is_stock(code):
                continue
            s = snap.setdefault(code, {"g": [[0, 0] for _ in range(5)], "tot": 0})
            if lvl in grp:
                g = s["g"][grp[lvl]]
                g[0] += int(n0(row[3]))          # 人數
                g[1] += n0(row[4]) / 1000        # 股數 → 張
            elif lvl == 17:
                s["tot"] = round(n0(row[4]) / 1000)
        for s in snap.values():
            s["g"] = [[p, round(z)] for p, z in s["g"]]
        if key and snap:
            jsave(os.path.join(DIR["tdcc"], key + ".json"), snap)
            print("TDCC", key, len(snap))
    except Exception as e:
        print("集保失敗", e, file=sys.stderr)
    # 集保每週快照永久保留（每週約 240 KB），網頁只讀最近 WEEKS 週
    weeks = sorted(fn[:8] for fn in os.listdir(DIR["tdcc"]) if fn.endswith(".json"))
    return weeks[-WEEKS:]


# ======================================================================
# 公開資訊觀測站：月營收、季報
# ======================================================================
def read_tables(html):
    import pandas as pd
    try:
        return pd.read_html(io.StringIO(html))
    except ValueError:
        return []


def flat(cols):
    # 觀測站表頭有 <br>，pandas 會變成空白，一律去掉
    return [re.sub(r"\s", "", "".join(str(x) for x in (c if isinstance(c, tuple) else (c,)) if "Unnamed" not in str(x)))
            for c in cols]


def fetch_month_revenue(y, m):
    """回傳 {代號: 累計營收年增率%}；尚未公布回傳 None。"""
    out = {}
    for typek in ("sii", "otc"):
        for kind in (0, 1):   # 0 國內公司、1 KY
            url = f"{MOPS}/nas/t21/{typek}/t21sc03_{y - 1911}_{m}_{kind}.html"
            try:
                r = get(url)
            except requests.HTTPError:
                continue
            html = r.content.decode("cp950", "replace")
            for t in read_tables(html):
                cols = flat(t.columns)
                if not any("公司代號" in c for c in cols) or not any("前期比較增減" in c for c in cols):
                    continue
                ic, iy = find_col(cols, "公司代號"), find_col(cols, "前期比較增減")
                for row in t.itertuples(index=False):
                    c = str(row[ic]).strip()
                    v = num(row[iy])
                    if is_stock(c) and v is not None:
                        out[c] = round(v, 2)
            time.sleep(4)
    return out or None


def fetch_income(roc_year, season):
    """綜合損益表彙總表（累計）→ {代號: [營收, 毛利, 營業利益]}"""
    out = {}
    for typek in ("sii", "otc"):
        r = requests.post(f"{MOPS}/mops/web/ajax_t163sb04", headers=UA, timeout=60, data={
            "encodeURIComponent": 1, "step": 1, "firstin": 1, "off": 1, "isQuery": "Y",
            "TYPEK": typek, "year": roc_year, "season": f"{season:02d}"})
        r.raise_for_status()
        r.encoding = "utf-8"
        for t in read_tables(r.text):
            cols = flat(t.columns)
            if not any("公司代號" in c for c in cols):
                continue
            try:
                ic = find_col(cols, "公司代號")
                ir = find_col(cols, "營業收入")
                ig = next((i for i, c in enumerate(cols) if c.startswith("營業毛利") and "淨額" in c), None)
                if ig is None:
                    ig = find_col(cols, "營業毛利", exclude=("未實現", "已實現"))
                io_ = find_col(cols, "營業利益")
            except (KeyError, StopIteration):
                continue  # 金融保險業沒有毛利，跳過
            for row in t.itertuples(index=False):
                c = str(row[ic]).strip()
                rev, gp, op = num(row[ir]), num(row[ig]), num(row[io_])
                if is_stock(c) and rev:
                    out[c] = [rev, gp, op]
        time.sleep(4)
    return out or None


def latest_revenue():
    """從上個月往回找已公布的月營收（每月 10 日前公布）。"""
    today = datetime.now(TPE).date()
    y, m = today.year, today.month
    for _ in range(3):
        m -= 1
        if m == 0:
            y, m = y - 1, 12
        path = os.path.join(DIR["fund"], f"rev_{y}{m:02d}.json")
        cached = jload(path)
        if cached:
            return f"{y}/{m:02d}", cached
        data = fetch_month_revenue(y, m)
        if data and len(data) > 500:   # 公布初期家數不全，避免存到半套
            jsave(path, data)
            return f"{y}/{m:02d}", data
        if data:
            return f"{y}/{m:02d}", data
    return None, {}


def latest_quarter():
    """找最新已公布的季報，並抓去年同季比較。"""
    today = datetime.now(TPE).date()
    cands = []
    for y in (today.year, today.year - 1):
        for s in (4, 3, 2, 1):
            # 法定期限：Q1 5/15、Q2 8/14、Q3 11/14、Q4 隔年 3/31
            due = {1: date(y, 5, 15), 2: date(y, 8, 14), 3: date(y, 11, 14), 4: date(y + 1, 3, 31)}[s]
            if due <= today:
                cands.append((y, s))
    for y, s in cands[:2]:
        cur = quarter_cached(y, s)
        if cur and len(cur) > 500:
            prev = quarter_cached(y - 1, s) or {}
            return f"{y}Q{s}", cur, prev
    return None, {}, {}


def quarter_cached(y, s):
    path = os.path.join(DIR["fund"], f"is_{y}Q{s}.json")
    data = jload(path)
    if data:
        return data
    try:
        data = fetch_income(y - 1911, s)
    except Exception as e:
        print("季報失敗", y, s, e, file=sys.stderr)
        return None
    if data and len(data) > 500:
        jsave(path, data)
    return data


def margins(v):
    rev, gp, op = v
    if not rev:
        return None, None
    return (gp / rev * 100 if gp is not None else None), (op / rev * 100 if op is not None else None)


# ======================================================================
# 融資餘額（張）：上市 MI_MARGN、上櫃 margin/balance，每日存一檔
# ======================================================================
def fetch_margin_day(d: date):
    out = {}
    j = get("https://www.twse.com.tw/rwd/zh/marginTrading/MI_MARGN",
            params={"date": d.strftime("%Y%m%d"), "selectType": "ALL", "response": "json"}).json()
    if j.get("stat") != "OK":
        return None
    for t in j.get("tables", []):
        f = t.get("fields") or []
        if len(f) >= 7 and f[0] == "代號":
            for row in t.get("data", []):
                c = str(row[0]).strip()
                if is_stock(c):
                    out[c] = int(n0(row[6]))          # 融資今日餘額
    time.sleep(3)
    try:
        j = get("https://www.tpex.org.tw/www/zh-tw/margin/balance",
                params={"date": d.strftime("%Y/%m/%d"), "response": "json"}).json()
        for t in j.get("tables", []):
            f = t.get("fields") or []
            i = next((k for k, x in enumerate(f) if x.strip() == "資餘額"), 6)
            for row in t.get("data", []):
                c = str(row[0]).strip()
                if is_stock(c):
                    out[c] = int(n0(row[i]))
    except Exception as e:
        print("上櫃融資失敗", d, e, file=sys.stderr)
    time.sleep(2)
    return out


def update_margin(dates):
    os.makedirs(DIR["margin"], exist_ok=True)
    want = dates[-MARGIN_DAYS:]
    have = {fn[:8] for fn in os.listdir(DIR["margin"]) if fn.endswith(".json")}
    fails = 0
    for k in reversed(want):
        if k in have or fails >= 3:
            continue
        try:
            data = fetch_margin_day(datetime.strptime(k, "%Y%m%d").date())
            if data:
                jsave(os.path.join(DIR["margin"], k + ".json"), data)
                print("融資", k, len(data))
        except Exception as e:
            fails += 1
            print("融資失敗", k, e, file=sys.stderr)
    for fn in os.listdir(DIR["margin"]):
        if fn[:8] not in want:
            os.remove(os.path.join(DIR["margin"], fn))
    days = [k for k in want if os.path.exists(os.path.join(DIR["margin"], k + ".json"))]
    return days


# ======================================================================
# 產業別（證交所 ISIN 公開清單，上市 strMode=2、上櫃 strMode=4），每週更新一次
# ======================================================================
def update_industry():
    path = os.path.join(ROOT, "industry.json")
    cached = jload(path, {})
    today = datetime.now(TPE).date()
    if cached.get("map") and cached.get("updated", "") >= (today - timedelta(days=7)).isoformat():
        return cached["map"]
    import lxml.html
    out = {}
    for mode in (2, 4):
        r = get(f"https://isin.twse.com.tw/isin/C_public.jsp?strMode={mode}")
        tree = lxml.html.fromstring(r.content.decode("cp950", "replace"))
        for tr in tree.iter("tr"):
            cells = [td.text_content().strip() for td in tr.findall("td")]
            if len(cells) < 5:
                continue
            m = re.match(r"^(\d{4})\s", cells[0])
            if m and cells[4] and is_stock(m.group(1)):
                out[m.group(1)] = cells[4]
        time.sleep(2)
    if len(out) > 1000:
        jsave(path, {"updated": today.isoformat(), "map": out})
        print("產業別", len(out))
        return out
    return cached.get("map", {})


# ======================================================================
# 近 7 日利多新聞（Google 新聞 RSS，只查符合條件一＋二的股票）
# 標題含利多字眼、且不含利空字眼才算利多；同標題去重
# ======================================================================
BULL_WORDS = ["創新高", "新高", "創高", "年增", "月增", "成長", "大漲", "漲停", "飆", "噴", "利多", "獲利",
              "接單", "訂單", "擴產", "調升", "上修", "目標價", "看好", "受惠", "加碼", "配息", "股利", "轉盈",
              "突破", "翻倍", "亮眼", "優於預期", "奪", "得獎", "榮耀", "獎", "買超", "強攻", "攻"]
BEAR_WORDS = ["跌", "衰退", "虧損", "下修", "調降", "減少", "起火", "火災", "意外", "罰", "違約", "賣超",
              "降評", "利空", "風險", "延後", "停工", "衰", "裁員", "警示", "處置"]


def stock_news(code, name):
    import html as htmlmod
    q = f"{name.replace('*', '')} {code} when:7d"
    r = get("https://news.google.com/rss/search", params={"q": q, "hl": "zh-TW", "gl": "TW", "ceid": "TW:zh-Hant"})
    items = re.findall(r"<item>.*?<title>(.*?)</title>.*?<link>(.*?)</link>", r.text, re.S)
    nm = name.replace("*", "").replace("-KY", "")
    seen, total, bull = set(), 0, []
    for title, link in items:
        t = htmlmod.unescape(title).rsplit(" - ", 1)[0].split("｜")[0].strip()
        if nm not in t and code not in t:   # 標題沒提到這檔就不算（避免搜到別檔的新聞）
            continue
        if t in seen:
            continue
        seen.add(t)
        total += 1
        if (any(w in t for w in BULL_WORDS) and not any(w in t for w in BEAR_WORDS)
                and not re.search(r"(年增|月增)率?[：:\s]*-", t)):   # 「年增率-47%」是衰退
            bull.append({"t": t, "u": htmlmod.unescape(link)})
    return total, bull


def add_news(stocks):
    def ge(x, lo):
        return x is not None and x >= lo
    def cond2(s):   # 散戶（≤50 張）人數、張數都減少，千張大戶張數增加（比較本週）
        wk = s.get("wk") or []
        if len(wk) < 2 or not wk[-1] or not wk[-2]:
            return False
        A, Z = wk[-1], wk[-2]
        return (A[0] + A[2]) < (Z[0] + Z[2]) and (A[1] + A[3]) < (Z[1] + Z[3]) and A[9] - Z[9] >= 1
    # 只查同時符合條件一＋條件二的股票
    picks = [s for s in stocks if ge(sum(s["f"][-10:]), 1) and ge(s.get("gmY"), 1) and ge(s.get("revY"), 1)
             and ge(s.get("omY"), 1) and ge(s.get("fW"), 2) and ge(s["v"], 1000) and cond2(s)]
    prev = {x["c"]: x for x in (jload(os.path.join(ROOT, "chips.json"), {}) or {}).get("stocks", []) if "nb" in x}
    ok = 0
    for s in picks:
        for attempt in range(3):                    # Google 偶爾回錯誤，重試兩次
            try:
                total, bull = stock_news(s["c"], s["n"])
                s["nn"], s["nb"], s["nbt"] = total, len(bull), bull[:8]
                ok += 1
                break
            except Exception as e:
                print("新聞失敗", s["c"], attempt + 1, e, file=sys.stderr)
                time.sleep(5)
        else:
            p = prev.get(s["c"])                    # 還是失敗就沿用上一次的結果
            if p:
                s["nn"], s["nb"], s["nbt"] = p.get("nn"), p["nb"], p.get("nbt", [])
        time.sleep(1)
    print("利多新聞", ok, "/", len(picks), "檔")


# ======================================================================
# 上榜紀錄：每週存一份名單（以該週最後一次更新為準，永久保留），算連續上榜週數
# ======================================================================
def week_key(d):
    y, w, _ = datetime.strptime(d, "%Y%m%d").isocalendar()
    return f"{y}-W{w:02d}"


def prev_week(k):
    y, w = int(k[:4]), int(k[6:])
    mon = date.fromisocalendar(y, w, 1) - timedelta(days=7)
    y2, w2, _ = mon.isocalendar()
    return f"{y2}-W{w2:02d}"


def record_streaks(stocks, dates, weeks):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from sim_e import daily_lists
    if not dates:
        return
    D = dates[-1]
    lists = daily_lists({"stocks": stocks, "dates": dates, "weeks": weeks})
    path = os.path.join(ROOT, "history", "picks.json")
    hist = jload(path, {})
    hist = {k: v for k, v in hist.items() if "-W" in k}          # 只留週紀錄
    hist[week_key(D)] = dict(lists, date=D)
    jsave(path, dict(sorted(hist.items())))
    wk = sorted(hist)
    recent = []
    k = wk[-1]
    for _ in range(8):                                              # 近 8 週（含本週）
        recent.append(k)
        k = prev_week(k)
    for s in stocks:
        for key in ("c12", "c1", "c2"):
            streak, k = 0, wk[-1]
            while k in hist and s["c"] in hist[k].get(key, []):     # 週要連續，中間缺一週就斷
                streak += 1
                k = prev_week(k)
            if streak:
                s[f"st_{key}"] = streak                             # 連續上榜週數（含本週）
            cnt = sum(1 for k in recent if k in hist and s["c"] in hist[k].get(key, []))
            if cnt:
                s[f"n_{key}"] = cnt                                 # 近 8 週上榜週數
    print("上榜紀錄", week_key(D), D, {k: len(v) for k, v in lists.items()}, "累積", len(wk), "週")


# ======================================================================
# 組合
# ======================================================================
def week_streak(vals, dates):
    """外資連買週數（含本週）。正＝連買、負＝連賣。"""
    weeks = OrderedDict()
    for v, d in zip(vals, dates):
        k = datetime.strptime(d, "%Y%m%d").isocalendar()[:2]
        weeks[k] = weeks.get(k, 0) + v
    w = list(weeks.values())
    if not w or w[-1] == 0:
        return 0
    s, n = (1 if w[-1] > 0 else -1), 0
    for x in reversed(w):
        if (x > 0) - (x < 0) != s:
            break
        n += 1
    return n * s


def publish_weekly(old, D):
    """週末才發布新的週選股資料；舊資料不存在或落後超過一週（週末排程都沒跑）也發布"""
    if not old or old.get("demo") or not old.get("dates"):
        return True
    if datetime.now(TPE).weekday() >= 5:
        return True
    wk = lambda d: datetime.strptime(d, "%Y%m%d").date() - timedelta(days=datetime.strptime(d, "%Y%m%d").weekday())
    return (wk(D) - wk(old["dates"][-1])).days > 7


def safe(fn, default):
    try:
        return fn()
    except Exception:
        traceback.print_exc()
        return default


def build():
    dates = update_daily()
    weeks = update_tdcc()
    quotes = safe(fetch_quotes, {})
    rev_month, rev = safe(latest_revenue, (None, {}))
    q_label, q_cur, q_prev = safe(latest_quarter, (None, {}, {}))
    industry = safe(update_industry, {})
    mdays = safe(lambda: update_margin(dates), [])
    mpick = []   # 依偏移取出的那幾天
    for off in MARGIN_OFFSETS:
        k = mdays[-1 - off] if len(mdays) > off else None
        mpick.append(jload(os.path.join(DIR["margin"], k + ".json"), {}) if k else None)

    daily = []
    for k in dates:
        day = dict(jload(os.path.join(DIR["tpex"], k + ".json"), {}))
        day.update(jload(os.path.join(DIR["t86"], k + ".json"), {}))
        daily.append(day)
    tdcc = [jload(os.path.join(DIR["tdcc"], k + ".json"), {}) for k in weeks]
    out_dates = dates[-OUT_DAYS:]

    codes = set(quotes) | set().union(*[set(x) for x in daily[-OUT_DAYS:]]) if daily else set(quotes)
    stocks = []
    for c in sorted(codes):
        q = quotes.get(c)
        name = (q or {}).get("n") or next((x[c]["n"] for x in reversed(daily) if c in x), None)
        if not name:
            continue
        q = q or {"m": "上市", "p": 0, "chg": 0, "v": 0}
        f_all = [x.get(c, {}).get("f", 0) for x in daily]
        gm = om = gm0 = om0 = None
        if c in q_cur:
            gm, om = margins(q_cur[c])
        if c in q_prev:
            gm0, om0 = margins(q_prev[c])
        r1 = lambda a, b: round(a - b, 2) if a is not None and b is not None else None
        stocks.append({
            "c": c, "n": name, "m": q["m"], "i": industry.get(c, ""),
            "mg": [(m.get(c) if m is not None else None) for m in mpick], "p": q["p"], "chg": q["chg"], "v": q["v"],
            "f": f_all[-OUT_DAYS:],
            "t": [x.get(c, {}).get("t", 0) for x in daily[-OUT_DAYS:]],
            "d": [x.get(c, {}).get("d", 0) for x in daily[-OUT_DAYS:]],
            "fW": week_streak(f_all, dates),
            "revY": rev.get(c),
            "gm": round(gm, 2) if gm is not None else None, "gmY": r1(gm, gm0),
            "om": round(om, 2) if om is not None else None, "omY": r1(om, om0),
            # 每週 [≤10張人,張, 10-50人,張, 50-400人,張, 400-1000人,張, >1000人,張, 集保總張數]
            "wk": [[x for g in w[c]["g"] for x in g] + [w[c]["tot"]] if c in w and "g" in w[c] else None
                   for w in tdcc],
        })
    # 選股用「週」為單位：只有週末（週五收盤＋週六集保）才更新 chips.json。
    # 平日只更新每日法人／融資檔（data/t86、tpex、margin），給模擬持股追蹤用。
    old = jload(os.path.join(ROOT, "chips.json"), {}) or {}
    D = out_dates[-1] if out_dates else None
    if D and not publish_weekly(old, D):
        lw = (old.get("weeks") or [""])[-1]
        if weeks and weeks[-1] > lw and weeks[-1] <= old["dates"][-1]:      # 週六漏跑：只補集保
            wkmap = {x["c"]: x.get("wk") for x in stocks}
            for x in old["stocks"]:
                x["wk"] = wkmap.get(x["c"], x.get("wk"))
            old["weeks"] = weeks
            safe(lambda: record_streaks(old["stocks"], old["dates"], weeks), None)
            old["updated"] = datetime.now(TPE).strftime("%Y-%m-%d %H:%M")
            jsave(os.path.join(ROOT, "chips.json"), old)
            print("平日：補上集保", weeks[-1])
        else:
            print(f"平日：每日資料已更新到 {D}；選股名單維持週資料 {old['dates'][-1]}")
        return
    safe(lambda: add_news(stocks), None)
    safe(lambda: record_streaks(stocks, out_dates, weeks), None)
    def _perf():
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import perf
        perf.record_prices(stocks, out_dates[-1])
        perf.summarize()
    safe(_perf, None)
    out = {"demo": False, "updated": datetime.now(TPE).strftime("%Y-%m-%d %H:%M"),
           "dates": out_dates, "weeks": weeks, "revMonth": rev_month, "quarter": q_label,
           "stocks": stocks}
    jsave(os.path.join(ROOT, "chips.json"), out)
    print(f"chips.json {len(stocks)} 檔｜法人 {out_dates[-1] if out_dates else '-'}｜"
          f"營收 {rev_month} {len(rev)} 家｜季報 {q_label} {len(q_cur)} 家（去年同期 {len(q_prev)}）")


if __name__ == "__main__":
    build()
