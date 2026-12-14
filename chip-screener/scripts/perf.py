"""
上榜後績效追蹤：每週記錄當週名單與全市場收盤價，計算上榜後 1／2／4／8 週的報酬與勝率，
並跟同期「全市場等權平均」比較。
- data/history/prices/<D>.json   每週（週五）全部股票收盤價
- data/history/perf.json         統計結果（網頁讀這個）
"""
import json, os
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
HIST = os.path.join(HERE, "..", "data", "history")
PX = os.path.join(HIST, "prices")
H = (1, 2, 4, 8)
KEYS = ("c12", "c1", "c2")
TPE = timezone(timedelta(hours=8))


def jl(p, d=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return d


def record_prices(stocks, D):
    os.makedirs(PX, exist_ok=True)
    px = {s["c"]: s["p"] for s in stocks if isinstance(s.get("p"), (int, float)) and s["p"] > 0}
    json.dump(px, open(os.path.join(PX, f"{D}.json"), "w", encoding="utf-8"), separators=(",", ":"))


def summarize():
    picks = jl(os.path.join(HIST, "picks.json"), {}) or {}
    dates = sorted(f[:8] for f in os.listdir(PX) if f.endswith(".json")) if os.path.isdir(PX) else []
    prices = {d: jl(os.path.join(PX, f"{d}.json"), {}) for d in dates}
    weeks = sorted(((v.get("date"), v) for v in picks.values() if v.get("date") in prices), key=lambda x: x[0])
    agg = {k: {h: {"n": 0, "win": 0, "sum": 0.0, "mkt": 0.0, "weeks": 0} for h in H} for k in KEYS}
    rows = []
    for D, v in weeks:
        i = dates.index(D)
        p0 = prices[D]
        row = {"date": D, "n": {k: len(v.get(k) or []) for k in KEYS}, "ret": {}}
        for h in H:
            if i + h >= len(dates):
                continue
            p1 = prices[dates[i + h]]
            common = [c for c in p0 if c in p1]
            mkt = sum(p1[c] / p0[c] - 1 for c in common) / len(common) * 100 if common else 0
            for k in KEYS:
                rs = [(p1[c] / p0[c] - 1) * 100 for c in (v.get(k) or []) if c in p0 and c in p1]
                if not rs:
                    continue
                a = agg[k][h]
                a["n"] += len(rs); a["win"] += sum(1 for r in rs if r > 0); a["sum"] += sum(rs)
                a["mkt"] += mkt * len(rs); a["weeks"] += 1
                row["ret"].setdefault(k, {})[str(h)] = round(sum(rs) / len(rs), 2)
            row.setdefault("mkt", {})[str(h)] = round(mkt, 2)
        rows.append(row)
    out = {"updated": datetime.now(TPE).strftime("%Y-%m-%d %H:%M"), "since": weeks[0][0] if weeks else None,
           "horizons": list(H), "stats": {}, "weeks": rows[::-1][:12]}
    for k in KEYS:
        out["stats"][k] = {}
        for h in H:
            a = agg[k][h]
            if a["n"]:
                avg, mk = a["sum"] / a["n"], a["mkt"] / a["n"]
                out["stats"][k][str(h)] = {"n": a["n"], "weeks": a["weeks"], "avg": round(avg, 2),
                                           "win": round(a["win"] / a["n"] * 100, 1), "mkt": round(mk, 2), "ex": round(avg - mk, 2)}
    json.dump(out, open(os.path.join(HIST, "perf.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("上榜績效", out["since"], {k: list(v) for k, v in out["stats"].items()})


if __name__ == "__main__":
    c = jl(os.path.join(HERE, "..", "data", "chips.json"))
    if c and not c.get("demo"):
        record_prices(c["stocks"], c["dates"][-1])
    summarize()
