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
STOCK = os.path.join(APP, "stock")
STATE = os.path.join(DATA, "seo_state.json")
BASE = "https://happydog.tw/chip-screener"
DONATE_URL = ""  # 審核通過後填回 https://p.ecpay.com.tw/B826194;   # 綠界實況主收款連結，填上後每日名單頁也會顯示贊助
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
<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="icon" type="image/png" sizes="192x192" href="/assets/icon-192.png"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta property="og:type" content="article">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{BASE}/og.png">
<meta name="twitter:card" content="summary_large_image">
{extra_head}
<link rel="stylesheet" href="/chip-screener/seo.css">
</head>
<body><div class="wrap">
{body}
{donate}
<footer>資料來源：臺灣證券交易所、證券櫃檯買賣中心、臺灣集中保管結算所、公開資訊觀測站、Google 新聞。依公開資料自動整理，僅供參考，不構成任何投資建議。</footer>
</div></body></html>
"""


def cls(x):
    return "up" if (x or 0) > 0 else "down" if (x or 0) < 0 else "mute"


def fmt_d(d):
    return f"{d[:4]}/{d[4:6]}/{d[6:]}"


def grp(w):
    """wk 快照 [p0,s0,...,p4,s4,tot]：散戶＝≤50 張（組 0+1），大戶＝>1,000 張（組 4）"""
    return {"rp": w[0] + w[2], "rs": w[1] + w[3], "bp": w[8], "bs": w[9], "tot": w[10]}


def stock_codes(chips):
    """收錄範圍：歷史上曾經符合任一條件的股票（只增不減）"""
    have = {x["c"] for x in chips["stocks"]}
    u = set()
    try:
        for v in json.load(open(os.path.join(DATA, "history", "picks.json"), encoding="utf-8")).values():
            for k in ("c1", "c2", "c12"):
                u |= set(v.get(k) or [])
    except Exception:
        pass
    if os.path.isdir(STOCK):
        u |= {f[:-5] for f in os.listdir(STOCK) if f.endswith(".html") and f != "index.html"}
    return sorted(u & have)


def stock_page(s, r, chips, peers):
    D = chips["dates"][-1]
    weeks = chips.get("weeks") or []
    code, name, ind = s["c"], s["n"], ind_short(s.get("i", ""))
    url = f"{BASE}/stock/{code}.html"
    wk = [grp(w) for w in (s.get("wk") or []) if w and len(w) >= 11]
    f, t, dd = s.get("f") or [], s.get("t") or [], s.get("d") or []
    f10, t10 = sum(f[-10:]), sum(t[-10:])
    mg = s.get("mg") or []
    lines = []
    if wk:
        g = wk[-1]
        ratio = g["bs"] / g["tot"] * 100 if g["tot"] else 0
        txt = f"千張大戶持有 {g['bs']:,} 張（佔 {ratio:.1f}%）"
        if len(wk) > 1:
            g0 = wk[-2]
            txt += f"，比上週 {signed(g['bs'] - g0['bs'])} 張；50 張以下散戶 {g['rp']:,} 人，比上週 {signed(g['rp'] - g0['rp'])} 人、{signed(g['rs'] - g0['rs'])} 張"
        lines.append(txt + "。")
    lines.append(f"外資近 10 日{'買超' if f10 >= 0 else '賣超'} {abs(f10):,} 張" + (f"，已連續 {s['fW']} 週買超" if s.get("fW") else "")
                 + f"；投信近 10 日{'買超' if t10 >= 0 else '賣超'} {abs(t10):,} 張。")
    if len(mg) > 1 and mg[0] is not None and mg[1]:
        lines.append(f"融資餘額 {mg[0]:,} 張，5 日{'增加' if mg[0] >= mg[1] else '減少'} {abs(mg[0] - mg[1]):,} 張。")
    wkd = f"（集保 {fmt_d(weeks[-1])}）" if weeks else ""
    title = f"{name}（{code}）籌碼分析：集保大戶、散戶人數、外資買賣超｜{fmt_d(D)}"
    desc = f"{name} {code} 籌碼面：" + "".join(lines)[:120]
    tags = []
    for k, lab in (("st_c12", "條件一＋二"), ("st_c1", "條件一 外資＋獲利"), ("st_c2", "條件二 散戶退大戶進")):
        if s.get(k):
            tags.append(f'<span class="tag on">符合{lab}・連榜 {s[k]} 週</span>')
    if r and r.get("adj") is not None and s.get("st_c12"):
        tags.append(f'<span class="tag on">綜合分數 {r["adj"]}</span>')
    if not tags:
        tags.append('<span class="tag">本週未符合篩選條件</span>')
    # 集保表
    wrows = []
    for i, g in enumerate(wk):
        wd = weeks[-len(wk) + i] if len(weeks) >= len(wk) else ""
        ratio = g["bs"] / g["tot"] * 100 if g["tot"] else 0
        prev = wk[i - 1] if i else None
        dlt = lambda a: f" <span class='{cls(g[a] - prev[a])}'>{signed(g[a] - prev[a])}</span>" if prev else ""
        wrows.append(f"<tr><td>{fmt_d(wd) if wd else '–'}</td><td>{g['rp']:,}{dlt('rp')}</td><td>{g['rs']:,}{dlt('rs')}</td>"
                     f"<td>{g['bp']:,}{dlt('bp')}</td><td>{g['bs']:,}{dlt('bs')}</td><td>{ratio:.2f}%</td></tr>")
    # 法人表（近 10 日）
    ds = chips["dates"][-len(f):] if f else []
    frows = "".join(f"<tr><td>{fmt_d(d)}</td><td class='{cls(a)}'>{signed(a)}</td><td class='{cls(b)}'>{signed(b)}</td><td class='{cls(c)}'>{signed(c)}</td></tr>"
                    for d, a, b, c in list(zip(ds, f, t, dd))[-10:][::-1])
    mgcells = ""
    if mg:
        labs = ("今日餘額", "5 日變化", "10 日變化", "20 日變化", "40 日變化")
        vals = [f"{mg[0]:,} 張" if mg[0] is not None else "–"] + \
               [f"<span class='{cls(mg[0] - v)}'>{signed(mg[0] - v)} 張</span>" if (v is not None and mg[0] is not None) else "–" for v in mg[1:]]
        mgcells = "".join(f"<div><b>{v}</b><span>融資{l}</span></div>" for l, v in zip(labs, vals))
    fund = "".join(f"<div><b class='{c_}'>{v}</b><span>{l}</span></div>" for l, v, c_ in (
        ("累計營收年增率", f"{signed(s.get('revY'), 1)}%" if s.get("revY") is not None else "–", cls(s.get("revY"))),
        ("累季毛利率", f"{s['gm']:.2f}%" if s.get("gm") is not None else "–", ""),
        ("毛利率年增減", f"{signed(s.get('gmY'), 2)} pt" if s.get("gmY") is not None else "–", cls(s.get("gmY"))),
        ("累季營益率", f"{s['om']:.2f}%" if s.get("om") is not None else "–", ""),
        ("營益率年增減", f"{signed(s.get('omY'), 2)} pt" if s.get("omY") is not None else "–", cls(s.get("omY")))))
    peer_html = "".join(f'<li><a href="{c}.html">{e(n)} {c}</a></li>' for c, n in peers[:24])
    body = f"""
<p class="meta"><a href="{BASE}/">籌碼選股工具</a> › <a href="{BASE}/stock/">個股籌碼</a> › {e(name)}</p>
<h1>{e(name)}（{code}）籌碼分析</h1>
<p class="meta">{e(ind)}｜收盤 {s.get('p', 0):,.2f}（<span class="{cls(s.get('chg'))}">{signed(s.get('chg'), 2)}</span>）｜成交 {s.get('v', 0):,} 張｜資料日期 {fmt_d(D)}{wkd}</p>
<p>{''.join(tags)}</p>
<p class="lead">{e(''.join(lines))}</p>
<a class="cta" href="{BASE}/">用互動工具篩選全市場 →</a>
<h2>集保股權分散：散戶與千張大戶</h2>
<div class="box"><table><thead><tr><th>集保週別</th><th>散戶人數（≤50 張）</th><th>散戶張數</th><th>千張大戶人數</th><th>千張大戶張數</th><th>大戶持股比例</th></tr></thead>
<tbody>{''.join(wrows) or '<tr><td colspan="6">尚無資料</td></tr>'}</tbody></table></div>
<h2>三大法人買賣超（近 10 日，張）</h2>
<div class="box"><table><thead><tr><th>日期</th><th>外資</th><th>投信</th><th>自營商</th></tr></thead><tbody>{frows}</tbody></table></div>
<p class="meta">外資近 10 日合計 <span class="{cls(f10)}">{signed(f10)}</span> 張，連續買超 {s.get('fW') or 0} 週；投信近 10 日合計 <span class="{cls(t10)}">{signed(t10)}</span> 張。</p>
{f'<h2>融資</h2><div class="kv">{mgcells}</div>' if mgcells else ''}
<h2>營收與獲利（{e(chips.get('revMonth', ''))} 營收、{e(chips.get('quarter', ''))} 季報）</h2>
<div class="kv">{fund}</div>
{f'<h2>{e(ind)}其他個股</h2><ul class="grid">{peer_html}</ul>' if peer_html else ''}
<h2>名詞說明</h2>
<p class="meta">散戶：集保股權分散表中持股 50 張以下的股東。千張大戶：持股超過 1,000 張的股東，比例上升通常代表籌碼往大戶集中。集保資料每週五結算、週六公布；法人與融資資料每個交易日收盤後更新。</p>
"""
    ld = json.dumps({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "籌碼選股", "item": f"{BASE}/"},
        {"@type": "ListItem", "position": 2, "name": "個股籌碼", "item": f"{BASE}/stock/"},
        {"@type": "ListItem", "position": 3, "name": f"{name} {code}", "item": url}]}, ensure_ascii=False)
    return page(title, desc, url, body, f'<script type="application/ld+json">{ld}</script>')


def build_stocks(chips, rows, today_c12):
    """集保週更新時全部重建；平日只重建當天條件一＋二的股票和新收錄的股票（減少 repo 變動）"""
    os.makedirs(STOCK, exist_ok=True)
    codes = stock_codes(chips)
    stock = {x["c"]: x for x in chips["stocks"]}
    try:
        st = json.load(open(STATE, encoding="utf-8"))
    except Exception:
        st = {}
    week = (chips.get("weeks") or [""])[-1]
    full = st.get("stock_week") != week
    by_ind = {}
    for c in codes:
        by_ind.setdefault(stock[c].get("i", ""), []).append((c, stock[c]["n"]))
    n = 0
    for c in codes:
        path = os.path.join(STOCK, f"{c}.html")
        if not (full or c in today_c12 or not os.path.exists(path)):
            continue
        s = stock[c]
        peers = [x for x in by_ind.get(s.get("i", ""), []) if x[0] != c]
        open(path, "w", encoding="utf-8").write(stock_page(s, rows.get(c), chips, peers))
        n += 1
    # 目錄（依產業）
    secs = "".join(f'<h2>{e(ind_short(i) or "其他")}（{len(v)}）</h2><ul class="grid">'
                   + "".join(f'<li><a href="{c}.html">{e(nm)} {c}</a></li>' for c, nm in v) + "</ul>"
                   for i, v in sorted(by_ind.items(), key=lambda kv: -len(kv[1])))
    idx = page("個股籌碼分析｜集保大戶、散戶人數、外資買賣超（依產業）",
               f"曾經符合外資連買或散戶退、大戶進條件的 {len(codes)} 檔台股，每檔整理集保大戶與散戶變化、三大法人買賣超、融資與營收獲利。",
               f"{BASE}/stock/", f'<p class="meta"><a href="{BASE}/">籌碼選股工具</a> › 個股籌碼</p><h1>個股籌碼分析</h1>'
               f'<p class="lead">收錄曾經符合篩選條件的 {len(codes)} 檔股票，集保每週更新、法人每日更新。</p>{secs}')
    open(os.path.join(STOCK, "index.html"), "w", encoding="utf-8").write(idx)
    st["stock_week"] = week
    json.dump(st, open(STATE, "w", encoding="utf-8"))
    print("個股頁", "全部重建" if full else "部分更新", n, "／", len(codes))
    return codes


def build():
    chips = json.load(open(os.path.join(DATA, "chips.json"), encoding="utf-8"))
    if chips.get("demo"):
        return
    D = chips["dates"][-1]
    ds = f"{D[:4]}/{D[4:6]}/{D[6:]}"
    ok, rows = candidates(chips)
    codes = set(build_stocks(chips, rows, {r["c"] for r in ok}))
    stock = {s["c"]: s for s in chips["stocks"]}
    names = ""
    title = f"籌碼選股名單 {ds}｜外資買超＋散戶退場 共 {len(ok)} 檔"
    desc = (f"{ds} 收盤後，同時符合外資連買、獲利成長、散戶退場、千張大戶增加的台股共 {len(ok)} 檔"
            + (f"，綜合分數前三名：{names}。" if names else "。") + "每日依證交所、集保公開資料自動更新。")
    trs = []
    nlock = (len(ok) + 1) // 2          # 前半段登入後才看得到（工具頁）
    if nlock:
        trs.append(f"<tr><td colspan='11' style='text-align:center;padding:16px;color:#8a8f98'>排名前 {nlock} 檔請到<a href='{BASE}/'>籌碼選股工具</a>用 Google 免費登入查看</td></tr>")
    for i, r in enumerate(ok, 1):
        if i <= nlock:
            continue
        s = stock[r["c"]]
        trs.append(
            f"<tr><td>{i}. <a href='../stock/{r['c']}.html'>{e(r['n'])}</a> <span class='mute'>{e(r['c'])}</span></td><td>{e(ind_short(s.get('i', '')))}</td>"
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
    w = (chips.get("weeks") or [D])[-1]
    wkday = f"{w[:4]}-{w[4:6]}-{w[6:]}"
    urls = [(f"{BASE}/", today), (f"{BASE}/daily/", today), (f"{BASE}/stock/", today)] + \
           [(f"{BASE}/stock/{c}.html", wkday) for c in sorted(codes)] + \
           [(f"{BASE}/daily/{d}.html", f"{d[:4]}-{d[4:6]}-{d[6:]}") for d in days]
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + \
         "".join(f"  <url><loc>{u}</loc><lastmod>{m}</lastmod></url>\n" for u, m in urls) + "</urlset>\n"
    open(os.path.join(APP, "sitemap.xml"), "w", encoding="utf-8").write(sm)
    import subprocess
    subprocess.run([sys.executable, os.path.join(APP, "..", "tools", "add_analytics.py"), DAILY, STOCK])
    print("SEO 頁面", D, len(ok), "檔；歷史", len(days), "天")


if __name__ == "__main__":
    try:
        build()
    except Exception:
        import traceback
        traceback.print_exc()
