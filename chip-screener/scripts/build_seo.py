"""
SEO：每個交易日產生一頁靜態「籌碼選股名單」，加上歷史目錄與 sitemap。
- chip-screener/daily/YYYYMMDD.html   當天條件一＋二名單（純 HTML，搜尋引擎直接讀得到）
- chip-screener/daily/index.html      歷史目錄
- chip-screener/sitemap.xml
fetch_chips.py、sim_e.py 跑完後執行。
"""
import html, json, os, sys
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sim_e import candidates  # noqa: E402

APP = os.path.join(HERE, "..")
DATA = os.path.join(APP, "data")
DAILY = os.path.join(APP, "daily")
BASE = "https://happydog.tw/chip-screener"
DONATE_URL = ""   # 綠界實況主收款連結，填上後每日名單頁也會顯示贊助
TPE = timezone(timedelta(hours=8))
e = html.escape


def ind_short(s):
    return s[:-1] if s and s.endswith("業") and not s.endswith("工業") else (s or "")


def signed(x, d=0):
    if x is None:
        return "–"
    return f"{x:+,.{d}f}"


def page(title, desc, url, body, extra_head=""):
    donate = (f'<p class="don">這份名單每天免費自動更新。覺得有幫助，可以<a href="{DONATE_URL}" target="_blank" rel="noopener">請我喝杯咖啡 ☕</a>（純贊助，不解鎖任何內容）。</p>' if DONATE_URL else "")
    return f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}/og.png">
<meta name="twitter:card" content="summary_large_image">
{extra_head}
<style>
body{{margin:0;background:#0b0c0e;color:#e8e9eb;font:15px/1.7 -apple-system,"PingFang TC","Noto Sans TC","Microsoft JhengHei",sans-serif}}
.wrap{{max-width:980px;margin:0 auto;padding:28px 18px 60px}}
a{{color:#e9b949}}h1{{font-size:26px;line-height:1.3;margin:0 0 8px}}h2{{font-size:18px;margin:28px 0 10px}}
.meta{{color:#8a8f98;font-size:13px}}.lead{{color:#c9ccd1}}
table{{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;font-size:14px}}
th,td{{padding:8px 8px;border-bottom:1px solid #23262c;text-align:right;white-space:nowrap}}
th{{color:#8a8f98;font-weight:500;font-size:12px}}th:first-child,td:first-child{{text-align:left}}
.box{{overflow-x:auto;border:1px solid #23262c;border-radius:10px}}
.up{{color:#ef4f4f}}.down{{color:#22b573}}.mute{{color:#5b606a}}
.cta{{display:inline-block;margin:18px 0;padding:10px 18px;border-radius:999px;background:#e8e9eb;color:#0b0c0e;text-decoration:none;font-weight:600}}
footer{{margin-top:30px;color:#5b606a;font-size:12px}}
ul.list{{padding-left:18px}}
.don{{margin-top:26px;padding:12px 16px;border:1px solid #23262c;border-radius:10px;color:#8a8f98;font-size:14px}}
</style>
</head>
<body><div class="wrap">
{body}
{donate}
<footer>資料來源：臺灣證券交易所、證券櫃檯買賣中心、臺灣集中保管結算所、公開資訊觀測站、Google 新聞。依公開資料自動整理，僅供參考，不構成任何投資建議。</footer>
</div></body></html>
"""


def cls(x):
    return "up" if (x or 0) > 0 else "down" if (x or 0) < 0 else "mute"


def build():
    chips = json.load(open(os.path.join(DATA, "chips.json"), encoding="utf-8"))
    if chips.get("demo"):
        return
    D = chips["dates"][-1]
    ds = f"{D[:4]}/{D[4:6]}/{D[6:]}"
    ok, rows = candidates(chips)
    stock = {s["c"]: s for s in chips["stocks"]}
    names = "、".join(r["n"] for r in ok[:3])
    title = f"籌碼選股名單 {ds}｜外資買超＋散戶退場 共 {len(ok)} 檔"
    desc = (f"{ds} 收盤後，同時符合外資連買、獲利成長、散戶退場、千張大戶增加的台股共 {len(ok)} 檔"
            + (f"，綜合分數前三名：{names}。" if names else "。") + "每日依證交所、集保公開資料自動更新。")
    trs = []
    for i, r in enumerate(ok, 1):
        s = stock[r["c"]]
        trs.append(
            f"<tr><td>{i}. {e(r['n'])} <span class='mute'>{e(r['c'])}</span></td><td>{e(ind_short(s.get('i', '')))}</td>"
            f"<td>{r['p']:,.2f}</td><td class='{cls(r['f10'])}'>{signed(r['f10'])}</td><td>{r['fW'] or 0} 週</td>"
            f"<td class='{cls(r['revY'])}'>{signed(r['revY'], 1)}%</td>"
            f"<td class='{cls(r['rPd'])}'>{signed(r['rPd'])} 人／{signed(r['rSd'])} 張</td>"
            f"<td class='{cls(r['bSd'])}'>{signed(r['bSd'])} 張</td>"
            f"<td class='{cls(r['mgD'])}'>{signed(r['mgD'])}</td><td>{r['nb'] if r['nb'] is not None else '–'}</td>"
            f"<td><b>{r['adj']}</b></td></tr>")
    body = f"""
<p class="meta"><a href="{BASE}/">籌碼選股工具</a> › <a href="{BASE}/daily/">每日名單</a></p>
<h1>{e(title)}</h1>
<p class="lead">{e(desc)}</p>
<a class="cta" href="{BASE}/">打開互動工具，自己調條件 →</a>
<h2>條件一＋二名單（依綜合分數排序）</h2>
<div class="box"><table>
<thead><tr><th>股票</th><th>產業</th><th>收盤</th><th>外資 10 日</th><th>外資連買</th><th>營收年增</th><th>散戶（人／張）</th><th>千張大戶</th><th>融資 5 日</th><th>利多新聞</th><th>綜合分數</th></tr></thead>
<tbody>{''.join(trs) or '<tr><td colspan="11">今天沒有同時符合的股票。</td></tr>'}</tbody>
</table></div>
<h2>篩選條件</h2>
<ul class="list">
<li>條件一（外資＋獲利）：外資近 10 日買超、連續買超 2 週以上；累計營收年增；累季毛利率、營業利益率比去年同期增加 1 個百分點以上；成交量 1,000 張以上。</li>
<li>條件二（籌碼集中）：集保股權分散表中，持股 50 張以下的散戶人數與張數本週減少，持股 1,000 張以上的大戶張數增加。</li>
<li>綜合分數：籌碼分數（法人買超佔量、投信連買、集中度變化、股東人數減少的全市場百分位加權），扣近 7 日利多新聞（每則 3 分，最多 30 分），再依融資 5 日增減加減分（每 1% 一分，最多 ±10）。</li>
</ul>
"""
    os.makedirs(DAILY, exist_ok=True)
    url = f"{BASE}/daily/{D}.html"
    ld = json.dumps({"@context": "https://schema.org", "@type": "Article", "headline": title, "description": desc,
                     "datePublished": f"{D[:4]}-{D[4:6]}-{D[6:]}", "dateModified": datetime.now(TPE).isoformat(timespec="minutes"),
                     "url": url, "inLanguage": "zh-Hant"}, ensure_ascii=False)
    open(os.path.join(DAILY, f"{D}.html"), "w", encoding="utf-8").write(
        page(title, desc, url, body, f'<script type="application/ld+json">{ld}</script>'))

    # 目錄
    days = sorted((f[:8] for f in os.listdir(DAILY) if f[:8].isdigit() and f.endswith(".html")), reverse=True)
    items = "".join(f'<li><a href="{d}.html">{d[:4]}/{d[4:6]}/{d[6:]} 籌碼選股名單</a></li>' for d in days)
    idx = page("每日籌碼選股名單｜外資連買＋集保大戶增加的台股", "每個交易日收盤後自動整理：外資連買、獲利成長、散戶退場、千張大戶增加的台股名單，歷史紀錄一次看。",
               f"{BASE}/daily/", f'<p class="meta"><a href="{BASE}/">籌碼選股工具</a> › 每日名單</p><h1>每日籌碼選股名單</h1>'
               f'<p class="lead">每個交易日收盤後自動產生。</p><a class="cta" href="{BASE}/">打開互動工具 →</a><ul class="list">{items}</ul>')
    open(os.path.join(DAILY, "index.html"), "w", encoding="utf-8").write(idx)

    # sitemap
    today = datetime.now(TPE).date().isoformat()
    urls = [(f"{BASE}/", today), (f"{BASE}/daily/", today)] + \
           [(f"{BASE}/daily/{d}.html", f"{d[:4]}-{d[4:6]}-{d[6:]}") for d in days]
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + \
         "".join(f"  <url><loc>{u}</loc><lastmod>{m}</lastmod></url>\n" for u, m in urls) + "</urlset>\n"
    open(os.path.join(APP, "sitemap.xml"), "w", encoding="utf-8").write(sm)
    import subprocess
    subprocess.run([sys.executable, os.path.join(APP, "..", "tools", "add_analytics.py"), DAILY])
    print("SEO 頁面", D, len(ok), "檔；歷史", len(days), "天")


if __name__ == "__main__":
    try:
        build()
    except Exception:
        import traceback
        traceback.print_exc()
