"""
每週籌碼圖卡：集保更新（週別改變）時產生 Threads 用圖片＋文案。
- weekly/YYYYMMDD.png   圖卡（1080×1350）
- weekly/index.html     最新一期：圖片下載＋文案複製＋歷史
需要 playwright（chromium）。沒有的話只更新文案頁、略過圖片。
"""
import html, json, os, sys
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sim_e import candidates  # noqa: E402

APP = os.path.join(HERE, "..")
DATA = os.path.join(APP, "data")
OUT = os.path.join(APP, "weekly")
N = 8
e = html.escape


def ind_short(s):
    return s[:-1] if s and s.endswith("業") and not s.endswith("工業") else (s or "")


def sg(x):
    return f"{x:+,}" if x else "0"


def week_range(fri):
    d = datetime.strptime(fri, "%Y%m%d")
    m = d - timedelta(days=4)
    return f"{m.year}/{m.month}/{m.day}–" + (f"{d.year}/" if d.year != m.year else "") + f"{d.month}/{d.day}"


def card_html(top, n_all, rng, sims):
    rows = "".join(f"""
<div class="row">
  <div class="rk">{i}</div>
  <div class="nm"><b>{e(r['n'])}</b><span>{e(r['c'])}・{e(ind_short(r.get('i','')))}</span></div>
  <div class="v g"><b>{sg(r['rPd'])}</b><span>散戶人數</span></div>
  <div class="v r"><b>{sg(r['bSd'])}</b><span>千張大戶（張）</span></div>
  <div class="v"><b>{r['fW'] or 0} 週</b><span>外資連買</span></div>
</div>""" for i, r in enumerate(top, 1))
    sim = ""
    if sims:
        sim = '<div class="sim">' + "".join(
            f'<div><span>{e(n)}</span><b class="{"r" if p > 0 else "g" if p < 0 else ""}">{p:+.1f}%</b></div>' for n, p in sims) + "</div>"
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box}}body{{margin:0;width:1080px;height:1350px;background:#0b0c0e;color:#e8e9eb;font-family:"Noto Sans CJK TC","Noto Sans TC","PingFang TC",sans-serif;padding:72px 70px 60px;display:flex;flex-direction:column}}
.hd{{display:flex;justify-content:space-between;color:#8a8f98;font-size:26px;letter-spacing:.32em}}.hd .d{{letter-spacing:0}}
h1{{font-size:68px;margin:26px 0 8px;font-weight:900;line-height:1.15}}
.sub{{color:#8a8f98;font-size:28px;margin-bottom:34px}}.sub b{{color:#e9b949}}
.row{{display:grid;grid-template-columns:54px 1fr 170px 210px 140px;align-items:center;gap:10px;padding:20px 0;border-top:1px solid #23262c}}
.rk{{font-size:30px;color:#5b606a;font-weight:700}}
.nm b{{font-size:38px;display:block;line-height:1.2}}.nm span{{font-size:22px;color:#8a8f98}}
.v{{text-align:right}}.v b{{font-size:34px;display:block;font-variant-numeric:tabular-nums}}.v span{{font-size:19px;color:#5b606a}}
.r b,b.r{{color:#ef4f4f}}.g b,b.g{{color:#22b573}}
.sim{{display:flex;gap:16px;margin-top:22px}}.sim div{{flex:1;background:#15171b;border-radius:16px;padding:16px 20px;display:flex;justify-content:space-between;align-items:center;font-size:24px;color:#8a8f98}}.sim b{{font-size:30px}}
.ft{{margin-top:auto;display:flex;justify-content:space-between;align-items:flex-end;color:#5b606a;font-size:21px;line-height:1.6;padding-top:26px}}.ft .u{{color:#e8e9eb;font-size:26px;font-weight:700}}
</style></head><body>
<div class="hd"><span>籌碼週報</span><span class="d">{rng}</span></div>
<h1>散戶退場、大戶進場</h1>
<div class="sub">同時符合外資連買＋獲利成長的 <b>{n_all}</b> 檔中，綜合分數前 {len(top)} 名</div>
{rows}
{sim}
<div class="ft"><div>資料：證交所、櫃買中心、集保結算所<br>統計觀察，非投資建議</div><div class="u">happydog.tw/chip-screener</div></div>
</body></html>"""


def caption(top, n_all, rng):
    lines = [f"籌碼週報（{rng}）", f"本週同時符合「外資連買＋獲利成長」和「散戶退、大戶進」的股票共 {n_all} 檔。"]
    if top:
        lines.append("綜合分數前三：" + "、".join(f"{r['n']}（散戶 {sg(r['rPd'])} 人、大戶 {sg(r['bSd'])} 張）" for r in top[:3]) + "。")
    lines += ["散戶＝持股 50 張以下，大戶＝持股超過 1,000 張，資料來自集保股權分散表。",
              "完整名單每天自動更新：happydog.tw/chip-screener", "統計觀察，非投資建議。"]
    return "\n".join(lines)


def sim_returns():
    out = []
    for f, n in (("e", "小貪"), ("big", "大貪"), ("margin", "融資巨貪")):
        try:
            d = json.load(open(os.path.join(DATA, "sim", f"{f}.json"), encoding="utf-8"))
            eq = d.get("equity") or []
            if eq:
                last = eq[-1]
                v = last.get("equity", last.get("v")) if isinstance(last, dict) else last[-1]
                out.append((n, (v / d.get("capital", 200000) - 1) * 100))
        except Exception:
            pass
    return out


def build(force=False):
    chips = json.load(open(os.path.join(DATA, "chips.json"), encoding="utf-8"))
    if chips.get("demo") or not chips.get("weeks"):
        return
    wk = chips["weeks"][-1]
    os.makedirs(OUT, exist_ok=True)
    png = os.path.join(OUT, f"{wk}.png")
    if os.path.exists(png) and not force:
        print("週報已存在", wk); return
    ok, _ = candidates(chips)
    ind = {x['c']: x.get('i', '') for x in chips['stocks']}
    top, rng = [dict(r, i=ind.get(r['c'], '')) for r in ok[:N]], week_range(wk)
    sims = sim_returns()
    open(os.path.join(OUT, "card.html"), "w", encoding="utf-8").write(card_html(top, len(ok), rng, sims))
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1080, "height": 1350})
            pg.goto("file://" + os.path.abspath(os.path.join(OUT, "card.html"))); pg.wait_for_timeout(400)
            pg.screenshot(path=png); b.close()
    except Exception as ex:
        print("圖片略過：", ex)
    os.remove(os.path.join(OUT, "card.html"))
    cap = caption(top, len(ok), rng)
    weeks = sorted((f[:8] for f in os.listdir(OUT) if f.endswith(".png") and f[:8].isdigit()), reverse=True)
    hist = "".join(f'<li><a href="{w}.png" download>{week_range(w)}</a></li>' for w in weeks)
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(f"""<!DOCTYPE html><html lang="zh-Hant"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex">
<title>籌碼週報 {rng}</title><link rel="stylesheet" href="/chip-screener/seo.css">
<style>img{{width:100%;max-width:540px;border-radius:14px;display:block}}textarea{{width:100%;max-width:540px;height:220px;background:#131519;color:#e8e9eb;border:1px solid #23262c;border-radius:10px;padding:12px;font:15px/1.7 inherit}}button{{padding:10px 18px;border-radius:999px;border:0;background:#e8e9eb;color:#0b0c0e;font-weight:600;cursor:pointer;margin:10px 8px 0 0}}</style>
</head><body><div class="wrap">
<p class="meta"><a href="/chip-screener/">籌碼選股工具</a> › 籌碼週報</p><h1>籌碼週報 {rng}</h1>
<img src="{wk}.png" alt="籌碼週報 {rng}">
<p><a class="cta" href="{wk}.png" download="籌碼週報_{wk}.png">下載圖片</a></p>
<h2>文案</h2><textarea id="cap">{e(cap)}</textarea><br>
<button onclick="navigator.clipboard.writeText(document.getElementById('cap').value);this.textContent='已複製'">複製文案</button>
<h2>歷史</h2><ul class="list">{hist}</ul>
</div></body></html>""")
    import subprocess
    subprocess.run([sys.executable, os.path.join(APP, "..", "tools", "add_analytics.py"), OUT])
    print("週報", wk, len(ok), "檔")


def need():
    c = json.load(open(os.path.join(DATA, "chips.json"), encoding="utf-8"))
    w = (c.get("weeks") or [""])[-1]
    return bool(w) and not os.path.exists(os.path.join(OUT, f"{w}.png"))


if __name__ == "__main__":
    if "--need" in sys.argv:
        print("need=" + ("true" if need() else "false")); sys.exit(0)
    try:
        build(force="--force" in sys.argv)
    except Exception:
        import traceback; traceback.print_exc()
