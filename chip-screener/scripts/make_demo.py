"""產生示範資料（demo:true），只用來預覽版面。部署後由 fetch_chips.py 覆蓋。"""
import json, os, random
from datetime import date, timedelta

random.seed(7)
names = ["台泥","亞泥","統一","台塑","南亞","台化","遠東新","中鋼","正新","裕隆","華碩","廣達","仁寶","英業達",
         "鴻海","台積電","聯電","聯發科","日月光投控","國巨","台達電","光寶科","瑞昱","大立光","緯創","和碩","技嘉",
         "微星","研華","奇鋐","雙鴻","台光電","欣興","南電","景碩","金像電","智邦","川湖","嘉澤","世芯-KY","創意",
         "力旺","信驊","富邦金","國泰金","中信金","兆豐金","玉山金","元大金","開發金","長榮","陽明","萬海","長榮航",
         "華航","統一超","全家","中華電","台灣大","遠傳"]
codes = [1101,1102,1216,1301,1303,1326,1402,2002,2105,2201,2357,2382,2324,2356,2317,2330,2303,2454,3711,2327,
         2308,2301,2379,3008,3231,4938,2376,2377,2395,3017,3324,2383,3037,8046,3189,2368,2345,2059,3533,3661,
         3443,3529,5274,2881,2882,2891,2886,2884,2885,2883,2603,2609,2615,2618,2610,2912,5903,2412,3045,4904]
D, W = 20, 9
dates, d = [], date(2026, 12, 11)
while len(dates) < D:
    if d.weekday() < 5:
        dates.append(d.strftime("%Y%m%d"))
    d -= timedelta(days=1)
dates.reverse()
weeks = [(date(2026, 12, 5) - timedelta(weeks=i)).strftime("%Y%m%d") for i in range(W)][::-1]

stocks = []
for c, n in zip(codes, names):
    p = round(random.uniform(18, 1200), 1)
    v = random.randint(300, 60000)
    bias_f, bias_t = random.gauss(0, 0.3), random.gauss(0, 0.25)
    scale = v * 0.08
    f = [round(random.gauss(bias_f, 1) * scale) for _ in range(D)]
    t = [round(random.gauss(bias_t, 1) * scale * 0.3) for _ in range(D)]
    if random.random() < 0.25:  # 部分個股做出投信連買
        k = random.randint(3, 9)
        t[-k:] = [abs(x) + random.randint(20, 400) for x in t[-k:]]
    dd = [round(random.gauss(0, 1) * scale * 0.2) for _ in range(D)]
    tot = random.randint(20000, 2600000)            # 集保總張數
    share = [random.uniform(.05, .25), random.uniform(.05, .15), random.uniform(.05, .15), random.uniform(.03, .1)]
    share.append(max(.1, 1 - sum(share)))
    share = [x / sum(share) for x in share]
    avg = [2.5, 22, 150, 650, 4000]                   # 每人平均張數
    trend = random.gauss(0, 0.004)                    # 每週大戶比例漂移
    if random.random() < 0.3: trend = abs(trend) + 0.003   # 部分個股做成散戶退大戶進
    wk = []
    for i in range(W):
        sh = share[:]
        mv = trend * i + random.gauss(0, 0.0015)
        sh[4] += mv; sh[0] -= mv * .6; sh[1] -= mv * .4
        row = []
        for g in range(5):
            z = round(tot * sh[g]); row += [max(1, round(z / avg[g] * random.uniform(.97, 1.03))), z]
        wk.append(row + [tot])
    gm0, om0 = random.uniform(8, 55), random.uniform(-3, 40)
    gmY, omY = round(random.gauss(0.5, 3), 2), round(random.gauss(0.5, 3), 2)
    fW = random.choice([-3, -2, -1, 1, 1, 2, 2, 3, 4, 6])
    if random.random() < 0.15:  # 幾檔做成符合條件一
        f[-10:] = [abs(x) + 50 for x in f[-10:]]; gmY, omY, fW = abs(gmY) + 1.2, abs(omY) + 1.1, max(fW, 3); v = max(v, 1500)
    extra = {"m": "上櫃" if c in (3324, 8046, 3529, 5274, 3443) else "上市", "fW": fW,
             "revY": round(random.gauss(8, 15), 2), "gm": round(gm0 + gmY, 2), "gmY": gmY,
             "om": round(om0 + omY, 2), "omY": omY}
    if extra["gmY"] >= 1: extra["revY"] = abs(extra["revY"]) + 2
    if str(c).startswith("28"): extra.update(gm=None, gmY=None, om=None, omY=None)  # 金融股沒有毛利
    stocks.append({**extra, "c": str(c), "n": n, "p": p, "chg": round(p * random.gauss(0, 0.015), 2), "v": v,
                   "f": f, "t": t, "d": dd, "wk": wk})

out = {"demo": True, "updated": "示範資料", "dates": dates, "weeks": weeks, "revMonth": "2026/11", "quarter": "2026Q3", "stocks": stocks}
path = os.path.join(os.path.dirname(__file__), "..", "data", "chips.json")
with open(path, "w", encoding="utf-8") as fp:
    json.dump(out, fp, ensure_ascii=False, separators=(",", ":"))
print("demo", len(stocks))
