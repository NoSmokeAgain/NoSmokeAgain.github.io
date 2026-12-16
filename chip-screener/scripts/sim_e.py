"""
模擬策略（紙上交易，不會真的下單）：兩組同時跑
- 小貪（分散）：依綜合分數由高到低，每檔 1 張，買到現金用完 → data/sim/e.json
- 大貪（集中）：只買綜合分數第 1 名（買不起 1 張就往下），能買幾張就買幾張；賣掉後換當時第 1 名 → data/sim/big.json
- 融資巨貪：同大貪，但用融資買（上市融資 6 成、上櫃 5 成，自備 4／5 成），年息 6.5% 按日計，
  擔保維持率跌破 130% 視為斷頭、隔天開盤賣 → data/sim/margin.json

規則
- 本金 20 萬，從 2026-12-14（週一）開盤開始。
- 選股：同時符合條件一＋條件二（散戶 ≤50 張、大戶 >1000 張、比較本週），依籌碼分數由高到低，
  每檔買 1 張，能買就買，盡量把現金用完；買不起的跳過、往下一檔。
- 出場（收盤後判斷，隔天開盤價成交）：
  1. 虧損達 10% → 停損
  2. 獲利達 15% 以上：
     - 收盤價創近一年新高 → 續抱（優先）
     - 外資當日買超 → 續抱
     - 其他（外資當日賣超或沒進出）→ 隔天賣
- 賣出後的現金，下一次收盤後再從條件一＋二補股票。
- 手續費 0.1425%（最低 20 元），賣出證交稅 0.3%。

每次 GitHub Actions 跑完 fetch_chips.py 後執行；同一個交易日重跑不會重複成交。
"""
import json, os, sys, time
from datetime import date, datetime, timedelta, timezone

import requests

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
SIM_DIR = os.path.join(ROOT, "sim")
PX_DIR = os.path.join(SIM_DIR, "px")
STATE = os.path.join(SIM_DIR, "e.json")
STRATS = [
    {"key": "small", "name": "小貪", "file": "e.json", "mode": "spread"},
    {"key": "big", "name": "大貪", "file": "big.json", "mode": "single"},
    {"key": "margin", "name": "融資巨貪", "file": "margin.json", "mode": "margin"},
]
MARGIN_RATIO = {"上市": 0.6, "上櫃": 0.5}   # 融資成數
MARGIN_RATE = 0.065                         # 融資年利率（各券商不同，取常見值）
MAINT = 1.30                                # 擔保維持率下限


def buy_cash(px, lots, market, margin):
    """回傳（成交金額、手續費、融資金額、自備現金）。融資金額以千元為單位捨去。"""
    amt = px * LOT * lots
    fe = fee(amt)
    loan = (int(amt * MARGIN_RATIO.get(market, 0.5)) // 1000 * 1000) if margin else 0
    return amt, fe, loan, amt - loan + fe


def max_lots(px, market, margin, cash):
    lots = 0
    while buy_cash(px, lots + 1, market, margin)[3] <= cash:
        lots += 1
    return lots


def interest(loan, d0, d1):
    if not loan:
        return 0
    days = (datetime.strptime(d1, "%Y%m%d") - datetime.strptime(d0, "%Y%m%d")).days
    return round(loan * MARGIN_RATE * max(days, 0) / 365)
TPE = timezone(timedelta(hours=8))
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) chip-screener"}

CAPITAL = 200_000
START = "20261214"          # 第一個成交日
LAST_BEFORE_START = "20261211"
FEE, FEE_MIN, TAX = 0.001425, 20, 0.003
STOP_LOSS, TAKE_PROFIT = -0.10, 0.15     # 以投入資金計：小貪、大貪
MARGIN_SL, MARGIN_TP = -0.20, 0.30        # 融資巨貪：以自備款計（約等於股價 -8%／+12%）
NEWS_PENALTY, NEWS_CAP = 3, 30   # 近 7 日每則利多新聞扣 3 分，最多扣 30
MARGIN_PT, MARGIN_CAP = 1, 10    # 融資餘額 5 日變化：每減少 1% 加 1 分、每增加 1% 扣 1 分，最多 ±10
LOT = 1000


# ---------------------------------------------------------------- 工具
def jload(p, d=None):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return d


def jsave(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(o, f, ensure_ascii=False, indent=1, allow_nan=False)


def fee(amount):
    return max(FEE_MIN, round(amount * FEE))


def num(s):
    try:
        return float(str(s).replace(",", "").strip())
    except ValueError:
        return None


def roc2iso(s):  # "115/12/14" → "20261214"
    y, m, d = s.strip().split("/")
    return f"{int(y) + 1911}{int(m):02d}{int(d):02d}"


# ---------------------------------------------------------------- 個股日價
def month_rows(code, market, ym):
    """回傳 {YYYYMMDD: (open, close)}。過去月份會快取。"""
    cur_ym = datetime.now(TPE).strftime("%Y%m")
    path = os.path.join(PX_DIR, f"{code}_{ym}.json")
    if ym < cur_ym:
        cached = jload(path)
        if cached is not None:
            return {k: tuple(v) for k, v in cached.items()}
    y, m = int(ym[:4]), int(ym[4:])
    if market == "上櫃":
        r = requests.get("https://www.tpex.org.tw/www/zh-tw/afterTrading/tradingStock",
                         params={"code": code, "date": f"{y}/{m:02d}/01", "response": "json"},
                         headers=UA, timeout=30)
        tables = r.json().get("tables") or [{}]
        data = tables[0].get("data") or []
    else:
        r = requests.get("https://www.twse.com.tw/rwd/zh/afterTrading/STOCK_DAY",
                         params={"date": f"{y}{m:02d}01", "stockNo": code, "response": "json"},
                         headers=UA, timeout=30)
        data = r.json().get("data") or []
    time.sleep(2)
    out = {}
    for row in data:
        o, c = num(row[3]), num(row[6])
        if o and c:
            out[roc2iso(row[0])] = (o, c)
    if ym < cur_ym and out:
        jsave(path, out)
    return out


def price_on(code, market, d):
    rows = month_rows(code, market, d[:6])
    return rows.get(d)


def high_1y(code, market, d):
    """近一年（含當天）最高收盤價。"""
    end = datetime.strptime(d, "%Y%m%d").date()
    start = end - timedelta(days=365)
    best, cur = None, date(start.year, start.month, 1)
    while cur <= end:
        for k, (_, c) in month_rows(code, market, cur.strftime("%Y%m")).items():
            if start.strftime("%Y%m%d") <= k <= d:
                best = c if best is None else max(best, c)
        cur = date(cur.year + (cur.month == 12), cur.month % 12 + 1, 1)
    return best


# ---------------------------------------------------------------- 條件一＋二（與網頁相同算法）
def ssum(a):
    return sum(x or 0 for x in a)


def streak(a):
    if not a or not a[-1]:
        return 0
    s = 1 if a[-1] > 0 else -1
    n = 0
    for x in reversed(a):
        if (x > 0) - (x < 0) != s:
            break
        n += 1
    return n * s


def pct_rank(vals):
    v = sorted(x for x in vals if x is not None)
    def f(x):
        if x is None or not v:
            return .5
        i = next((k for k, y in enumerate(v) if y >= x), len(v))
        return i / max(1, len(v) - 1)
    return f


def candidates(chips):
    rows = []
    for s in chips["stocks"]:
        f, t, d = s["f"], s["t"], s["d"]
        fN, tN, dN = ssum(f[-10:]), ssum(t[-10:]), ssum(d[-10:])
        vol = s["v"] * 10
        r = {"c": s["c"], "n": s["n"], "m": s.get("m", "上市"), "p": s["p"], "v": s["v"],
             "f10": fN, "fW": s.get("fW"), "revY": s.get("revY"), "gmY": s.get("gmY"), "omY": s.get("omY"),
             "ratio": (fN + tN + dN) / vol * 100 if vol else None, "tS": streak(t),
             "cD": None, "hChg": None, "nb": s.get("nb"),
             "mgD": (s["mg"][0] - s["mg"][1]) if s.get("mg") and len(s["mg"]) > 1 and s["mg"][0] is not None and s["mg"][1] is not None else None,
             "mgP": ((s["mg"][0] - s["mg"][1]) / s["mg"][1] * 100) if s.get("mg") and len(s["mg"]) > 1 and s["mg"][0] is not None and s["mg"][1] else None, "rPd": None, "rSd": None, "bSd": None, "f_today": f[-1] if f else 0}
        wk = s.get("wk") or []
        A = wk[-1] if wk else None
        Z = wk[-2] if len(wk) > 1 else None
        if A and Z:
            rp, rs, bp, bs = A[0] + A[2], A[1] + A[3], A[8], A[9]
            rp0, rs0, bs0 = Z[0] + Z[2], Z[1] + Z[3], Z[9]
            ppl = lambda w: w[0] + w[2] + w[4] + w[6] + w[8]
            r.update(rPd=rp - rp0, rSd=rs - rs0, bSd=bs - bs0,
                     cD=(bs - rs) / A[10] * 100 - (bs0 - rs0) / Z[10] * 100,
                     hChg=(ppl(A) / ppl(Z) - 1) * 100 if ppl(Z) else None)
        rows.append(r)
    rR, rT = pct_rank([r["ratio"] for r in rows]), pct_rank([r["tS"] for r in rows])
    rB, rH = pct_rank([r["cD"] for r in rows]), pct_rank([r["hChg"] for r in rows])
    for r in rows:
        r["score"] = round(100 * (.35 * rR(r["ratio"]) + .20 * rT(r["tS"]) + .30 * rB(r["cD"]) + .15 * (1 - rH(r["hChg"]))))
        mg_pt = max(-MARGIN_CAP, min(MARGIN_CAP, -(r["mgP"] or 0) * MARGIN_PT))
        r["mg_pt"] = round(mg_pt)
        r["adj"] = round(r["score"] - min(NEWS_CAP, NEWS_PENALTY * (r["nb"] or 0)) + mg_pt)

    def ge(x, lo):
        return x is not None and x >= lo
    ok = [r for r in rows
          if ge(r["f10"], 1) and ge(r["gmY"], 1) and ge(r["revY"], 1) and ge(r["omY"], 1)
          and ge(r["fW"], 2) and ge(r["v"], 1000)
          and r["rPd"] is not None and r["rPd"] < 0 and r["rSd"] < 0 and r["bSd"] >= 1]
    ok.sort(key=lambda r: (-r["adj"], -(r["score"] or 0), -(r["cD"] or 0)))
    return ok, {r["c"]: r for r in rows}


def daily_lists(chips):
    """當天符合 條件一、條件二、條件一＋二 的代號（散戶 ≤50 張、大戶 >1000 張、比較本週）。"""
    ok, rows = candidates(chips)

    def ge(x, lo):
        return x is not None and x >= lo
    c1 = [r["c"] for r in rows.values() if ge(r["f10"], 1) and ge(r["gmY"], 1) and ge(r["revY"], 1)
          and ge(r["omY"], 1) and ge(r["fW"], 2) and ge(r["v"], 1000)]
    c2 = [r["c"] for r in rows.values() if r["rPd"] is not None and r["rPd"] < 0 and r["rSd"] < 0
          and r["bSd"] >= 1]
    return {"c1": sorted(c1), "c2": sorted(c2), "c12": sorted(r["c"] for r in ok)}


# ---------------------------------------------------------------- 主程式
def new_state(name="小貪"):
    return {"name": name, "capital": CAPITAL, "start": START, "cash": CAPITAL,
            "positions": [], "orders": {"basis": None, "buys": [], "sells": []},
            "trades": [], "equity": [], "last_date": LAST_BEFORE_START, "notes": []}


def run():
    chips = jload(os.path.join(ROOT, "chips.json"))
    if not chips or chips.get("demo"):
        print("沒有真實資料，略過模擬")
        return
    for cfg in STRATS:
        try:
            run_one(chips, cfg)
        except Exception:
            import traceback
            traceback.print_exc()


def daily_dates():
    ds = set()
    for sub in ("t86", "tpex"):
        dd = os.path.join(ROOT, sub)
        if os.path.isdir(dd):
            ds |= {f[:8] for f in os.listdir(dd) if f[:8].isdigit() and f.endswith(".json")}
    return sorted(ds)


def inst_on(code, d):
    """某日三大法人買賣超（張），來自每日檔"""
    for sub in ("t86", "tpex"):
        x = (jload(os.path.join(ROOT, sub, f"{d}.json"), {}) or {}).get(code)
        if x:
            return x
    return {}


def margin_on(code, d):
    """某日融資餘額（張），來自 data/margin/<d>.json"""
    m = jload(os.path.join(ROOT, "margin", f"{d}.json"), {}) or {}
    v = m.get(code)
    return v if isinstance(v, (int, float)) else None


def track_chips(p, s, chips, D):
    """持股期間每天記錄：收盤、三大法人買賣超、融資餘額與增減（每日檔，不受週選股影響）"""
    ds = [d for d in daily_dates() if d <= D]
    if not ds or ds[-1] != D:
        return
    prev = ds[-2] if len(ds) > 1 else None
    mg, mg0 = margin_on(p["c"], D), (margin_on(p["c"], prev) if prev else None)
    ii = inst_on(p["c"], D)
    rec = {"d": D, "close": p.get("close"),
           "f": ii.get("f"), "t": ii.get("t"), "dl": ii.get("d"),
           "mg": mg, "mgD": (mg - mg0) if (mg is not None and mg0 is not None) else None}
    tr = [r for r in p.get("track", []) if r.get("d") != D]
    tr.append(rec)
    p["track"] = tr[-60:]


def latest_day(chips):
    """最新交易日：每日法人檔的日期；收盤後（14:00 起）法人還沒公布時，只要今天的收盤價已經出來就用今天。"""
    dd = daily_dates()
    D = max(dd[-1] if dd else "", chips["dates"][-1])
    now = datetime.now(TPE)
    today = now.strftime("%Y%m%d")
    if today > D and now.weekday() < 5 and now.hour >= 14:
        try:
            if price_on("2330", "上市", today):
                D = today
        except Exception:
            pass
    return D


def run_one(chips, cfg):
    path = os.path.join(SIM_DIR, cfg["file"])
    st = jload(path) or new_state(cfg["name"])
    st["name"], st["mode"] = cfg["name"], cfg["mode"]
    D = latest_day(chips)
    allrows = {s["c"]: s for s in chips["stocks"]}

    # 1) 新的交易日：用當天開盤價成交前一次產生的委託，再用收盤價結算
    if D > st["last_date"] and D >= START:
        for o in st["orders"]["sells"]:
            pos = next((p for p in st["positions"] if p["c"] == o["c"]), None)
            px = price_on(o["c"], pos["m"], D) if pos else None
            if not pos or not px:
                continue
            amt = px[0] * pos["qty"]
            fe, tx = fee(amt), round(amt * TAX)
            loan = pos.get("loan", 0)
            intr = interest(loan, pos["entry_date"], D)
            back = amt - fe - tx - loan - intr          # 融資要先還本金和利息
            pnl = back - pos["cost"]
            st["cash"] += back
            st["positions"].remove(pos)
            t = {"date": D, "side": "賣", "c": pos["c"], "n": pos["n"], "px": px[0], "qty": pos["qty"],
                 "fee": fe, "tax": tx, "pnl": round(pnl), "ret": round(pnl / pos["cost"] * 100, 2), "reason": o["reason"]}
            if loan:
                t.update(loan=loan, interest=intr)
            st["trades"].append(t)
        for o in st["orders"]["buys"]:
            if any(p["c"] == o["c"] for p in st["positions"]):
                continue
            px = price_on(o["c"], o["m"], D)
            if not px:
                continue
            margin = cfg["mode"] == "margin"
            lots = o.get("lots", 1)
            while lots > 1 and buy_cash(px[0], lots, o["m"], margin)[3] > st["cash"]:
                lots -= 1   # 開盤跳空，現金不夠就少買幾張
            amt, fe, loan, need = buy_cash(px[0], lots, o["m"], margin)
            if need > st["cash"]:
                st["trades"].append({"date": D, "side": "略過", "c": o["c"], "n": o["n"], "px": px[0],
                                     "reason": "開盤價較高，現金不夠"})
                continue
            st["cash"] -= need
            st["positions"].append({"c": o["c"], "n": o["n"], "m": o["m"], "qty": LOT * lots, "entry_px": px[0],
                                    "entry_date": D, "cost": need, "loan": loan})
            st["trades"].append({"date": D, "side": "融資買" if loan else "買", "c": o["c"], "n": o["n"], "px": px[0],
                                 "qty": LOT * lots, "fee": fe, "loan": loan or None,
                                 "reason": f"條件一＋二，綜合分數 {o.get('score')}（利多新聞 {o.get('nb') or 0} 則）"
                                           + (f"，{lots} 張" if lots > 1 else "")
                                           + (f"，融資 {loan:,} 元、自備 {need:,.0f} 元" if loan else "")})
        st["orders"] = {"basis": None, "buys": [], "sells": []}
        value = 0
        smap = {x["c"]: x for x in chips["stocks"]}
        for p in st["positions"]:
            px = price_on(p["c"], p["m"], D)
            if px:
                p["close"] = px[1]
            track_chips(p, smap.get(p["c"]), chips, D)
            p["ret"] = round((p.get("close", p["entry_px"]) / p["entry_px"] - 1) * 100, 2)
            mv = p.get("close", p["entry_px"]) * p["qty"]
            loan = p.get("loan", 0)
            if loan:
                p["interest"] = interest(loan, p["entry_date"], D)
                p["maint"] = round(mv / loan * 100, 1)                  # 擔保維持率
                net = mv - loan - p["interest"]
                p["ret_eq"] = round((net - p["cost"]) / p["cost"] * 100, 2)   # 自備資金報酬率
                value += net
            else:
                value += mv
        st["equity"].append({"date": D, "cash": round(st["cash"]), "value": round(value),
                             "total": round(st["cash"] + value)})
        st["last_date"] = D

    # 同一天重跑（例如晚上融資資料才出來）：補更新持股籌碼追蹤
    elif D == st["last_date"] and D >= START:
        smap = {x["c"]: x for x in chips["stocks"]}
        for p in st["positions"]:
            track_chips(p, smap.get(p["c"]), chips, D)

    # 2) 收盤後產生下一個交易日的委託（每次重跑都重新產生，未成交的會被覆蓋）
    if D >= LAST_BEFORE_START:
        sells, held = [], {p["c"] for p in st["positions"]}
        for p in st["positions"]:
            close = p.get("close") or p["entry_px"]
            mv = close * p["qty"]
            if p.get("loan"):     # 以投入資金（自備款）計算報酬，已含手續費與融資利息
                ret = (mv - p["loan"] - interest(p["loan"], p["entry_date"], D) - p["cost"]) / p["cost"]
            else:
                ret = (mv - p["cost"]) / p["cost"]
            sl, tp = (MARGIN_SL, MARGIN_TP) if cfg["mode"] == "margin" else (STOP_LOSS, TAKE_PROFIT)
            if p.get("loan") and close * p["qty"] / p["loan"] < MAINT:
                sells.append({"c": p["c"], "reason": f"擔保維持率 {close * p['qty'] / p['loan'] * 100:.0f}% 低於 130%，斷頭"})
            elif ret <= sl:
                sells.append({"c": p["c"], "reason": f"停損（投入資金 {ret * 100:.1f}%）"})
            elif ret >= tp:
                hi = high_1y(p["c"], p["m"], D)
                ii = inst_on(p["c"], D)
                f_today = ii.get("f") or 0
                if hi is not None and close >= hi:
                    p["hold_reason"] = f"獲利 ≥{tp * 100:.0f}% 但創一年新高，續抱"
                elif not ii:
                    p["hold_reason"] = f"獲利 ≥{tp * 100:.0f}%，等今晚法人資料再決定賣或續抱"
                elif f_today > 0:
                    p["hold_reason"] = f"獲利 ≥{tp * 100:.0f}% 但外資今日買超，續抱"
                else:
                    sells.append({"c": p["c"], "reason": f"停利（投入資金 {ret * 100:.1f}%，外資今日未買超）"})
                    p.pop("hold_reason", None)
            else:
                p.pop("hold_reason", None)
        # 預估賣出後可用現金，依分數一檔一張買
        cash = st["cash"]
        for o in sells:
            p = next(x for x in st["positions"] if x["c"] == o["c"])
            amt = (p.get("close") or p["entry_px"]) * p["qty"]
            cash += amt - fee(amt) - round(amt * TAX) - p.get("loan", 0) - interest(p.get("loan", 0), p["entry_date"], D)
        selling = {o["c"] for o in sells}
        # 本週已經停損／停利賣掉的，同一份週名單內不再買回
        wk0 = (datetime.strptime(D, "%Y%m%d") - timedelta(days=datetime.strptime(D, "%Y%m%d").weekday())).strftime("%Y%m%d")
        selling |= {t["c"] for t in st.get("trades", []) if t.get("side") == "賣" and t.get("date", "") >= wk0}
        buys = []
        cands, _ = candidates(chips)
        if cfg["mode"] in ("single", "margin"):
            remaining = [p for p in st["positions"] if p["c"] not in selling]
            if not remaining:
                for r in cands:
                    if not r["p"] or r["c"] in selling:   # 剛停損／停利的不馬上買回
                        continue
                    lots = max_lots(r["p"], r["m"], cfg["mode"] == "margin", cash)
                    if lots >= 1:
                        buys.append({"c": r["c"], "n": r["n"], "m": r["m"], "ref_px": r["p"], "lots": lots,
                                     "score": r["adj"], "raw": r["score"], "nb": r["nb"],
                                     "cD": round(r["cD"], 2) if r["cD"] is not None else None})
                        break
            cands = []
        for r in cands:
            if r["c"] in held and r["c"] not in selling:
                continue
            if r["c"] in selling or not r["p"]:
                continue
            need = r["p"] * LOT
            need += fee(need)
            if need <= cash:
                buys.append({"c": r["c"], "n": r["n"], "m": r["m"], "ref_px": r["p"], "score": r["adj"], "raw": r["score"], "nb": r["nb"],
                             "cD": round(r["cD"], 2) if r["cD"] is not None else None})
                cash -= need
        st["orders"] = {"basis": D, "buys": buys, "sells": sells,
                        "note": f"選股依 {chips['dates'][-1][4:6]}/{chips['dates'][-1][6:]} 週資料（週五收盤＋集保），持股依 {D[4:6]}/{D[6:]} 收盤檢查停損停利，下一個交易日開盤成交"}
    st["updated"] = datetime.now(TPE).strftime("%Y-%m-%d %H:%M")
    jsave(path, st)
    print(f"{cfg['name']}：現金 {st['cash']:.0f}｜持股 {len(st['positions'])} 檔｜委託 買 {len(st['orders']['buys'])} 賣 {len(st['orders']['sells'])}")


if __name__ == "__main__":
    try:
        run()
    except Exception as e:  # 模擬失敗不影響選股資料
        import traceback
        traceback.print_exc()
        sys.exit(0)
