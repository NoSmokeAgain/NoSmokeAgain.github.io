"""
今日 ETF Top 10：每個交易日收盤後更新 etf-top10/data.json
- 收盤價、成交值（20 日平均，億元）：證交所 STOCK_DAY_ALL（櫃買補位）
- 近 12 個月配息 d：證交所 TWT49U 除權息計算結果（ETF 的息值）
- 歷年配息 hist：跨年時自動把剛結束的一年補進去（histYears 往後滾一年）
- 受益人數：集保 1-5 股權分散表（每週），近 1 個月變化 m1
用法：python etf-top10/scripts/fetch_etf.py [--dry]
"""
import csv, io, json, os, re, sys, time
from datetime import date, datetime, timedelta, timezone

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
DATA = os.path.join(APP, "data.json")
STATE = os.path.join(APP, "state.json")
TPE = timezone(timedelta(hours=8))
UA = {"User-Agent": "Mozilla/5.0 (happydog.tw etf-top10)"}
DRY = "--dry" in sys.argv


def get(url, **kw):
    for i in range(3):
        try:
            r = requests.get(url, headers=UA, timeout=60, **kw)
            r.raise_for_status()
            return r
        except Exception as e:
            if i == 2: raise
            print("重試", url, e, file=sys.stderr); time.sleep(5)


def num(x):
    try: return float(str(x).replace(",", "").strip())
    except ValueError: return None


def roc(s):
    """'1151211' / '115/12/11' / '115年12月11日' → date"""
    d = re.findall(r"\d+", str(s))
    if len(d) == 1 and len(d[0]) == 7: d = [d[0][:3], d[0][3:5], d[0][5:]]
    y, m, dd = map(int, d[:3])
    return date(y + 1911 if y < 1911 else y, m, dd)


def col(fields, *keys):
    for i, f in enumerate(fields):
        f = re.sub(r"\s", "", str(f))
        if all(k in f for k in keys): return i
    raise KeyError(f"找不到欄位 {keys}：{fields}")


def jload(p, d):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except FileNotFoundError: return d


def jsave(p, obj):
    if DRY: print("[dry] 不寫入", p); return
    with open(p, "w", encoding="utf-8") as f: json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))


D = jload(DATA, None)
S = jload(STATE, {"tv": {}, "tdcc": {}})
CODES = [e["c"] for e in D["etfs"]]
BY = {e["c"]: e for e in D["etfs"]}

# ---------------- 收盤價、成交值 ----------------
px, tv, names, asof = {}, {}, {}, None
rows = get("https://openapi.twse.com.tw/v1/exchangeReport/STOCK_DAY_ALL").json()
for r in rows:
    c = r.get("Code", "").strip()
    if c in BY:
        p, v = num(r.get("ClosingPrice")), num(r.get("TradeValue"))
        if p: px[c] = p
        if v is not None: tv[c] = v / 1e8
        names[c] = r.get("Name", "").strip()
        if r.get("Date"): asof = roc(r["Date"])
miss = [c for c in CODES if c not in px]
if miss:
    try:
        for r in get("https://www.tpex.org.tw/openapi/v1/tpex_mainboard_daily_close_quotes").json():
            c = (r.get("SecuritiesCompanyCode") or "").strip()
            if c in miss:
                p, v = num(r.get("Close")), num(r.get("TransactionAmount"))
                if p: px[c] = p
                if v is not None: tv[c] = v / 1e8
    except Exception as e:
        print("櫃買失敗", e, file=sys.stderr)
print(f"收盤 {asof}：{len(px)}/{len(CODES)} 檔", "缺：" + ",".join(c for c in CODES if c not in px) if len(px) < len(CODES) else "")
if not asof or len(px) < len(CODES) * 0.8:
    sys.exit("收盤資料不足，不更新")
if asof.isoformat() == D.get("asof") and "--force" not in sys.argv:
    print("資料日沒變，不更新"); sys.exit(0)

# 20 日平均成交值（state.tv: {code: [[日期, 億], ...]}）；第一次執行用舊的日均值墊底
for e in D["etfs"]:
    if e["c"] not in S["tv"] and e.get("v") is not None:
        S["tv"][e["c"]] = [["seed", e["v"]]] * 10
for c, v in tv.items():
    h = [x for x in S["tv"].get(c, []) if x[0] != asof.isoformat()] + [[asof.isoformat(), round(v, 3)]]
    S["tv"][c] = h[-20:]

# ---------------- 配息（TWT49U） ----------------
def twt49u(start, end):
    j = get(f"https://www.twse.com.tw/rwd/zh/exRight/TWT49U?startDate={start:%Y%m%d}&endDate={end:%Y%m%d}&response=json").json()
    if j.get("stat") != "OK" or not j.get("data"): return []
    f = j["fields"]
    ci, cd, cv = col(f, "代號"), col(f, "資料日期"), col(f, "權值", "息值")
    try: ck = col(f, "權/息")
    except KeyError: ck = None
    out = []
    for r in j["data"]:
        c = str(r[ci]).strip()
        if c not in BY: continue
        kind = str(r[ck]) if ck is not None else "息"
        v = num(r[cv])
        if v and "息" in kind:
            out.append((c, roc(r[cd]), v))
    time.sleep(3)
    return out


ev = []
try:
    ev = twt49u(asof - timedelta(days=365), asof)
    print("近 12 個月除息事件", len(ev))
except Exception as e:
    print("TWT49U 失敗，配息沿用舊值", e, file=sys.stderr)
d12 = {}
for c, dt, v in ev: d12[c] = d12.get(c, 0) + v

# 跨年：histYears 往後滾，補上剛結束那年的全年配息
last_full = asof.year - 1
hy = D["histYears"]
if ev and hy[-1] < last_full:
    try:
        yr = twt49u(date(last_full, 1, 1), date(last_full, 12, 31))
        ysum = {}
        for c, dt, v in yr: ysum[c] = ysum.get(c, 0) + v
        for e in D["etfs"]:
            e["hist"] = (e.get("hist") or [None] * len(hy))[1:] + [round(ysum[e["c"]], 4) if e["c"] in ysum else None]
        D["histYears"] = hy[1:] + [last_full]
        print("hist 滾動到", D["histYears"])
    except Exception as e:
        print("全年配息失敗，hist 不動", e, file=sys.stderr)

chg = []
for e in D["etfs"]:
    c = e["c"]
    if c in px: e["p"] = round(px[c], 2)
    h = S["tv"].get(c)
    if h: e["v"] = round(sum(x[1] for x in h) / len(h), 2)
    if ev:
        nd = round(d12.get(c, 0), 4)
        if abs(nd - e.get("d", 0)) > 1e-6: chg.append(f"{c} {e.get('d')}→{nd}")
        # 防呆：抓不到任何事件但原本有配息，先保留舊值並提示
        if nd == 0 and e.get("d", 0) > 0: print("⚠", c, "近 12 月查無除息，沿用", e["d"], file=sys.stderr)
        else: e["d"] = nd
if chg: print("配息變動：", "；".join(chg))

# ---------------- 受益人數（集保，每週） ----------------
try:
    text = get("https://opendata.tdcc.com.tw/getOD.ashx?id=1-5").content.decode("utf-8-sig", "replace")
    snap, key = {}, None
    for r in list(csv.reader(io.StringIO(text)))[1:]:
        if len(r) < 4: continue
        c = r[1].strip()
        if c not in BY: continue
        key = r[0].strip(); lvl = int(num(r[2]) or 0); n = int(num(r[3]) or 0)
        if lvl == 17: snap[c] = n
        elif 1 <= lvl <= 15 and c not in snap: snap.setdefault("_" + c, 0); snap["_" + c] += n
    for c in CODES:
        if c not in snap and "_" + c in snap: snap[c] = snap["_" + c]
    snap = {c: n for c, n in snap.items() if not c.startswith("_") and n}
    if key and snap:
        kd = datetime.strptime(key, "%Y%m%d").date().isoformat()
        S["tdcc"][kd] = snap
        S["tdcc"] = dict(sorted(S["tdcc"].items())[-12:])
        H = D["holders"]
        if kd not in H["dates"]:
            if H["dates"] and H["dates"][-1][:7] == kd[:7]:
                H["dates"][-1] = kd
                for c in CODES: H["data"].setdefault(c, [None] * len(H["dates"]))[-1] = snap.get(c)
            else:
                H["dates"].append(kd)
                for c in CODES: H["data"].setdefault(c, [None] * (len(H["dates"]) - 1)).append(snap.get(c))
            keep = 6
            H["dates"] = H["dates"][-keep:]
            for c in H["data"]: H["data"][c] = H["data"][c][-keep:]
        # 近 1 個月：找 28 天前（含）最近的一週快照
        base = [k for k in S["tdcc"] if k <= (date.fromisoformat(kd) - timedelta(days=28)).isoformat()]
        if base:
            b = S["tdcc"][base[-1]]
            H["m1"] = {c: round((snap[c] / b[c] - 1) * 100, 2) for c in snap if b.get(c)}
            H["m1Date"] = kd
        elif H.get("m1Date") and H["m1Date"] < kd:
            H.pop("m1", None); H.pop("m1Date", None)   # 舊的 m1 過期，網頁改用 holders 序列推算
        print("集保", kd, len(snap), "檔")
except Exception as e:
    print("集保失敗", e, file=sys.stderr)

D["asof"] = asof.isoformat()
D["updated"] = datetime.now(TPE).replace(microsecond=0).isoformat()
jsave(DATA, D)
jsave(STATE, S)
print("完成", D["asof"])
